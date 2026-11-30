from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from apps.examinations.models import Examination, ExaminationSubject, Subject
from apps.question_bank.models import Topic
from shared.exceptions import ApiError
from shared.responses import ok

from . import exam_services as svc
from .models import ExamSession
from .serializers import (
    ExamAnswerSerializer,
    FlagSerializer,
    StartExamSerializer,
    exam_payload,
    result_payload,
)


class ExamCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        ser = StartExamSerializer(data=request.data)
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
        session, created = svc.start_exam(
            request.user, examination=exam, subject=subject, topic=topic, year=d.get("year"), count=d["count"]
        )
        return ok(exam_payload(session), status=201 if created else 200)


class ExamDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        session = svc.load(pk, request.user)  # auto-submits if the deadline has passed
        return ok(exam_payload(session))


class ExamAnswerView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        ser = ExamAnswerSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        answer, outcome = svc.save_answer(pk, request.user, question_id=d["question_id"], option_id=d["option_id"], seq=d["seq"])
        return ok({
            "question_id": str(d["question_id"]),
            "selected_option_id": str(answer.selected_option_id),
            "seq": answer.seq,
            "outcome": outcome,  # "stale" means the server kept a newer answer
        })


class ExamFlagView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        ser = FlagSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        svc.set_flag(pk, request.user, question_id=ser.validated_data["question_id"], flagged=ser.validated_data["flagged"])
        return ok(ser.validated_data | {"question_id": str(ser.validated_data["question_id"])})


class ExamSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        return ok(result_payload(svc.submit(pk, request.user)))


def _submitted_owned(user, pk):
    session = svc.load(pk, user)
    if session.status != ExamSession.Status.SUBMITTED:
        raise ApiError("EXAM_NOT_SUBMITTED", "Results are available after the exam is submitted.", 409)
    return session


class ResultView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        return ok(result_payload(_submitted_owned(request.user, pk).result))


class ResultReviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        session = _submitted_owned(request.user, pk)
        return ok(svc.review_payload(session), meta={"result": result_payload(session.result)})


