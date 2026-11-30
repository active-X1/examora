from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.subscriptions import access
from shared.exceptions import ApiError
from shared.permissions import staff_perm
from shared.responses import ok

from . import importer, services
from .models import Question, QuestionOption
from .serializers import (
    AdminQuestionSerializer,
    PublicQuestionSerializer,
    QuestionListItemSerializer,
    ReviewInputSerializer,
)


def _published():
    return Question.objects.filter(
        status=Question.Status.PUBLISHED, source__rights_status__in=[r.value for r in access.PUBLISHABLE]
    )


class QuestionListView(APIView):
    """Eligible question *metadata* only. Content is served by the detail endpoint after an access check."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = _published().select_related("subject", "topic").order_by("-year", "id")
        if v := request.query_params.get("subject"):
            qs = qs.filter(subject__code=v.upper())
        if v := request.query_params.get("topic"):
            qs = qs.filter(topic__slug=v)
        if v := request.query_params.get("year"):
            if v.isdigit():
                qs = qs.filter(year=int(v))
        page = int(request.query_params.get("page", 1)) if request.query_params.get("page", "1").isdigit() else 1
        size = 50
        total = qs.count()
        items = qs[(page - 1) * size : page * size]
        return ok(QuestionListItemSerializer(items, many=True).data, meta={"page": page, "page_size": size, "total": total})


class QuestionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        question = get_object_or_404(
            _published().select_related("subject", "topic", "examination").prefetch_related(
                Prefetch("options", queryset=QuestionOption.objects.order_by("display_order"))
            ),
            pk=pk,
        )
        access.authorize_question(request.user, question)  # raises 403 PRO_REQUIRED / ALLOWANCE_EXHAUSTED
        return ok(PublicQuestionSerializer(question).data)


# ---------------- staff ----------------
class AdminQuestionListCreateView(APIView):
    def get_permissions(self):
        code = "question_bank.add_question" if self.request.method == "POST" else "question_bank.view_question"
        return [staff_perm(code)()]

    def get(self, request):
        qs = Question.objects.select_related("subject", "examination", "topic").prefetch_related("options")
        if v := request.query_params.get("status"):
            qs = qs.filter(status=v)
        qs = qs.order_by("-updated_at")[:100]
        return ok(AdminQuestionSerializer(qs, many=True).data)

    def post(self, request):
        ser = AdminQuestionSerializer(data=request.data, context={"request": request})
        ser.is_valid(raise_exception=True)
        question = ser.save()
        return ok(AdminQuestionSerializer(question).data, status=201)


class AdminQuestionDetailView(APIView):
    def get_permissions(self):
        code = "question_bank.change_question" if self.request.method == "PATCH" else "question_bank.view_question"
        return [staff_perm(code)()]

    def _get(self, pk):
        return get_object_or_404(Question.objects.prefetch_related("options"), pk=pk)

    def get(self, request, pk):
        return ok(AdminQuestionSerializer(self._get(pk)).data)

    def patch(self, request, pk):
        ser = AdminQuestionSerializer(self._get(pk), data=request.data, partial=True, context={"request": request})
        ser.is_valid(raise_exception=True)
        question = ser.save()
        return ok(AdminQuestionSerializer(self._get(question.pk)).data)


class _TransitionView(APIView):
    perm = "question_bank.change_question"

    def get_permissions(self):
        return [staff_perm(self.perm)()]

    def _question(self, pk):
        return get_object_or_404(Question, pk=pk)


class SubmitForReviewView(_TransitionView):
    def post(self, request, pk):
        q = services.submit_for_review(self._question(pk), request.user)
        return ok({"id": str(q.pk), "status": q.status})


class ReviewView(_TransitionView):
    perm = "question_bank.review_question"

    def post(self, request, pk):
        ser = ReviewInputSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        q = services.record_review(self._question(pk), request.user, **ser.validated_data)
        return ok({"id": str(q.pk), "status": q.status})


class PublishView(_TransitionView):
    perm = "question_bank.publish_question"

    def post(self, request, pk):
        q = services.publish(self._question(pk), request.user)
        return ok({"id": str(q.pk), "status": q.status})


class UnpublishView(_TransitionView):
    perm = "question_bank.publish_question"

    def post(self, request, pk):
        q = services.unpublish_for_correction(self._question(pk), request.user, reason=str(request.data.get("reason", ""))[:500])
        return ok({"id": str(q.pk), "status": q.status, "revision": q.revision})


class ImportView(APIView):
    """Preview (default) or perform a bulk import of DRAFT questions."""

    def get_permissions(self):
        return [staff_perm("question_bank.add_question")()]

    def post(self, request):
        rows = request.data.get("rows")
        if not isinstance(rows, list) or not rows or len(rows) > importer.MAX_ROWS:
            raise ApiError("INVALID_IMPORT", f"Provide 1 to {importer.MAX_ROWS} rows.", 422)
        dry_run = request.data.get("dry_run", True) is not False  # anything but an explicit false is a preview
        return ok(importer.run_import(rows, request.user, dry_run=dry_run))
