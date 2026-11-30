from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework.authtoken.models import Token
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.examinations.models import Subject
from shared.exceptions import ApiError
from shared.responses import ok

from .models import UserSubject
from .serializers import (
    LoginSerializer,
    MeSerializer,
    MySubjectsSerializer,
    NativePasswordResetConfirmSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
)


class _AuthBase(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"


class _PublicAuthView(_AuthBase):
    """Browser endpoints: unauthenticated posts still get CSRF protection (blocks login CSRF)."""

    @method_decorator(csrf_protect)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)


class _NativeAuthView(_AuthBase):
    """Mobile-app endpoints (ADR 0004). They set no cookies and create no session, so there is nothing
    for a cross-site request to ride on; the app proves itself with an Authorization header instead."""


def _token_payload(user):
    token, _ = Token.objects.get_or_create(user=user)
    return {"token": token.key, "user": MeSerializer(user).data}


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
        email, password = ser.validated_data["email"].lower(), ser.validated_data["password"]
        user = authenticate(request, username=email, password=password)
        if user is None:  # same message for unknown email and wrong password
            raise ApiError("INVALID_CREDENTIALS", "Email or password is incorrect.", 401)
        login(request, user)
        return ok(MeSerializer(user).data)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if isinstance(request.auth, Token):
            request.auth.delete()  # native app: revoke the token used for this request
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


def _send_reset_email(email, native=False):
    """Always silent about whether the email exists, so the endpoint cannot be used to discover accounts."""
    user = get_user_model().objects.filter(email__iexact=email, is_active=True).first()
    if user is None:
        return
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    if native:
        # The app has no web address to open, so the email carries a code to paste into the app.
        body = (
            'Open EXAMORA, choose "Enter reset code" and paste this code with your new password '
            f"(it expires soon and works once):\n\ncode: {uid}.{token}\n\n"
        )
    else:
        link = f"{settings.EXAMORA_FRONTEND_URL}/reset-password?uid={uid}&token={token}"
        body = f"Use this link to choose a new password (it expires soon and works once):\n\n{link}\n\n"
    footer = "If you did not ask for this, you can ignore this email."
    send_mail("Reset your EXAMORA password", body + footer, None, [user.email])


def _confirm_reset(uid, token, password):
    User = get_user_model()
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)), is_active=True)
    except (User.DoesNotExist, ValueError, TypeError, OverflowError, DjangoValidationError):
        user = None
    if user is None or not default_token_generator.check_token(user, token):
        raise ApiError("INVALID_RESET_LINK", "This reset link is invalid or has expired.", 400)
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise ApiError("WEAK_PASSWORD", " ".join(exc.messages), 400) from None
    user.set_password(password)  # also invalidates the reset token and other sessions
    user.save(update_fields=["password"])
    Token.objects.filter(user=user).delete()  # and signs out every mobile app


class PasswordResetRequestView(_PublicAuthView):
    def post(self, request):
        ser = PasswordResetRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        _send_reset_email(ser.validated_data["email"])
        return ok({"sent": True})


class PasswordResetConfirmView(_PublicAuthView):
    def post(self, request):
        ser = PasswordResetConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        _confirm_reset(d["uid"], d["token"], d["password"])
        return ok({"reset": True})


# ---- Mobile app (token) endpoints -------------------------------------------------------------

class NativeRegisterView(_NativeAuthView):
    def post(self, request):
        ser = RegisterSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        return ok(_token_payload(ser.save()), status=201)


class NativeLoginView(_NativeAuthView):
    def post(self, request):
        ser = LoginSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        email, password = ser.validated_data["email"].lower(), ser.validated_data["password"]
        user = authenticate(request, username=email, password=password)
        if user is None:  # same message for unknown email and wrong password
            raise ApiError("INVALID_CREDENTIALS", "Email or password is incorrect.", 401)
        return ok(_token_payload(user))


class NativePasswordResetRequestView(_NativeAuthView):
    def post(self, request):
        ser = PasswordResetRequestSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        _send_reset_email(ser.validated_data["email"], native=True)
        return ok({"sent": True})


class NativePasswordResetConfirmView(_NativeAuthView):
    def post(self, request):
        ser = NativePasswordResetConfirmSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        d = ser.validated_data
        uid, _, token = d["code"].strip().partition(".")
        _confirm_reset(uid, token, d["password"])
        return ok({"reset": True})
