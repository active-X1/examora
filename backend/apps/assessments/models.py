import uuid

from django.conf import settings
from django.db import models


class PracticeSession(models.Model):
    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress"
        COMPLETED = "completed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="practice_sessions")
    examination = models.ForeignKey("examinations.Examination", on_delete=models.PROTECT)
    subject = models.ForeignKey("examinations.Subject", on_delete=models.PROTECT)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.IN_PROGRESS)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["user", "status", "started_at"])]


class PracticeSessionQuestion(models.Model):
    session = models.ForeignKey(PracticeSession, on_delete=models.CASCADE, related_name="items")
    question = models.ForeignKey("question_bank.Question", on_delete=models.PROTECT, related_name="+")
    position = models.PositiveSmallIntegerField()
    # Snapshot: if the question is corrected (revision bump) mid-session, answers are refused, not mis-scored.
    question_revision = models.PositiveIntegerField()

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["session", "position"], name="uniq_practice_position"),
            models.UniqueConstraint(fields=["session", "question"], name="uniq_practice_question"),
        ]


class PracticeAnswer(models.Model):
    """One final answer per session question (practice gives immediate feedback, so the first answer stands)."""

    item = models.OneToOneField(PracticeSessionQuestion, on_delete=models.CASCADE, related_name="answer")
    selected_option = models.ForeignKey("question_bank.QuestionOption", on_delete=models.PROTECT, related_name="+")
    is_correct = models.BooleanField()  # computed server-side from the verified key
    answered_at = models.DateTimeField(auto_now_add=True)


class ExamSession(models.Model):
    """Timed attempt. States: in_progress -> submitted (terminal). Created/abandoned/reviewed are deferred."""

    class Status(models.TextChoices):
        IN_PROGRESS = "in_progress"
        SUBMITTED = "submitted"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="exam_sessions")
    examination = models.ForeignKey("examinations.Examination", on_delete=models.PROTECT)
    subject = models.ForeignKey("examinations.Subject", on_delete=models.PROTECT)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.IN_PROGRESS)
    duration_seconds = models.PositiveIntegerField()
    started_at = models.DateTimeField()  # server time only
    expires_at = models.DateTimeField()  # server time only
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(fields=["user", "status", "started_at"]),
            models.Index(fields=["status", "expires_at"]),
        ]


class ExamSessionQuestion(models.Model):
    session = models.ForeignKey(ExamSession, on_delete=models.CASCADE, related_name="items")
    question = models.ForeignKey("question_bank.Question", on_delete=models.PROTECT, related_name="+")
    position = models.PositiveSmallIntegerField()
    question_revision = models.PositiveIntegerField()
    flagged = models.BooleanField(default=False)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["session", "position"], name="uniq_exam_position"),
            models.UniqueConstraint(fields=["session", "question"], name="uniq_exam_question"),
        ]


class ExamAnswer(models.Model):
    """Current answer (changeable until submission). `seq` is a client counter that orders retried writes."""

    item = models.OneToOneField(ExamSessionQuestion, on_delete=models.CASCADE, related_name="answer")
    selected_option = models.ForeignKey("question_bank.QuestionOption", on_delete=models.PROTECT, related_name="+")
    seq = models.PositiveIntegerField()
    updated_at = models.DateTimeField(auto_now=True)


class ExamResult(models.Model):
    session = models.OneToOneField(ExamSession, on_delete=models.CASCADE, related_name="result")
    score = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    percentage = models.DecimalField(max_digits=5, decimal_places=2)
    scoring_version = models.CharField(max_length=10, default="v1")
    auto_submitted = models.BooleanField(default=False)
    calculated_at = models.DateTimeField(auto_now_add=True)


class Bookmark(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="bookmarks")
    question = models.ForeignKey("question_bank.Question", on_delete=models.CASCADE, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "question"], name="uniq_bookmark")]
        ordering = ["-created_at"]
