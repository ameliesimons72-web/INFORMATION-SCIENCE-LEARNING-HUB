from django.contrib import admin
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


@admin.register(Unit)
class UnitAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "year", "semester")
    search_fields = ("name", "code")
    list_filter = ("year", "semester")


@admin.register(LearningResource)
class LearningResourceAdmin(admin.ModelAdmin):
    list_display = ("title", "unit", "resource_type", "uploaded_at")
    search_fields = ("title", "unit__name", "unit__code")
    list_filter = ("resource_type", "unit__year", "unit__semester")


class QuizQuestionInline(admin.TabularInline):
    model = QuizQuestion
    fields = (
        "order",
        "topic",
        "prompt",
        "option_a",
        "option_b",
        "option_c",
        "option_d",
        "correct_option",
        "explanation",
    )
    extra = 1


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "unit", "is_published", "allow_retakes", "updated_at")
    list_filter = ("is_published", "allow_retakes", "unit__year", "unit__semester")
    search_fields = ("title", "unit__name", "unit__code")
    list_editable = ("is_published", "allow_retakes")
    inlines = [QuizQuestionInline]

    def save_related(self, request, form, formsets, change):
        super().save_related(request, form, formsets, change)
        form.instance.questions.exclude(unit=form.instance.unit).update(
            unit=form.instance.unit
        )

    def save_formset(self, request, form, formset, change):
        if formset.model is not QuizQuestion:
            return super().save_formset(request, form, formset, change)

        instances = formset.save(commit=False)
        for deleted_object in formset.deleted_objects:
            deleted_object.delete()
        for instance in instances:
            instance.unit = form.instance.unit
            instance.save()
        formset.save_m2m()


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = ("quiz", "unit", "order", "topic", "prompt", "correct_option")
    list_filter = ("quiz__is_published", "unit__year", "unit__semester", "unit")
    search_fields = ("quiz__title", "unit__name", "unit__code", "prompt", "topic")
    ordering = ("unit__code", "quiz__title", "order")
    readonly_fields = ("unit",)

    def save_model(self, request, obj, form, change):
        obj.unit = obj.quiz.unit
        super().save_model(request, obj, form, change)


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "quiz",
        "attempt_number",
        "score",
        "correct_count",
        "total_questions",
        "completed_at",
    )
    list_filter = ("quiz", "completed_at")
    search_fields = ("user__username", "user__email", "quiz__title")
    readonly_fields = (
        "user",
        "quiz",
        "attempt_number",
        "correct_count",
        "total_questions",
        "score",
        "review",
        "completed_at",
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(LearningActivity)
class LearningActivityAdmin(admin.ModelAdmin):
    list_display = ("user", "activity_type", "unit", "duration_minutes", "score", "created_at")
    list_filter = ("activity_type", "created_at")
    search_fields = ("user__username", "user__first_name", "unit__name")


@admin.register(Flashcard)
class FlashcardAdmin(admin.ModelAdmin):
    list_display = ("front", "user", "unit", "is_mastered", "review_count")
    list_filter = ("is_mastered", "unit")
    search_fields = ("front", "back", "user__username")


@admin.register(PlannerTask)
class PlannerTaskAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "due_date", "completed")
    list_filter = ("completed", "due_date")
    search_fields = ("title", "user__username")


@admin.register(Bookmark)
class BookmarkAdmin(admin.ModelAdmin):
    list_display = ("user", "resource", "created_at")
    search_fields = ("user__username", "resource__title")


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "user", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("subject", "message", "user__username")


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "university", "programme", "academic_year", "updated_at")
    search_fields = ("user__username", "user__email", "university", "programme")
    list_filter = ("academic_year", "appearance", "language")


