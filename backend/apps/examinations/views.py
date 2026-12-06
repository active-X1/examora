from django.db.models import Count
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.question_bank.models import Question, QuestionSource
from shared.exceptions import ApiError
from shared.responses import ok

from .models import Examination, ExaminationSubject


class ExaminationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = Examination.objects.filter(is_active=True).order_by("code")
        return ok([{"code": e.code, "name": e.name} for e in rows])


class SubjectListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        qs = ExaminationSubject.objects.filter(is_active=True, subject__is_active=True, examination__is_active=True)
        if code := request.query_params.get("examination"):
            qs = qs.filter(examination__code=code.upper())
        qs = qs.select_related("subject", "examination").order_by("subject__name")
        return ok([{"code": r.subject.code, "name": r.subject.name, "examination": r.examination.code} for r in qs])


class TopicListView(APIView):
    """Topics of one subject with how many published, usable questions each has (for the setup screen)."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        code = request.query_params.get("subject")
        if not code:
            raise ApiError("MISSING_SUBJECT", "Say which subject you want topics for.", 400)
        rows = (
            Question.objects.filter(
                subject__code=code.upper(), status=Question.Status.PUBLISHED, topic__isnull=False,
                source__rights_status__in=[r.value for r in QuestionSource.PUBLISHABLE_RIGHTS],
            )
            .values("topic__slug", "topic__name")
            .annotate(count=Count("id"))
            .order_by("topic__name")
        )
        return ok([{"slug": r["topic__slug"], "name": r["topic__name"], "count": r["count"]} for r in rows])
