from django.db import models
from django.contrib.auth.models import User


class Unit(models.Model):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20)
    year = models.CharField(max_length=20)
    semester = models.CharField(max_length=20)

    def __str__(self):
        return self.name

class LearningResource(models.Model):
    RESOURCE_TYPES = [
        ("notes", "Lecture Notes"),
        ("slides", "Study Slides"),
        ("papers", "Question Papers"),
        ("practice_questions", "Practice Questions"),
        ("quizzes", "Quizzes"),
        ("references", "References"),
    ]

    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name="resources"
    )

    title = models.CharField(max_length=200)
    resource_type = models.CharField(
        max_length=20,
        choices=RESOURCE_TYPES
    )

    description = models.TextField(blank=True)
    file = models.FileField(upload_to="learning_resources/")

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class LearningActivity(models.Model):
    ACTIVITY_TYPES = [
        ("unit_opened", "Opened a unit"),
        ("resource_opened", "Opened a resource"),
        ("unit_completed", "Completed a unit"),
        ("quiz_completed", "Completed a quiz"),
        ("flashcard_reviewed", "Reviewed a flashcard"),
        ("study_session", "Study session"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="learning_activities",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="learning_activities",
    )
    activity_type = models.CharField(max_length=30, choices=ACTIVITY_TYPES)
    duration_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    score = models.PositiveSmallIntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "unit", "activity_type"],
                condition=models.Q(activity_type="unit_completed"),
                name="one_unit_completion_per_student",
            )
        ]

    def __str__(self):
        return f"{self.user.username}: {self.get_activity_type_display()}"


class Quiz(models.Model):
    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name="quizzes",
    )
    title = models.CharField(max_length=200)
    is_published = models.BooleanField(default=False)
    allow_retakes = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["unit__code", "title"]

    def __str__(self):
        return f"{self.unit.code} · {self.title}"


class QuizQuestion(models.Model):
    OPTION_CHOICES = [(letter, letter) for letter in "ABCD"]

    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.CASCADE,
        related_name="quiz_questions",
    )
    order = models.PositiveSmallIntegerField()
    topic = models.CharField(max_length=100, blank=True)
    prompt = models.TextField()
    option_a = models.CharField(max_length=500)
    option_b = models.CharField(max_length=500)
    option_c = models.CharField(max_length=500)
    option_d = models.CharField(max_length=500)
    correct_option = models.CharField(max_length=1, choices=OPTION_CHOICES)
    explanation = models.TextField()

    class Meta:
        ordering = ["order"]
        constraints = [
            models.UniqueConstraint(
                fields=["quiz", "order"],
                name="unique_quiz_question_order_per_quiz",
            )
        ]

    def __str__(self):
        return f"{self.quiz.unit.code} · Question {self.order}"


class QuizAttempt(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="quiz_attempts",
    )
    quiz = models.ForeignKey(
        Quiz,
        on_delete=models.CASCADE,
        related_name="attempts",
    )
    attempt_number = models.PositiveIntegerField()
    correct_count = models.PositiveSmallIntegerField()
    total_questions = models.PositiveSmallIntegerField()
    score = models.PositiveSmallIntegerField()
    review = models.JSONField(default=list)
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-completed_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "quiz", "attempt_number"],
                name="unique_student_quiz_attempt_number",
            )
        ]

    def __str__(self):
        return f"{self.user.username} · {self.quiz.title} · Attempt {self.attempt_number}"


class Flashcard(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="flashcards",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="flashcards",
    )
    front = models.CharField(max_length=500)
    back = models.TextField()
    is_mastered = models.BooleanField(default=False)
    review_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.front


class PlannerTask(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="planner_tasks",
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    due_date = models.DateField(null=True, blank=True)
    completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["completed", "due_date", "-created_at"]

    def __str__(self):
        return self.title


class Bookmark(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="learning_bookmarks",
    )
    resource = models.ForeignKey(
        LearningResource,
        on_delete=models.CASCADE,
        related_name="student_bookmarks",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "resource"],
                name="one_bookmark_per_student_resource",
            )
        ]

    def __str__(self):
        return f"{self.user.username}: {self.resource.title}"


class ContactMessage(models.Model):
    STATUS_CHOICES = [
        ("new", "New"),
        ("read", "Read"),
        ("resolved", "Resolved"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="contact_messages",
    )
    subject = models.CharField(max_length=150)
    message = models.TextField(max_length=4000)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="new")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} ({self.get_status_display()})"


class StudentProfile(models.Model):
    YEAR_CHOICES = [
        ("Year 1", "Year 1"),
        ("Year 2", "Year 2"),
        ("Year 3", "Year 3"),
        ("Year 4", "Year 4"),
        ("Other", "Other"),
    ]
    APPEARANCE_CHOICES = [
        ("light", "Light"),
        ("dark", "Dark"),
    ]
    THEME_CHOICES = [
        ("purple", "Purple"),
        ("ocean", "Ocean blue"),
        ("forest", "Forest green"),
    ]
    LANGUAGE_CHOICES = [
        ("en", "English"),
        ("sw", "Kiswahili"),
    ]
    FONT_SIZE_CHOICES = [
        ("small", "Small"),
        ("medium", "Medium"),
        ("large", "Large"),
    ]
    READING_CHOICES = [
        ("standard", "Standard"),
        ("spacious", "Comfortable spacing"),
        ("dyslexia_friendly", "Dyslexia-friendly"),
    ]
    STUDY_TIME_CHOICES = [
        ("morning", "Morning"),
        ("afternoon", "Afternoon"),
        ("evening", "Evening"),
        ("flexible", "Flexible"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    university = models.CharField(
        max_length=200,
        default="Jomo Kenyatta University of Agriculture and Technology",
    )
    programme = models.CharField(max_length=200, blank=True)
    academic_year = models.CharField(
        max_length=20,
        choices=YEAR_CHOICES,
        default="Year 1",
    )
    profile_picture = models.FileField(
        upload_to="student_profiles/",
        null=True,
        blank=True,
    )
    appearance = models.CharField(
        max_length=10,
        choices=APPEARANCE_CHOICES,
        default="light",
    )
    theme = models.CharField(max_length=10, choices=THEME_CHOICES, default="purple")
    language = models.CharField(max_length=5, choices=LANGUAGE_CHOICES, default="en")
    high_contrast = models.BooleanField(default=False)
    font_size = models.CharField(max_length=10, choices=FONT_SIZE_CHOICES, default="medium")
    reading_preference = models.CharField(
        max_length=20,
        choices=READING_CHOICES,
        default="standard",
    )
    study_reminders = models.BooleanField(default=True)
    quiz_reminders = models.BooleanField(default=True)
    announcements = models.BooleanField(default=True)
    study_goal_minutes = models.PositiveSmallIntegerField(default=60)
    preferred_study_time = models.CharField(
        max_length=10,
        choices=STUDY_TIME_CHOICES,
        default="flexible",
    )
    revision_reminders = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile for {self.user.username}"