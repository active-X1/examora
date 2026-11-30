from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.middleware.csrf import get_token
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.examinations.models import Subject
from shared.exceptions import ApiError
from shared.responses import ok

from .models import UserSubject
from .serializers import PasswordResetConfirmSerializer, PasswordResetRequestSerializer
from .serializers import LoginSerializer, MeSerializer, MySubjectsSerializer, RegisterSerializer


class _PublicAuthView(APIView):
    """Unauthenticated endpoints still get CSRF protection (blocks login CSRF)."""

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    @method_decorator(csrf_protect)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)


class CsrfView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return ok({"csrf_token": get_token(request)})


class RegisterView(_PublicAuthView):
    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = ser.save()
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        return ok(MeSerializer(user).data, status=201)


class LoginView(_PublicAuthView):
    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = authenticate(request, username=ser.validated_data["email"].lower(), password=ser.validated_data["password"])
        if user is None:  # same message for unknown email and wrong password
            raise ApiError("INVALID_CREDENTIALS", "Email or password is incorrect.", 401)
        login(request, user)
        return ok(MeSerializer(user).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return ok({})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return ok(MeSerializer(request.user).data)


class MySubjectsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = UserSubject.objects.filter(user=request.user).select_related("examination", "subject")
        return ok([{"examination": r.examination.code, "subject": r.subject.code} for r in rows])

    @transaction.atomic
    def put(self, request):
        ser = MySubjectsSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        exam, codes = ser.validated_data["examination"], ser.validated_data["subjects"]
        UserSubject.objects.filter(user=request.user, examination=exam).exclude(subject__code__in=codes).delete()
        for subject in Subject.objects.filter(code__in=codes):
            UserSubject.objects.get_or_create(user=request.user, examination=exam, subject=subject)
        return ok({"examination": exam.code, "subjects": codes})


class PasswordResetRequestView(_PublicAuthView):
    """Always answers the same way, so the endpoint cannot be used to discover registered emails."""

    def post(self, request):
        ser = PasswordResetRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        user = get_user_model().objects.filter(email__iexact=ser.validated_data["email"], is_active=True).first()
        if user is not None:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            link = f"{settings.EXAMORA_FRONTEND_URL}/reset-password?uid={uid}&token={token}"
            send_mail(
                "Reset your EXAMORA password",
                f"Use this link to choose a new password (it expires soon and works once):\n\n{link}\n\n"
                "If you did not ask for this, you can ignore this email.",
                None,
                [user.email],
            )
        return ok({"sent": True})


class PasswordResetConfirmView(_PublicAuthView):
    def post(self, request):
        ser = PasswordResetConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        User = get_user_model()
        try:
            user = User.objects.get(pk=force_str(urlsafe_base64_decode(d["uid"])), is_active=True)
        except (User.DoesNotExist, ValueError, TypeError, OverflowError, DjangoValidationError):
            user = None
        if user is None or not default_token_generator.check_token(user, d["token"]):
            raise ApiError("INVALID_RESET_LINK", "This reset link is invalid or has expired.", 400)
        try:
            validate_password(d["password"], user=user)
        except DjangoValidationError as exc:
            raise ApiError("WEAK_PASSWORD", " ".join(exc.messages), 400) from None
        user.set_password(d["password"])  # also invalidates the token and other sessions
        user.save(update_fields=["password"])
        return ok({"reset": True})
