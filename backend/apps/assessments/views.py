from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.examinations.models import Examination, ExaminationSubject, Subject
from apps.question_bank.models import Topic
from shared.exceptions import ApiError
from shared.responses import ok

from . import services
from .models import PracticeSession
from .serializers import AnswerSerializer, StartPracticeSerializer, session_payload


def _own_session(user, pk):
    # Object-level authorization: other users' sessions are indistinguishable from missing ones.
    return get_object_or_404(PracticeSession, pk=pk, user=user)


class PracticeSessionCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = StartPracticeSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        exam = Examination.objects.filter(code=d["examination"].upper(), is_active=True).first()
        subject = Subject.objects.filter(code=d["subject"].upper(), is_active=True).first()
        if not exam or not subject or not ExaminationSubject.objects.filter(
            examination=exam, subject=subject, is_active=True
        ).exists():
            raise ApiError("UNKNOWN_SELECTION", "Unknown examination or subject.", 422)
        topic = None
        if d.get("topic"):
            topic = Topic.objects.filter(subject=subject, slug=d["topic"]).first()
            if topic is None:
                raise ApiError("UNKNOWN_SELECTION", "Unknown topic for this subject.", 422)
        session = services.start_practice(
            request.user, examination=exam, subject=subject, topic=topic, year=d.get("year"), count=d["count"]
        )
        return ok(session_payload(session), status=201)


class PracticeSessionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        return ok(session_payload(_own_session(request.user, pk)))


class PracticeAnswerView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        session = _own_session(request.user, pk)
        ser = AnswerSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        answer, created = services.submit_answer(
            session, question_id=ser.validated_data["question_id"], option_id=ser.validated_data["option_id"]
        )
        return ok(services.feedback_for(answer), status=201 if created else 200)
