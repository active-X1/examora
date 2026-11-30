from rest_framework import serializers

from apps.question_bank.serializers import PublicQuestionSerializer

from . import services
from .models import PracticeSession


class StartPracticeSerializer(serializers.Serializer):
    examination = serializers.CharField()
    subject = serializers.CharField()
    topic = serializers.CharField(required=False, allow_null=True)
    year = serializers.IntegerField(required=False, allow_null=True, min_value=1900, max_value=2200)
    count = serializers.IntegerField(required=False, min_value=1, max_value=20, default=10)


class AnswerSerializer(serializers.Serializer):
    question_id = serializers.UUIDField()
    option_id = serializers.UUIDField()


def session_payload(session: PracticeSession) -> dict:
    items = session.items.select_related("question__subject", "question__topic").prefetch_related(
        "question__options", "answer"
    )
    out = []
    for item in items:
        entry = {"position": item.position, "question": PublicQuestionSerializer(item.question).data, "feedback": None}
        answer = getattr(item, "answer", None)
        if answer is not None:
            entry["feedback"] = services.feedback_for(answer)
        out.append(entry)
    return {
        "id": str(session.id),
        "status": session.status,
        "subject": session.subject.code,
        "started_at": session.started_at,
        "items": out,
    }


class StartExamSerializer(serializers.Serializer):
    # Deliberately no duration field: the server decides how long an exam lasts.
    examination = serializers.CharField()
    subject = serializers.CharField()
    topic = serializers.CharField(required=False, allow_null=True)
    year = serializers.IntegerField(required=False, allow_null=True, min_value=1900, max_value=2200)
    count = serializers.IntegerField(required=False, min_value=1, max_value=60, default=20)


class ExamAnswerSerializer(serializers.Serializer):
    question_id = serializers.UUIDField()
    option_id = serializers.UUIDField()
    seq = serializers.IntegerField(min_value=1)  # client write counter; used only to order retries


class FlagSerializer(serializers.Serializer):
    question_id = serializers.UUIDField()
    flagged = serializers.BooleanField()


def exam_payload(session) -> dict:
    """In-progress/submitted state without keys or explanations (those live in the review endpoint)."""
    from django.utils import timezone

    now = timezone.now()
    in_progress = session.status == "in_progress"
    items = session.items.select_related("question__subject", "question__topic").prefetch_related(
        "question__options", "answer"
    )
    out = []
    for it in items:
        ans = getattr(it, "answer", None)
        out.append({
            "position": it.position,
            "question": PublicQuestionSerializer(it.question).data,
            "selected_option_id": str(ans.selected_option_id) if ans else None,
            "seq": ans.seq if ans else 0,
            "flagged": it.flagged,
        })
    return {
        "id": str(session.id),
        "status": session.status,
        "subject": session.subject.code,
        "duration_seconds": session.duration_seconds,
        "started_at": session.started_at,
        "expires_at": session.expires_at,
        "server_now": now,
        "seconds_remaining": max(0, int((session.expires_at - now).total_seconds())) if in_progress else 0,
        "items": out,
    }


def result_payload(result) -> dict:
    return {
        "id": str(result.session_id),
        "score": result.score,
        "total": result.total,
        "percentage": str(result.percentage),
        "auto_submitted": result.auto_submitted,
        "scoring_version": result.scoring_version,
        "calculated_at": result.calculated_at,
    }
