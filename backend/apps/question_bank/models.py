import uuid

from django.conf import settings
from django.db import models

from shared.validators import validate_content_blocks


class Topic(models.Model):
    subject = models.ForeignKey("examinations.Subject", on_delete=models.CASCADE, related_name="topics")
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.CASCADE, related_name="children")
    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=120)
    ordering = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["ordering", "name"]
        constraints = [models.UniqueConstraint(fields=["subject", "slug"], name="uniq_topic_slug_per_subject")]

    def __str__(self):
        return self.name


class QuestionSource(models.Model):
    class Rights(models.TextChoices):
        UNKNOWN = "unknown", "Unknown"
        PENDING = "pending", "Permission requested"
        CLEARED = "cleared", "Licensed / permission documented"
        ORIGINAL = "original", "Original EXAMORA content"
        RESTRICTED = "restricted", "Not redistributable"

    PUBLISHABLE_RIGHTS = (Rights.CLEARED, Rights.ORIGINAL)

    title = models.CharField(max_length=200)
    organization = models.CharField(max_length=200, blank=True)
    url = models.URLField(blank=True)
    rights_status = models.CharField(max_length=12, choices=Rights.choices, default=Rights.UNKNOWN)
    licence_evidence = models.TextField(blank=True, help_text="Where the permission/licence is documented.")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Question(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft"
        IN_REVIEW = "in_review"
        APPROVED = "approved"
        PUBLISHED = "published"
        ARCHIVED = "archived"

    class Difficulty(models.TextChoices):
        EASY = "easy"
        MEDIUM = "medium"
        HARD = "hard"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    examination = models.ForeignKey("examinations.Examination", on_delete=models.PROTECT)
    subject = models.ForeignKey("examinations.Subject", on_delete=models.PROTECT)
    topic = models.ForeignKey(Topic, null=True, blank=True, on_delete=models.SET_NULL)
    year = models.PositiveSmallIntegerField()
    difficulty = models.CharField(max_length=10, choices=Difficulty.choices, default=Difficulty.MEDIUM)
    stem = models.JSONField(validators=[validate_content_blocks])
    explanation = models.JSONField(validators=[validate_content_blocks])
    source = models.ForeignKey(QuestionSource, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    revision = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=["subject", "year", "status"]),
            models.Index(fields=["topic", "status"]),
        ]
        permissions = [
            ("review_question", "Can record an editorial review of a question"),
            ("publish_question", "Can publish, unpublish and archive questions"),
        ]


class QuestionOption(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="options")
    key = models.CharField(max_length=1)  # "A".."E"
    content = models.JSONField(validators=[validate_content_blocks])
    # SECURITY: never serialize `is_correct` or `why_wrong` in student-facing payloads before answering.
    is_correct = models.BooleanField(default=False)
    why_wrong = models.JSONField(null=True, blank=True)
    display_order = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["display_order"]
        constraints = [
            models.UniqueConstraint(fields=["question", "key"], name="uniq_option_key"),
            models.UniqueConstraint(fields=["question", "display_order"], name="uniq_option_order"),
            models.UniqueConstraint(
                fields=["question"], condition=models.Q(is_correct=True), name="one_correct_option_per_question"
            ),
        ]


class QuestionReview(models.Model):
    class Decision(models.TextChoices):
        APPROVED = "approved"
        CHANGES_REQUESTED = "changes_requested"

    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    revision = models.PositiveIntegerField()
    decision = models.CharField(max_length=20, choices=Decision.choices)
    answer_key_verified = models.BooleanField(default=False)
    explanation_reviewed = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class EditorialAudit(models.Model):
    """Append-only history of editorial actions (including answer-key changes)."""

    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    action = models.CharField(max_length=40)
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name="audit_entries")
    revision = models.PositiveIntegerField()
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise RuntimeError("EditorialAudit is append-only.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise RuntimeError("EditorialAudit is append-only.")
