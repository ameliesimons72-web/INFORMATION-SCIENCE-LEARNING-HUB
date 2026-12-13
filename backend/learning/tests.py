import tempfile

from django.test import TestCase
from django.test import override_settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from .models import LearningActivity, LearningResource, Quiz, QuizAttempt, QuizQuestion, Unit


class LearningResourceListViewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.unit = Unit.objects.create(
            name="Fundamentals of computer systems",
            code="HBC 2106",
            year="Year 1",
            semester="Semester 2",
        )
        self.other_unit = Unit.objects.create(
            name="Information and Society",
            code="HBC 2101",
            year="Year 1",
            semester="Semester 1",
        )
        LearningResource.objects.create(
            unit=self.unit,
            title="Computer systems notes",
            resource_type="notes",
            file="learning_resources/computer-systems.pdf",
        )
        LearningResource.objects.create(
            unit=self.other_unit,
            title="Information and Society notes",
            resource_type="notes",
            file="learning_resources/information-society.pdf",
        )
        LearningResource.objects.create(
            unit=self.unit,
            title="Computer systems slides",
            resource_type="slides",
            file="learning_resources/computer-systems.pptx",
        )
        LearningResource.objects.create(
            unit=self.other_unit,
            title="Information and Society slides",
            resource_type="slides",
            file="learning_resources/information-society.pptx",
        )
        LearningResource.objects.create(
            unit=self.unit,
            title="Computer systems question paper",
            resource_type="papers",
            file="learning_resources/computer-systems-question-paper.pdf",
        )
        LearningResource.objects.create(
            unit=self.other_unit,
            title="Information and Society question paper",
            resource_type="papers",
            file="learning_resources/information-society-question-paper.pdf",
        )
        LearningResource.objects.create(
            unit=self.unit,
            title="Computer systems practice questions",
            resource_type="practice_questions",
            file="learning_resources/computer-systems-practice-questions.pdf",
        )
        LearningResource.objects.create(
            unit=self.other_unit,
            title="Information and Society practice questions",
            resource_type="practice_questions",
            file="learning_resources/information-society-practice-questions.pdf",
        )
        LearningResource.objects.create(
            unit=self.unit,
            title="Computer systems quiz",
            resource_type="quizzes",
            file="learning_resources/computer-systems-quiz.pdf",
        )
        LearningResource.objects.create(
            unit=self.other_unit,
            title="Information and Society quiz",
            resource_type="quizzes",
            file="learning_resources/information-society-quiz.pdf",
        )
        LearningResource.objects.create(
            unit=self.unit,
            title="Computer systems reference",
            resource_type="references",
            file="learning_resources/computer-systems-reference.pdf",
        )
        LearningResource.objects.create(
            unit=self.other_unit,
            title="Information and Society reference",
            resource_type="references",
            file="learning_resources/information-society-reference.pdf",
        )

    def test_unit_name_filter_is_case_insensitive(self):
        response = self.client.get(
            "/api/learning-resources/",
            {"unit_name": "FUNDAMENTALS OF COMPUTER SYSTEMS", "resource_type": "notes"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Computer systems notes")

    def test_slides_are_limited_to_the_selected_unit(self):
        response = self.client.get(
            "/api/learning-resources/",
            {
                "unit_name": "Fundamentals of computer systems",
                "resource_type": "slides",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Computer systems slides")

    def test_question_papers_are_limited_to_the_selected_unit(self):
        response = self.client.get(
            "/api/learning-resources/",
            {
                "unit_name": "Fundamentals of computer systems",
                "resource_type": "papers",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["title"],
            "Computer systems question paper",
        )

    def test_practice_questions_quizzes_and_references_are_unit_filtered(self):
        resources = (
            ("practice_questions", "Computer systems practice questions"),
            ("quizzes", "Computer systems quiz"),
            ("references", "Computer systems reference"),
        )

        for resource_type, title in resources:
            with self.subTest(resource_type=resource_type):
                response = self.client.get(
                    "/api/learning-resources/",
                    {
                        "unit_name": "Fundamentals of computer systems",
                        "resource_type": resource_type,
                    },
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(len(response.data), 1)
                self.assertEqual(response.data[0]["title"], title)

    def test_resource_search_matches_titles_and_unit_codes(self):
        title_results = self.client.get(
            "/api/learning-resources/",
            {"search": "computer systems slides"},
        )
        code_results = self.client.get(
            "/api/learning-resources/",
            {"search": "HBC 2106"},
        )

        self.assertEqual(
            [resource["title"] for resource in title_results.data],
            ["Computer systems slides"],
        )
        self.assertEqual(len(code_results.data), 6)

    def test_unit_search_matches_names_and_codes(self):
        response = self.client.get("/api/units/", {"search": "HBC 2106"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["name"], self.unit.name)

    def test_resources_can_be_filtered_by_unit_id(self):
        response = self.client.get(
            "/api/learning-resources/",
            {"unit_id": self.unit.id, "resource_type": "notes"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["unit"], self.unit.id)


class InteractiveQuizApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="quiz-student@example.com",
            email="quiz-student@example.com",
            password="strong-test-password",
        )
        self.unit = Unit.objects.create(
            name="Information Processing and Organisation I",
            code="BIS 2201",
            year="Year 2",
            semester="Semester 1",
        )
        self.quiz = Quiz.objects.create(
            unit=self.unit,
            title="Information Organisation Quiz",
            is_published=True,
        )
        self.questions = [
            QuizQuestion.objects.create(
                quiz=self.quiz,
                unit=self.unit,
                order=1,
                topic="Catalogues",
                prompt="What does a library catalogue help users do?",
                option_a="Identify and locate resources",
                option_b="Set staff salaries",
                option_c="Repair a network",
                option_d="Print currency",
                correct_option="A",
                explanation="A catalogue describes and provides access to a collection.",
            ),
            QuizQuestion.objects.create(
                quiz=self.quiz,
                unit=self.unit,
                order=2,
                topic="Classification",
                prompt="What does classification support?",
                option_a="Password recovery",
                option_b="Subject arrangement",
                option_c="Book pricing",
                option_d="Staff recruitment",
                correct_option="B",
                explanation="Classification organises resources by subject.",
            ),
        ]
        from rest_framework.authtoken.models import Token

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=self.user).key}"
        )

    def test_questions_do_not_expose_answers_before_submission(self):
        response = self.client.get(
            f"/api/quizzes/{self.quiz.id}/questions/",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        self.assertEqual(response.data[0]["options"]["A"], "Identify and locate resources")
        self.assertNotIn("correct_option", response.data[0])

    def test_only_published_quizzes_with_questions_are_listed(self):
        Quiz.objects.create(
            unit=self.unit,
            title="Draft Quiz",
            is_published=False,
        )
        response = self.client.get("/api/quizzes/", {"unit_id": self.unit.id})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([quiz["id"] for quiz in response.data], [self.quiz.id])
        self.assertEqual(response.data[0]["question_count"], 2)
        self.assertEqual(response.data[0]["status"], "Available")

    def test_submission_returns_marks_and_saves_progress_score(self):
        response = self.client.post(
            "/api/quizzes/submit/",
            {
                "quiz_id": self.quiz.id,
                "answers": [
                    {"question_id": self.questions[0].id, "selected_option": "A"},
                    {"question_id": self.questions[1].id, "selected_option": "D"},
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["correct"], 1)
        self.assertEqual(response.data["total"], 2)
        self.assertEqual(response.data["score"], 50)
        self.assertTrue(response.data["results"][0]["is_correct"])
        self.assertEqual(response.data["results"][1]["correct_option"], "B")
        self.assertEqual(response.data["attempt_number"], 1)
        self.assertEqual(len(response.data["review"]), 2)
        self.assertIn("explanation", response.data["review"][0])
        attempt = QuizAttempt.objects.get(user=self.user, quiz=self.quiz)
        self.assertEqual(attempt.score, 50)
        self.assertEqual(attempt.attempt_number, 1)
        activity = LearningActivity.objects.get(
            user=self.user,
            activity_type="quiz_completed",
            unit=self.unit,
        )
        self.assertEqual(activity.score, 50)

    def test_attempt_history_is_private_and_retakes_increment_attempt_number(self):
        first_submission = {
            "quiz_id": self.quiz.id,
            "answers": [
                {"question_id": self.questions[0].id, "selected_option": "A"},
                {"question_id": self.questions[1].id, "selected_option": "B"},
            ],
        }
        first = self.client.post(
            "/api/quizzes/submit/",
            first_submission,
            format="json",
        )
        second = self.client.post(
            "/api/quizzes/submit/",
            first_submission,
            format="json",
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.data["attempt_number"], 2)

        history = self.client.get("/api/quizzes/attempts/")
        detail = self.client.get(
            f"/api/quizzes/attempts/{first.data['attempt_id']}/"
        )
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.data), 2)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["review"]), 2)

        another_user = User.objects.create_user(
            username="another-quiz-student@example.com",
            email="another-quiz-student@example.com",
            password="strong-test-password",
        )
        self.client.force_authenticate(user=another_user)
        private_detail = self.client.get(
            f"/api/quizzes/attempts/{first.data['attempt_id']}/"
        )
        self.assertEqual(private_detail.status_code, 404)

    def test_retakes_can_be_disabled(self):
        self.quiz.allow_retakes = False
        self.quiz.save()
        payload = {
            "quiz_id": self.quiz.id,
            "answers": [
                {"question_id": self.questions[0].id, "selected_option": "A"},
                {"question_id": self.questions[1].id, "selected_option": "B"},
            ],
        }
        first = self.client.post("/api/quizzes/submit/", payload, format="json")
        second = self.client.post("/api/quizzes/submit/", payload, format="json")

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(QuizAttempt.objects.filter(user=self.user).count(), 1)

    def test_submission_requires_every_question(self):
        response = self.client.post(
            "/api/quizzes/submit/",
            {
                "quiz_id": self.quiz.id,
                "answers": [
                    {"question_id": self.questions[0].id, "selected_option": "A"},
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertFalse(
            LearningActivity.objects.filter(
                user=self.user,
                activity_type="quiz_completed",
            ).exists()
        )


class StudentAccountAndActivityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.unit = Unit.objects.create(
            name="Archives Administration",
            code="HBC 2201",
            year="Year 2",
            semester="Semester 1",
        )

    def register(
        self,
        email="faith@example.com",
        password="SafePass!2026Strong",
        confirm_password=None,
    ):
        confirm_password = confirm_password or password
        return self.client.post(
            "/api/auth/register/",
            {
                "name": "Faith Kamau",
                "email": email,
                "password": password,
                "confirm_password": confirm_password,
            },
            format="json",
        )

    def test_registration_signs_student_in_and_rejects_duplicate_email(self):
        response = self.register()

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["user"]["name"], "Faith Kamau")
        self.assertTrue(response.data["token"])
        mismatch = self.register(
            email="mismatch@example.com",
            confirm_password="DifferentPass!2026Strong",
        )
        self.assertEqual(mismatch.status_code, 400)
        duplicate = self.register(email="FAITH@example.com")
        self.assertEqual(duplicate.status_code, 400)

    def test_activity_is_private_and_completion_is_idempotent(self):
        registration = self.register()
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {registration.data['token']}"
        )

        first = self.client.post(
            "/api/activity/",
            {"unit": self.unit.id, "activity_type": "unit_completed"},
            format="json",
        )
        repeated = self.client.post(
            "/api/activity/",
            {"unit": self.unit.id, "activity_type": "unit_completed"},
            format="json",
        )
        summary = self.client.get("/api/activity/summary/")

        self.assertEqual(first.status_code, 201)
        self.assertEqual(repeated.status_code, 201)
        self.assertEqual(first.data["id"], repeated.data["id"])
        self.assertEqual(summary.data["completed_units"], 1)
        self.assertEqual(summary.data["completed_unit_ids"], [self.unit.id])
        self.assertEqual(len(summary.data["weekly_activity"]), 7)

        logout = self.client.post("/api/auth/logout/")
        self.assertEqual(logout.status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

        other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="AnotherSafePass!2026",
        )
        other_client = APIClient()
        from rest_framework.authtoken.models import Token

        other_client.credentials(
            HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=other_user).key}"
        )
        self.assertEqual(
            other_client.get("/api/activity/summary/").data["completed_units"],
            0,
        )

    def test_administration_summary_requires_staff(self):
        registration = self.register()
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {registration.data['token']}"
        )
        self.assertEqual(self.client.get("/api/admin/dashboard/").status_code, 403)

        administrator = User.objects.create_user(
            username="admin@example.com",
            email="admin@example.com",
            password="AnotherSafePass!2026",
            is_staff=True,
        )
        from rest_framework.authtoken.models import Token

        self.client.credentials(
            HTTP_AUTHORIZATION=f"Token {Token.objects.create(user=administrator).key}"
        )
        response = self.client.get("/api/admin/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["students"], 1)
        self.assertEqual(response.data["units"], 1)


class StudentStudyToolsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="student@example.com",
            email="student@example.com",
            password="SafePass!2026Strong",
            first_name="Student",
        )
        self.other_user = User.objects.create_user(
            username="other@example.com",
            email="other@example.com",
            password="SafePass!2026Strong",
        )
        from rest_framework.authtoken.models import Token

        self.token = Token.objects.create(user=self.user)
        self.other_token = Token.objects.create(user=self.other_user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        self.unit = Unit.objects.create(
            name="Information Retrieval",
            code="HBC 2202",
            year="Year 2",
            semester="Semester 1",
        )
        self.resource = LearningResource.objects.create(
            unit=self.unit,
            title="Search strategies notes",
            resource_type="notes",
            file="learning_resources/search-strategies.pdf",
        )

    def test_flashcard_reviews_are_private_and_count_toward_progress(self):
        created = self.client.post(
            "/api/flashcards/",
            {
                "unit": self.unit.id,
                "front": "What is information retrieval?",
                "back": "Finding relevant information in a collection.",
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        card_id = created.data["id"]

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.other_token.key}")
        self.assertEqual(self.client.get("/api/flashcards/").data, [])
        self.assertEqual(self.client.get(f"/api/flashcards/{card_id}/").status_code, 404)

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")
        reviewed = self.client.post(
            f"/api/flashcards/{card_id}/review/",
            {"mastered": True},
            format="json",
        )
        progress = self.client.get("/api/progress/summary/")

        self.assertEqual(reviewed.status_code, 200)
        self.assertTrue(reviewed.data["is_mastered"])
        self.assertEqual(reviewed.data["review_count"], 1)
        self.assertEqual(progress.data["flashcards_total"], 1)
        self.assertEqual(progress.data["flashcards_mastered"], 1)
        self.assertEqual(progress.data["flashcards_reviewed"], 1)
        self.assertEqual(
            LearningActivity.objects.filter(
                user=self.user,
                activity_type="flashcard_reviewed",
            ).count(),
            1,
        )

    def test_progress_summary_aggregates_real_study_and_quiz_activity(self):
        session = self.client.post(
            "/api/activity/",
            {"activity_type": "study_session", "duration_minutes": 45},
            format="json",
        )
        published_quiz = Quiz.objects.create(
            unit=self.unit,
            title="Search Strategies Quiz",
            is_published=True,
        )
        questions = [
            QuizQuestion.objects.create(
                quiz=published_quiz,
                unit=self.unit,
                order=order,
                prompt=f"Question {order}",
                option_a="Correct answer",
                option_b="Wrong answer",
                option_c="Wrong answer",
                option_d="Wrong answer",
                correct_option="A",
                explanation="Explanation",
            )
            for order in range(1, 8)
        ]
        questions[-1].correct_option = "B"
        questions[-1].save(update_fields=["correct_option"])
        quiz = self.client.post(
            "/api/quizzes/submit/",
            {
                "quiz_id": published_quiz.id,
                "answers": [
                    {
                        "question_id": question.id,
                        "selected_option": "A",
                    }
                    for question in questions
                ],
            },
            format="json",
        )

        response = self.client.get("/api/progress/summary/?period=week")

        self.assertEqual(session.status_code, 201)
        self.assertEqual(quiz.status_code, 200)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["study_minutes"], 45)
        self.assertEqual(response.data["quizzes_completed"], 1)
        self.assertEqual(response.data["quiz_average"], 86.0)
        self.assertEqual(response.data["notes_total"], 1)
        self.assertEqual(len(response.data["chart"]), 7)
        today = response.data["chart"][-1]
        self.assertEqual(today["study_minutes"], 45)
        self.assertEqual(today["study_hours"], 0.8)
        self.assertEqual(today["quiz_score"], 86.0)

    def test_planner_bookmarks_and_contact_messages_are_student_owned(self):
        task = self.client.post(
            "/api/planner/tasks/",
            {"title": "Revise search strategies", "due_date": "2026-12-20"},
            format="json",
        )
        bookmark = self.client.post(
            "/api/bookmarks/",
            {"resource": self.resource.id},
            format="json",
        )
        message = self.client.post(
            "/api/contact/messages/",
            {"subject": "Resource question", "message": "Could you add an updated copy?"},
            format="json",
        )

        self.assertEqual(task.status_code, 201)
        self.assertEqual(bookmark.status_code, 201)
        self.assertEqual(bookmark.data["resource_detail"]["unit_name"], self.unit.name)
        self.assertEqual(message.status_code, 201)
        self.assertEqual(message.data["subject"], "Resource question")

        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.other_token.key}")
        self.assertEqual(self.client.get("/api/planner/tasks/").data, [])
        self.assertEqual(self.client.get("/api/bookmarks/").data, [])

    def test_progress_rejects_unknown_period_and_invalid_metric_values(self):
        invalid_period = self.client.get("/api/progress/summary/?period=year")
        long_session = self.client.post(
            "/api/activity/",
            {"activity_type": "study_session", "duration_minutes": 601},
            format="json",
        )
        invalid_score = self.client.post(
            "/api/activity/",
            {"activity_type": "quiz_completed", "score": 101},
            format="json",
        )

        self.assertEqual(invalid_period.status_code, 400)
        self.assertEqual(long_session.status_code, 400)
        self.assertEqual(invalid_score.status_code, 400)


class StudentProfileAndSettingsTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username="profile@example.com",
            email="profile@example.com",
            password="OriginalSafePass!2026",
            first_name="Profile Student",
        )
        from rest_framework.authtoken.models import Token

        self.token = Token.objects.create(user=self.user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

    def test_profile_and_preferences_are_saved_to_the_student_account(self):
        initial = self.client.get("/api/profile/")
        updated = self.client.patch(
            "/api/profile/",
            {
                "name": "New Student Name",
                "email": "new.profile@example.com",
                "university": "Example University",
                "programme": "Information Science",
                "academic_year": "Year 3",
                "appearance": "dark",
                "theme": "ocean",
                "language": "sw",
                "study_reminders": False,
                "study_goal_minutes": 120,
                "preferred_study_time": "evening",
            },
            format="json",
        )

        self.assertEqual(initial.status_code, 200)
        self.assertEqual(
            initial.data["university"],
            "Jomo Kenyatta University of Agriculture and Technology",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["name"], "New Student Name")
        self.assertEqual(updated.data["academic_year"], "Year 3")
        self.assertEqual(updated.data["appearance"], "dark")
        self.assertFalse(updated.data["study_reminders"])
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "new.profile@example.com")
        self.assertEqual(self.user.username, "new.profile@example.com")
        self.assertEqual(
            self.client.post(
                "/api/auth/login/",
                {
                    "email": "new.profile@example.com",
                    "password": "OriginalSafePass!2026",
                },
                format="json",
            ).status_code,
            200,
        )

    def test_password_change_checks_current_and_confirmation_passwords(self):
        mismatch = self.client.post(
            "/api/auth/password/",
            {
                "current_password": "OriginalSafePass!2026",
                "new_password": "DifferentSafePass!2026",
                "confirm_password": "MismatchSafePass!2026",
            },
            format="json",
        )
        wrong_current = self.client.post(
            "/api/auth/password/",
            {
                "current_password": "wrong",
                "new_password": "DifferentSafePass!2026",
                "confirm_password": "DifferentSafePass!2026",
            },
            format="json",
        )
        changed = self.client.post(
            "/api/auth/password/",
            {
                "current_password": "OriginalSafePass!2026",
                "new_password": "DifferentSafePass!2026",
                "confirm_password": "DifferentSafePass!2026",
            },
            format="json",
        )

        self.assertEqual(mismatch.status_code, 400)
        self.assertEqual(wrong_current.status_code, 400)
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 200)
        self.assertEqual(
            self.client.post(
                "/api/auth/login/",
                {"email": self.user.email, "password": "DifferentSafePass!2026"},
                format="json",
            ).status_code,
            200,
        )

    def test_sessions_show_only_the_current_token_and_profile_rejects_non_images(self):
        sessions = self.client.get("/api/auth/sessions/")
        bad_picture = self.client.patch(
            "/api/profile/",
            {
                "profile_picture": SimpleUploadedFile(
                    "not-an-image.txt",
                    b"not an image",
                    content_type="text/plain",
                )
            },
            format="multipart",
        )

        self.assertEqual(sessions.status_code, 200)
        self.assertTrue(sessions.data["single_session_policy"])
        self.assertEqual(len(sessions.data["sessions"]), 1)
        self.assertTrue(sessions.data["sessions"][0]["is_current"])
        self.assertEqual(bad_picture.status_code, 400)

    def test_profile_picture_upload_is_saved(self):
        with tempfile.TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                response = self.client.patch(
                    "/api/profile/",
                    {
                        "profile_picture": SimpleUploadedFile(
                            "avatar.png",
                            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                            b"\x00\x00\x00\x01\x00\x00\x00\x01\x08\x06\x00\x00\x00"
                            b"\x1f\x15\xc4\x89\x00\x00\x00\x0bIDAT\x08\xd7c\xf8"
                            b"\x0f\x00\x01\x01\x01\x00\x18\xdd\x8d\xb4"
                            b"\x00\x00\x00\x00IEND\xaeB`\x82",
                            content_type="image/png",
                        )
                    },
                    format="multipart",
                )

        self.assertEqual(response.status_code, 200)
        self.assertIn("student_profiles/avatar", response.data["profile_picture"])
