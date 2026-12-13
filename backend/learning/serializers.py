from django.contrib.auth.models import User
from django.core.exceptions import ValidationError as DjangoValidationError
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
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


class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = '__all__'

class LearningResourceSerializer(serializers.ModelSerializer):
    unit_name = serializers.CharField(source="unit.name", read_only=True)

    class Meta:
        model = LearningResource
        fields = '__all__'  


class QuizQuestionSerializer(serializers.ModelSerializer):
    options = serializers.SerializerMethodField()

    class Meta:
        model = QuizQuestion
        fields = ["id", "order", "topic", "prompt", "options"]

    def get_options(self, question):
        return {
            "A": question.option_a,
            "B": question.option_b,
            "C": question.option_c,
            "D": question.option_d,
        }


class QuizListSerializer(serializers.ModelSerializer):
    unit_id = serializers.IntegerField(source="unit.id", read_only=True)
    unit_name = serializers.CharField(source="unit.name", read_only=True)
    unit_code = serializers.CharField(source="unit.code", read_only=True)
    question_count = serializers.IntegerField(read_only=True)
    attempt_count = serializers.IntegerField(read_only=True)
    latest_score = serializers.IntegerField(read_only=True, allow_null=True)
    status = serializers.SerializerMethodField()
    can_attempt = serializers.SerializerMethodField()

    class Meta:
        model = Quiz
        fields = [
            "id",
            "title",
            "unit_id",
            "unit_name",
            "unit_code",
            "question_count",
            "is_published",
            "allow_retakes",
            "attempt_count",
            "latest_score",
            "status",
            "can_attempt",
        ]

    def get_status(self, quiz):
        return "Completed" if quiz.attempt_count else "Available"

    def get_can_attempt(self, quiz):
        return quiz.allow_retakes or not quiz.attempt_count


class QuizAttemptSerializer(serializers.ModelSerializer):
    quiz_title = serializers.CharField(source="quiz.title", read_only=True)
    unit_name = serializers.CharField(source="quiz.unit.name", read_only=True)
    unit_code = serializers.CharField(source="quiz.unit.code", read_only=True)

    class Meta:
        model = QuizAttempt
        fields = [
            "id",
            "quiz",
            "quiz_title",
            "unit_name",
            "unit_code",
            "attempt_number",
            "correct_count",
            "total_questions",
            "score",
            "completed_at",
        ]
        read_only_fields = fields


class QuizAttemptDetailSerializer(QuizAttemptSerializer):
    class Meta(QuizAttemptSerializer.Meta):
        fields = QuizAttemptSerializer.Meta.fields + ["review"]


class QuizAnswerSubmissionSerializer(serializers.Serializer):
    question_id = serializers.IntegerField(min_value=1)
    selected_option = serializers.ChoiceField(choices=QuizQuestion.OPTION_CHOICES)


class QuizSubmissionSerializer(serializers.Serializer):
    quiz_id = serializers.PrimaryKeyRelatedField(
        queryset=Quiz.objects.filter(is_published=True),
        source="quiz",
    )
    answers = QuizAnswerSubmissionSerializer(many=True, allow_empty=False)

    def validate_answers(self, answers):
        question_ids = [answer["question_id"] for answer in answers]
        if len(question_ids) != len(set(question_ids)):
            raise serializers.ValidationError("Each question can only be answered once.")
        return answers


class StudentRegistrationSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="first_name", max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["name", "email", "password", "confirm_password"]

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        email = validated_data["email"].strip().lower()
        return User.objects.create_user(
            username=email,
            email=email,
            first_name=validated_data["first_name"].strip(),
            password=validated_data["password"],
        )


class LearningActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = LearningActivity
        fields = [
            "id",
            "unit",
            "activity_type",
            "duration_minutes",
            "score",
            "created_at",
        ]
        read_only_fields = ["id", "created_at"]

    def validate_activity_type(self, value):
        if value not in {
            "unit_opened",
            "resource_opened",
            "unit_completed",
            "quiz_completed",
            "flashcard_reviewed",
            "study_session",
        }:
            raise serializers.ValidationError("Unsupported activity type.")
        if value == "quiz_completed":
            raise serializers.ValidationError(
                "Quiz completion is recorded when you submit a quiz."
            )
        return value

    def validate(self, attrs):
        activity_type = attrs["activity_type"]
        if activity_type == "unit_completed" and not attrs.get("unit"):
            raise serializers.ValidationError(
                {"unit": "Select a unit before marking it complete."}
            )
        if activity_type == "study_session":
            duration = attrs.get("duration_minutes")
            if not duration or duration > 600:
                raise serializers.ValidationError(
                    {"duration_minutes": "Study time must be between 1 and 600 minutes."}
                )
        if activity_type == "quiz_completed":
            score = attrs.get("score")
            if score is None or score > 100:
                raise serializers.ValidationError(
                    {"score": "Enter a quiz score between 0 and 100."}
                )
        return attrs


class FlashcardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flashcard
        fields = [
            "id",
            "unit",
            "front",
            "back",
            "is_mastered",
            "review_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "is_mastered",
            "review_count",
            "created_at",
            "updated_at",
        ]


class PlannerTaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = PlannerTask
        fields = ["id", "title", "description", "due_date", "completed", "created_at"]
        read_only_fields = ["id", "created_at"]


class BookmarkSerializer(serializers.ModelSerializer):
    resource_detail = LearningResourceSerializer(source="resource", read_only=True)

    class Meta:
        model = Bookmark
        fields = ["id", "resource", "resource_detail", "created_at"]
        read_only_fields = ["id", "created_at"]


class ContactMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContactMessage
        fields = ["id", "subject", "message", "status", "created_at"]
        read_only_fields = ["id", "status", "created_at"]


class StudentProfileSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="user.first_name", max_length=150, required=False)
    email = serializers.EmailField(source="user.email", required=False)
    profile_picture = serializers.FileField(
        required=False,
        allow_null=True,
    )

    class Meta:
        model = StudentProfile
        fields = [
            "name",
            "email",
            "university",
            "programme",
            "academic_year",
            "profile_picture",
            "appearance",
            "theme",
            "language",
            "high_contrast",
            "font_size",
            "reading_preference",
            "study_reminders",
            "quiz_reminders",
            "announcements",
            "study_goal_minutes",
            "preferred_study_time",
            "revision_reminders",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Name cannot be empty.")
        return value

    def validate_email(self, value):
        user = self.instance.user
        if User.objects.exclude(pk=user.pk).filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.strip().lower()

    def validate_profile_picture(self, value):
        if value is None:
            return value
        content_type = getattr(value, "content_type", None)
        signatures = {
            "image/jpeg": (b"\xff\xd8\xff",),
            "image/png": (b"\x89PNG\r\n\x1a\n",),
            "image/webp": (b"RIFF",),
        }
        signature = value.read(12)
        value.seek(0)
        valid_signature = any(
            signature.startswith(prefix) for prefix in signatures.get(content_type, ())
        )
        if content_type == "image/webp":
            valid_signature = signature.startswith(b"RIFF") and signature[8:12] == b"WEBP"
        if not valid_signature:
            raise serializers.ValidationError("Upload a JPG, PNG, or WebP image.")
        if value.size > 5 * 1024 * 1024:
            raise serializers.ValidationError("Profile pictures must be 5 MB or smaller.")
        return value

    def validate_study_goal_minutes(self, value):
        if value < 15 or value > 600:
            raise serializers.ValidationError("Choose a daily study goal from 15 to 600 minutes.")
        return value

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", {})
        user = instance.user
        if "first_name" in user_data:
            user.first_name = user_data["first_name"]
        if "email" in user_data:
            user.email = user_data["email"]
            user.username = user_data["email"]
        if user_data:
            user.save()
        return super().update(instance, validated_data)


class StudentPasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError(
                {"current_password": "Your current password is incorrect."}
            )
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "The new passwords do not match."}
            )
        try:
            validate_password(attrs["new_password"], user)
        except DjangoValidationError as error:
            raise serializers.ValidationError(
                {"new_password": list(error.messages)}
            ) from error
        return attrs

    def save(self, **kwargs):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user