from django.urls import path

from . import views

urlpatterns = [
    path("auth/csrf/", views.CsrfView.as_view(), name="auth-csrf"),
    path("auth/register/", views.RegisterView.as_view(), name="auth-register"),
    path("auth/login/", views.LoginView.as_view(), name="auth-login"),
    path("auth/logout/", views.LogoutView.as_view(), name="auth-logout"),
    path("auth/password-reset/", views.PasswordResetRequestView.as_view(), name="auth-reset"),
    path("auth/password-reset/confirm/", views.PasswordResetConfirmView.as_view(), name="auth-reset-confirm"),
    path("auth/native/register/", views.NativeRegisterView.as_view(), name="native-register"),
    path("auth/native/verify-email/", views.NativeVerifyEmailView.as_view(), name="native-verify"),
    path("auth/native/resend-code/", views.NativeResendCodeView.as_view(), name="native-resend"),
    path("auth/native/login/", views.NativeLoginView.as_view(), name="native-login"),
    path("auth/native/password-reset/", views.NativePasswordResetRequestView.as_view(), name="native-reset"),
    path(
        "auth/native/password-reset/confirm/",
        views.NativePasswordResetConfirmView.as_view(),
        name="native-reset-confirm",
    ),
    path("auth/me/", views.MeView.as_view(), name="auth-me"),
    path("me/subjects/", views.MySubjectsView.as_view(), name="me-subjects"),
]
