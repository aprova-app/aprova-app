from django.conf import settings
from rest_framework import exceptions
from rest_framework.authentication import CSRFCheck
from rest_framework_simplejwt.authentication import JWTAuthentication


def enforce_csrf(request):
    """Aplica a proteção CSRF do Django a autenticação baseada em cookies."""
    check = CSRFCheck(lambda request: None)
    check.process_request(request)
    reason = check.process_view(request, None, (), {})
    if reason:
        raise exceptions.PermissionDenied(f"Falha na validação CSRF: {reason}")


class CookieJWTAuthentication(JWTAuthentication):
    """Autentica pelo access token HttpOnly, sem expô-lo ao JavaScript."""

    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.AUTH_COOKIE_ACCESS)
        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            enforce_csrf(request)
        return self.get_user(validated_token), validated_token
