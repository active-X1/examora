"""Editorial workflow: Draft -> In Review -> Approved -> Published -> Archived.

All transitions live here (not in views) so every entry point enforces the same invariants
and writes the same audit trail.
"""
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from shared.exceptions import ApiError

from .models import EditorialAudit, Question, QuestionReview, QuestionSource

S = Question.Status


def _audit(question, actor, action, **detail):
    EditorialAudit.objects.create(
        actor=actor, action=action, question=question, revision=question.revision, detail=detail
    )


def _conflict(code, message):
    return ApiError(code, message, 409)


def validate_structure(question: Question) -> list[str]:
    """Return a list of problems that block review/publication."""
    problems = []
    options = list(question.options.all())
    if len(options) < 2:
        problems.append("At least two options are required.")
    if sum(1 for o in options if o.is_correct) != 1:
        problems.append("Exactly one option must be marked correct.")
    if question.topic_id and question.topic.subject_id != question.subject_id:
        problems.append("Topic does not belong to the question's subject.")
    return problems


@transaction.atomic
def submit_for_review(question: Question, actor):
    question = Question.objects.select_for_update().get(pk=question.pk)
    if question.status != S.DRAFT:
        raise _conflict("INVALID_TRANSITION", "Only draft questions can be submitted for review.")
    if problems := validate_structure(question):
        raise ApiError("QUESTION_INCOMPLETE", " ".join(problems), 422)
    question.status = S.IN_REVIEW
    question.save(update_fields=["status", "updated_at"])
    _audit(question, actor, "submitted_for_review")
    return question


@transaction.atomic
def record_review(question, reviewer, *, decision, answer_key_verified, explanation_reviewed, notes=""):
    question = Question.objects.select_for_update().get(pk=question.pk)
    if question.status != S.IN_REVIEW:
        raise _conflict("INVALID_TRANSITION", "Only questions in review can be reviewed.")
    if getattr(settings, "EXAMORA_REQUIRE_SEPARATE_REVIEWER", True) and reviewer.pk == question.created_by_id:
        raise ApiError("SEPARATE_REVIEWER_REQUIRED", "A question must be reviewed by someone other than its author.", 403)
    approving = decision == QuestionReview.Decision.APPROVED
    if approving and not (answer_key_verified and explanation_reviewed):
        raise ApiError(
            "REVIEW_INCOMPLETE", "Approval requires the answer key and explanation to be verified.", 422
        )
    QuestionReview.objects.create(
        question=question,
        reviewer=reviewer,
        revision=question.revision,
        decision=decision,
        answer_key_verified=answer_key_verified,
        explanation_reviewed=explanation_reviewed,
        notes=notes,
    )
    question.status = S.APPROVED if approving else S.DRAFT
    question.save(update_fields=["status", "updated_at"])
    _audit(question, reviewer, f"review_{decision}", notes=notes)
    return question


@transaction.atomic
def publish(question: Question, actor):
    question = Question.objects.select_for_update().select_related("source").get(pk=question.pk)
    if question.status != S.APPROVED:
        raise _conflict("INVALID_TRANSITION", "Only approved questions can be published.")
    if question.source.rights_status not in QuestionSource.PUBLISHABLE_RIGHTS:
        raise ApiError("RIGHTS_NOT_CLEARED", "The question's source has no documented redistribution rights.", 422)
    approved = question.reviews.filter(
        revision=question.revision,
        decision=QuestionReview.Decision.APPROVED,
        answer_key_verified=True,
        explanation_reviewed=True,
    ).exists()
    if not approved:
        raise ApiError("REVIEW_REQUIRED", "No approved review exists for the current revision.", 422)
    if problems := validate_structure(question):
        raise ApiError("QUESTION_INCOMPLETE", " ".join(problems), 422)
    question.status = S.PUBLISHED
    question.published_at = timezone.now()
    question.save(update_fields=["status", "published_at", "updated_at"])
    _audit(question, actor, "published")
    return question


@transaction.atomic
def unpublish_for_correction(question: Question, actor, reason=""):
    """Safely pull a flawed question: back to draft with a new revision. History is kept."""
    question = Question.objects.select_for_update().get(pk=question.pk)
    if question.status not in (S.PUBLISHED, S.APPROVED):
        raise _conflict("INVALID_TRANSITION", "Only published or approved questions can be sent back for correction.")
    question.status = S.DRAFT
    question.revision += 1
    question.published_at = None
    question.save(update_fields=["status", "revision", "published_at", "updated_at"])
    _audit(question, actor, "unpublished_for_correction", reason=reason)
    return question


@transaction.atomic
def archive(question: Question, actor):
    question = Question.objects.select_for_update().get(pk=question.pk)
    if question.status == S.ARCHIVED:
        return question
    question.status = S.ARCHIVED
    question.save(update_fields=["status", "updated_at"])
    _audit(question, actor, "archived")
    return question
