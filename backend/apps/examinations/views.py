from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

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
