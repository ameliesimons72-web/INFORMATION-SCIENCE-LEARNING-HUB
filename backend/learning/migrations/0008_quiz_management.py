import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def create_quizzes_for_existing_questions(apps, schema_editor):
    Unit = apps.get_model("learning", "Unit")
    Quiz = apps.get_model("learning", "Quiz")
    QuizQuestion = apps.get_model("learning", "QuizQuestion")
    database = schema_editor.connection.alias

    units = Unit.objects.using(database).filter(
        quiz_questions__isnull=False
    ).distinct()
    for unit in units.iterator():
        quiz = Quiz.objects.using(database).create(
            unit=unit,
            title=f"{unit.code} Quiz",
            is_published=True,
            allow_retakes=True,
        )
        QuizQuestion.objects.using(database).filter(unit=unit).update(quiz=quiz)


class Migration(migrations.Migration):

    dependencies = [
        ("learning", "0007_quizquestion"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="Quiz",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=200)),
                ("is_published", models.BooleanField(default=False)),
                ("allow_retakes", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "unit",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="quizzes",
                        to="learning.unit",
                    ),
                ),
            ],
            options={"ordering": ["unit__code", "title"]},
        ),
        migrations.AddField(
            model_name="quizquestion",
            name="quiz",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name="questions",
                to="learning.quiz",
            ),
        ),
        migrations.RunPython(
            create_quizzes_for_existing_questions,
            migrations.RunPython.noop,
        ),
        migrations.RemoveConstraint(
            model_name="quizquestion",
            name="unique_quiz_question_order_per_unit",
        ),
        migrations.AlterField(
            model_name="quizquestion",
            name="quiz",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="questions",
                to="learning.quiz",
            ),
        ),
        migrations.AddConstraint(
            model_name="quizquestion",
            constraint=models.UniqueConstraint(
                fields=("quiz", "order"),
                name="unique_quiz_question_order_per_quiz",
            ),
        ),
        migrations.CreateModel(
            name="QuizAttempt",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("attempt_number", models.PositiveIntegerField()),
                ("correct_count", models.PositiveSmallIntegerField()),
                ("total_questions", models.PositiveSmallIntegerField()),
                ("score", models.PositiveSmallIntegerField()),
                ("review", models.JSONField(default=list)),
                ("completed_at", models.DateTimeField(auto_now_add=True)),
                (
                    "quiz",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="attempts",
                        to="learning.quiz",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="quiz_attempts",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["-completed_at"]},
        ),
        migrations.AddConstraint(
            model_name="quizattempt",
            constraint=models.UniqueConstraint(
                fields=("user", "quiz", "attempt_number"),
                name="unique_student_quiz_attempt_number",
            ),
        ),
    ]
