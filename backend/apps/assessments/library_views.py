"""Student library: bookmarks and attempt history. Metadata only; content still goes through access checks."""
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.question_bank.models import Question
from apps.question_bank.serializers import QuestionListItemSerializer
from shared.responses import ok

from .models import Bookmark, ExamResult, PracticeSession


class BookmarkInput(serializers.Serializer):
    question_id = serializers.UUIDField()


class BookmarkListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = Bookmark.objects.filter(user=request.user, question__status=Question.Status.PUBLISHED).select_related(
            "question__subject", "question__topic"
        )[:200]
        return ok(QuestionListItemSerializer([b.question for b in qs], many=True).data)

    def post(self, request):
        ser = BookmarkInput(data=request.data)
        ser.is_valid(raise_exception=True)
        question = get_object_or_404(Question, pk=ser.validated_data["question_id"], status=Question.Status.PUBLISHED)
        _, created = Bookmark.objects.get_or_create(user=request.user, question=question)
        return ok({"question_id": str(question.pk)}, status=201 if created else 200)


class BookmarkDeleteView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        Bookmark.objects.filter(user=request.user, question_id=pk).delete()  # idempotent
        return ok({})


class HistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        exams = (
            ExamResult.objects.filter(session__user=request.user)
            .select_related("session__subject")
            .order_by("-session__submitted_at")[:50]
        )
        practice = (
            PracticeSession.objects.filter(user=request.user)
            .select_related("subject")
            .annotate(
                total=Count("items", distinct=True),
                answered=Count("items__answer"),
                correct=Count("items__answer", filter=Q(items__answer__is_correct=True)),
            )
            .order_by("-started_at")[:50]
        )
        return ok({
            "exams": [
                {"id": str(r.session_id), "subject": r.session.subject.code, "score": r.score, "total": r.total,
                 "percentage": str(r.percentage), "submitted_at": r.session.submitted_at}
                for r in exams
            ],
            "practice": [
                {"id": str(p.id), "subject": p.subject.code, "status": p.status, "total": p.total,
                 "answered": p.answered, "correct": p.correct, "started_at": p.started_at}
                for p in practice
            ],
        })
