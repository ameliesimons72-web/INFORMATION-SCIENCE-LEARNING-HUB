from datetime import timedelta

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Avg, Count, OuterRef, Q, Subquery, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from .models import (
    Bookmark,
    ContactMessage,
    Flashcard,
    LearningActivity,
    LearningResource,
    PlannerTask,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    StudentProfile,
    Unit,
)
from .serializers import (
    BookmarkSerializer,
    ContactMessageSerializer,
    FlashcardSerializer,
    LearningActivitySerializer,
    LearningResourceSerializer,
    PlannerTaskSerializer,
    QuizAttemptDetailSerializer,
    QuizAttemptSerializer,
    QuizListSerializer,
    QuizQuestionSerializer,
    QuizSubmissionSerializer,
    StudentPasswordChangeSerializer,
    StudentProfileSerializer,
    StudentRegistrationSerializer,
    UnitSerializer,
)

class UnitListView(generics.ListAPIView):
    serializer_class = UnitSerializer

    def get_queryset(self):
        queryset = Unit.objects.all()
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search)
                | Q(code__icontains=search)
                | Q(year__icontains=search)
                | Q(semester__icontains=search)
            )
        return queryset


class LearningResourceListView(generics.ListAPIView):
    serializer_class = LearningResourceSerializer

    def get_queryset(self):
        queryset = LearningResource.objects.all()

        unit_id = self.request.query_params.get("unit_id")
        unit_name = self.request.query_params.get("unit_name")
        resource_type = self.request.query_params.get("resource_type")  
        search = self.request.query_params.get("search", "").strip()
        if unit_id:
            queryset = queryset.filter(unit_id=unit_id)
        if unit_name:
            queryset = queryset.filter(unit__name__iexact=unit_name)
        if resource_type:
            queryset = queryset.filter(resource_type=resource_type) 
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(description__icontains=search)
                | Q(unit__name__icontains=search)
                | Q(unit__code__icontains=search)
            )
        return queryset


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def student_quizzes(request):
    latest_attempt = QuizAttempt.objects.filter(
        quiz_id=OuterRef("pk"),
        user=request.user,
    ).order_by("-completed_at")
    quizzes = (
        Quiz.objects.filter(is_published=True)
        .select_related("unit")
        .annotate(
            question_count=Count("questions", distinct=True),
            attempt_count=Count(
                "attempts",
                filter=Q(attempts__user=request.user),
                distinct=True,
            ),
            latest_score=Subquery(latest_attempt.values("score")[:1]),
        )
        .filter(question_count__gt=0)
    )
    unit_id = request.query_params.get("unit_id", "").strip()
    if unit_id:
        if not unit_id.isdecimal():
            return Response(
                {"unit_id": "Select a valid course unit."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        quizzes = quizzes.filter(unit_id=int(unit_id))
    return Response(QuizListSerializer(quizzes, many=True).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def quiz_questions(request, quiz_id=None):
    if quiz_id is not None:
        quiz = get_object_or_404(Quiz, pk=quiz_id, is_published=True)
    else:
        unit_id = request.query_params.get("unit_id", "").strip()
        if not unit_id.isdecimal():
            return Response(
                {"unit_id": "Select a valid course unit."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        quiz = Quiz.objects.filter(
            unit_id=int(unit_id),
            is_published=True,
        ).order_by("id").first()
        if quiz is None:
            return Response([])

    questions = QuizQuestion.objects.filter(quiz=quiz)
    return Response(QuizQuestionSerializer(questions, many=True).data)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@transaction.atomic
def submit_quiz(request):
    submission = QuizSubmissionSerializer(data=request.data)
    submission.is_valid(raise_exception=True)
    quiz = Quiz.objects.select_for_update().get(
        pk=submission.validated_data["quiz"].pk,
        is_published=True,
    )
    answers = {
        answer["question_id"]: answer["selected_option"]
        for answer in submission.validated_data["answers"]
    }
    questions = list(QuizQuestion.objects.filter(quiz=quiz).order_by("order"))
    if not questions:
        return Response(
            {"detail": "This quiz does not have any questions yet."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    expected_ids = {question.id for question in questions}
    if set(answers) != expected_ids:
        return Response(
            {"detail": "Answer every question in this quiz before submitting."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    previous_attempts = QuizAttempt.objects.filter(
        user=request.user,
        quiz=quiz,
    )
    attempt_count = previous_attempts.count()
    if attempt_count and not quiz.allow_retakes:
        return Response(
            {"detail": "Retakes are not permitted for this quiz."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    results = []
    review = []
    correct_count = 0
    for question in questions:
        selected_option = answers[question.id]
        is_correct = selected_option == question.correct_option
        correct_count += int(is_correct)
        options = {
            "A": question.option_a,
            "B": question.option_b,
            "C": question.option_c,
            "D": question.option_d,
        }
        results.append(
            {
                "question_id": question.id,
                "selected_option": selected_option,
                "correct_option": question.correct_option,
                "is_correct": is_correct,
            }
        )
        review.append(
            {
                "question_id": question.id,
                "order": question.order,
                "topic": question.topic,
                "prompt": question.prompt,
                "options": options,
                "selected_option": selected_option,
                "correct_option": question.correct_option,
                "is_correct": is_correct,
                "explanation": question.explanation,
            }
        )

    score = round(correct_count * 100 / len(questions))
    attempt = QuizAttempt.objects.create(
        user=request.user,
        quiz=quiz,
        attempt_number=attempt_count + 1,
        correct_count=correct_count,
        total_questions=len(questions),
        score=score,
        review=review,
    )
    LearningActivity.objects.create(
        user=request.user,
        unit=quiz.unit,
        activity_type="quiz_completed",
        score=score,
    )
    return Response(
        {
            "attempt_id": attempt.id,
            "attempt_number": attempt.attempt_number,
            "quiz_id": quiz.id,
            "quiz_title": quiz.title,
            "completed_at": attempt.completed_at,
            "correct": correct_count,
            "total": len(questions),
            "score": score,
            "results": results,
            "review": review,
        }
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def student_quiz_attempts(request):
    attempts = QuizAttempt.objects.filter(user=request.user).select_related(
        "quiz",
        "quiz__unit",
    )
    return Response(QuizAttemptSerializer(attempts, many=True).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def student_quiz_attempt_detail(request, pk):
    attempt = get_object_or_404(
        QuizAttempt.objects.select_related("quiz", "quiz__unit"),
        pk=pk,
        user=request.user,
    )
    return Response(QuizAttemptDetailSerializer(attempt).data)


def user_payload(user):
    return {
        "id": user.id,
        "name": user.first_name or user.username,
        "email": user.email,
        "is_staff": user.is_staff,
    }


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def register_student(request):
    serializer = StudentRegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    token = Token.objects.create(user=user)
    return Response(
        {"token": token.key, "user": user_payload(user)},
        status=status.HTTP_201_CREATED,
    )


@api_view(["POST"])
@authentication_classes([])
@permission_classes([AllowAny])
def login_student(request):
    email = str(request.data.get("email", "")).strip().lower()
    password = request.data.get("password", "")
    user = authenticate(request, username=email, password=password)
    if user is None:
        return Response(
            {"detail": "Email or password is incorrect."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    token, _ = Token.objects.get_or_create(user=user)
    return Response({"token": token.key, "user": user_payload(user)})


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def current_student(request):
    return Response(user_payload(request.user))


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def logout_student(request):
    request.auth.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


class StudentProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = StudentProfileSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def get_object(self):
        profile, _ = StudentProfile.objects.get_or_create(user=self.request.user)
        return profile


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def change_student_password(request):
    serializer = StudentPasswordChangeSerializer(
        data=request.data,
        context={"request": request},
    )
    serializer.is_valid(raise_exception=True)
    serializer.save()
    return Response({"detail": "Password updated successfully."})


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def active_student_sessions(request):
    return Response(
        {
            "sessions": [
                {
                    "id": "current",
                    "device": request.META.get("HTTP_USER_AGENT", "This browser")[:200],
                    "last_active": timezone.now(),
                    "is_current": True,
                }
            ],
            "single_session_policy": True,
        }
    )


class LearningActivityListView(generics.ListCreateAPIView):
    serializer_class = LearningActivitySerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return LearningActivity.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        activity_type = serializer.validated_data["activity_type"]
        unit = serializer.validated_data.get("unit")
        if activity_type == "unit_completed" and unit:
            activity, _ = LearningActivity.objects.get_or_create(
                user=self.request.user,
                unit=unit,
                activity_type=activity_type,
            )
            serializer.instance = activity
            return
        serializer.save(user=self.request.user)


class StudentFlashcardListView(generics.ListCreateAPIView):
    serializer_class = FlashcardSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Flashcard.objects.filter(user=self.request.user).select_related("unit")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class StudentFlashcardDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = FlashcardSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Flashcard.objects.filter(user=self.request.user)


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def review_flashcard(request, pk):
    card = get_object_or_404(Flashcard, pk=pk, user=request.user)
    mastered = request.data.get("mastered")
    if not isinstance(mastered, bool):
        return Response(
            {"mastered": ["Choose whether you have mastered this card."]},
            status=status.HTTP_400_BAD_REQUEST,
        )

    card.is_mastered = mastered
    card.review_count += 1
    card.save(update_fields=["is_mastered", "review_count", "updated_at"])
    LearningActivity.objects.create(
        user=request.user,
        unit=card.unit,
        activity_type="flashcard_reviewed",
    )
    return Response(FlashcardSerializer(card).data)


class StudentPlannerTaskListView(generics.ListCreateAPIView):
    serializer_class = PlannerTaskSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PlannerTask.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class StudentPlannerTaskDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = PlannerTaskSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return PlannerTask.objects.filter(user=self.request.user)


class StudentBookmarkListCreateView(generics.ListCreateAPIView):
    serializer_class = BookmarkSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Bookmark.objects.filter(user=self.request.user).select_related(
            "resource",
            "resource__unit",
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class StudentBookmarkDetailView(generics.RetrieveDestroyAPIView):
    serializer_class = BookmarkSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Bookmark.objects.filter(user=self.request.user).select_related(
            "resource",
            "resource__unit",
        )


class StudentContactMessageCreateView(generics.CreateAPIView):
    serializer_class = ContactMessageSerializer
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def student_activity_summary(request):
    today = timezone.localdate()
    week_start = today - timedelta(days=6)
    activities = LearningActivity.objects.filter(
        user=request.user,
        created_at__date__gte=week_start,
    )
    daily_counts = {
        row["day"].isoformat(): row["count"]
        for row in activities.values(day=TruncDate("created_at"))
        .annotate(count=Count("id"))
    }
    return Response(
        {
            "completed_units": LearningActivity.objects.filter(
                user=request.user,
                activity_type="unit_completed",
                unit__isnull=False,
            ).count(),
            "completed_unit_ids": list(
                LearningActivity.objects.filter(
                    user=request.user,
                    activity_type="unit_completed",
                    unit__isnull=False,
                ).values_list("unit_id", flat=True)
            ),
            "total_units": Unit.objects.count(),
            "weekly_activity": [
                {
                    "date": (week_start + timedelta(days=offset)).isoformat(),
                    "count": daily_counts.get(
                        (week_start + timedelta(days=offset)).isoformat(),
                        0,
                    ),
                }
                for offset in range(7)
            ],
            "recent_activity": LearningActivitySerializer(
                LearningActivity.objects.filter(user=request.user)[:5],
                many=True,
            ).data,
        }
    )


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def student_progress_summary(request):
    period = request.query_params.get("period", "week")
    if period not in {"week", "month"}:
        return Response(
            {"period": ["Choose week or month."]},
            status=status.HTTP_400_BAD_REQUEST,
        )

    today = timezone.localdate()
    days = 7 if period == "week" else 30
    start_date = today - timedelta(days=days - 1)
    period_activities = LearningActivity.objects.filter(
        user=request.user,
        created_at__date__gte=start_date,
        created_at__date__lte=today,
    )

    def by_day(queryset, value_name, aggregate):
        return {
            row["day"].isoformat(): row[value_name] or 0
            for row in queryset.values(day=TruncDate("created_at"))
            .annotate(**{value_name: aggregate})
        }

    study_minutes_by_day = by_day(
        period_activities.filter(activity_type="study_session"),
        "minutes",
        Sum("duration_minutes"),
    )
    flashcards_by_day = by_day(
        period_activities.filter(activity_type="flashcard_reviewed"),
        "reviews",
        Count("id"),
    )
    quiz_scores_by_day = by_day(
        period_activities.filter(activity_type="quiz_completed"),
        "score",
        Avg("score"),
    )

    chart = []
    for offset in range(days):
        day = start_date + timedelta(days=offset)
        day_key = day.isoformat()
        study_minutes = study_minutes_by_day.get(day_key, 0)
        chart.append(
            {
                "date": day_key,
                "label": day.strftime("%a"),
                "study_minutes": study_minutes,
                "study_hours": round(study_minutes / 60, 1),
                "flashcards_reviewed": flashcards_by_day.get(day_key, 0),
                "quiz_score": round(quiz_scores_by_day[day_key], 1)
                if quiz_scores_by_day.get(day_key) is not None
                else None,
            }
        )

    quiz_activities = period_activities.filter(
        activity_type="quiz_completed",
        score__isnull=False,
    )
    flashcards = Flashcard.objects.filter(user=request.user)
    return Response(
        {
            "period": period,
            "start_date": start_date.isoformat(),
            "end_date": today.isoformat(),
            "study_minutes": period_activities.filter(
                activity_type="study_session"
            ).aggregate(total=Sum("duration_minutes"))["total"]
            or 0,
            "notes_total": LearningResource.objects.filter(
                resource_type="notes"
            ).count(),
            "notes_new": LearningResource.objects.filter(
                resource_type="notes",
                uploaded_at__date__gte=start_date,
                uploaded_at__date__lte=today,
            ).count(),
            "flashcards_total": flashcards.count(),
            "flashcards_mastered": flashcards.filter(is_mastered=True).count(),
            "flashcards_reviewed": period_activities.filter(
                activity_type="flashcard_reviewed"
            ).count(),
            "quizzes_completed": quiz_activities.count(),
            "quiz_average": quiz_activities.aggregate(value=Avg("score"))["value"],
            "chart": chart,
        }
    )


@api_view(["GET"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAdminUser])
def administration_summary(request):
    since = timezone.now() - timedelta(days=7)
    recent = LearningActivity.objects.select_related("user", "unit")[:8]
    return Response(
        {
            "students": User.objects.filter(is_staff=False).count(),
            "units": Unit.objects.count(),
            "resources": LearningResource.objects.count(),
            "activity_this_week": LearningActivity.objects.filter(
                created_at__gte=since,
            ).count(),
            "new_contact_messages": ContactMessage.objects.filter(
                status="new"
            ).count(),
            "recent_activity": [
                {
                    "student": activity.user.first_name or activity.user.username,
                    "unit": activity.unit.name if activity.unit else "General study",
                    "activity_type": activity.get_activity_type_display(),
                    "created_at": activity.created_at,
                }
                for activity in recent
            ],
        }
    )

        