from django.urls import path
from apps.usuarios.views import (
    CookieTokenRefreshView,
    CsrfCookieView,
    LoginView,
    LogoutView,
    MeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RegistroView,
)

urlpatterns = [
    path("csrf/", CsrfCookieView.as_view(), name="usuarios-csrf"),
    path("registro/", RegistroView.as_view(), name="usuarios-registro"),
    path("login/", LoginView.as_view(), name="usuarios-login"),
    path("logout/", LogoutView.as_view(), name="usuarios-logout"),
    path("token/refresh/", CookieTokenRefreshView.as_view(), name="usuarios-token-refresh"),
    path("me/", MeView.as_view(), name="usuarios-me"),
    path("password-reset/request/", PasswordResetRequestView.as_view(), name="usuarios-password-reset-request"),
    path("password-reset/confirm/", PasswordResetConfirmView.as_view(), name="usuarios-password-reset-confirm"),
]
