from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.assessments.models import ExamSession, ExamSessionQuestion, PracticeAnswer
from apps.question_bank.models import Question
from shared.exceptions import ApiError
from shared.responses import ok

from .client import AiUnavailable, chat
from .serializers import AskSerializer

SYSTEM_PROMPT = """You are EXAMORA's study tutor for Nigerian secondary-school students preparing for exams such as JAMB UTME.
Teach, do not just give answers. Be warm, brief and clear. Explain the idea, then solve step by step with short numbered steps,
keep units, and finish with a line starting "Answer:" when a question has one answer. If a student's choice was wrong, say
kindly why it is tempting and why it is wrong. Write maths in plain text and Unicode (x², √, ×, ÷, →), never LaTeX or dollar signs.
Only help with school subjects and exam preparation; politely steer other topics back to studying."""


def blocks_to_text(blocks) -> str:
    parts = []
    for block in blocks or []:
        if isinstance(block, dict):
            if isinstance(block.get("text"), str):
                parts.append(block["text"])
            elif isinstance(block.get("items"), list):
                parts.extend(str(i) for i in block["items"])
    return " ".join(parts)


def _chosen_option(user, question_id):
    """Return (allowed, chosen_option). A question may be explained only after the student has answered it
    (practice) or submitted the exam it was in. Otherwise the AI would be a back door to the answer key."""
    practice = (
        PracticeAnswer.objects.filter(item__session__user=user, item__question_id=question_id)
        .select_related("selected_option").first()
    )
    if practice:
        return True, practice.selected_option
    item = (
        ExamSessionQuestion.objects.filter(
            session__user=user, session__status=ExamSession.Status.SUBMITTED, question_id=question_id)
        .select_related("answer__selected_option").first()
    )
    if item:
        answer = getattr(item, "answer", None)
        return True, (answer.selected_option if answer else None)
    return False, None


def question_context(question, chosen) -> str:
    options = list(question.options.order_by("display_order"))
    lines = [f"Exam question: {blocks_to_text(question.stem)}"]
    lines += [f"{o.key}. {blocks_to_text(o.content)}" for o in options]
    correct = next((o for o in options if o.is_correct), None)
    if correct:
        lines.append(f"Correct answer: {correct.key}")
    if question.explanation:
        lines.append(f"Reference explanation: {blocks_to_text(question.explanation)}")
    lines.append(f"The student chose: {chosen.key}" if chosen else "The student did not answer this question.")
    return "\n".join(lines)


class AskView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "ai"

    def post(self, request):
        ser = AskSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        data = ser.validated_data

        # No AI help while a timed exam is running, otherwise it would defeat the exam.
        if ExamSession.objects.filter(
            user=request.user, status=ExamSession.Status.IN_PROGRESS, expires_at__gt=timezone.now()
        ).exists():
            raise ApiError("AI_PAUSED_DURING_EXAM", "AI help is switched off while a timed exam is running.", 403)

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        question_id = data.get("question_id")
        if question_id:
            allowed, chosen = _chosen_option(request.user, question_id)
            question = Question.objects.filter(pk=question_id, status="published").first() if allowed else None
            if question is None:
                raise ApiError("QUESTION_NOT_ANSWERED", "Answer this question first, then I can explain it.", 403)
            messages.append({"role": "system", "content": question_context(question, chosen)})
        messages += [{"role": h["role"], "content": h["content"]} for h in data.get("history", [])]
        messages.append({"role": "user", "content": data["message"]})

        try:
            reply = chat(messages)
        except AiUnavailable:
            raise ApiError("AI_UNAVAILABLE", "The AI tutor is unavailable right now. Please try again shortly.", 503) from None
        return ok({"reply": reply})
