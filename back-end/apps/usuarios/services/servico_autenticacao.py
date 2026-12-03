from __future__ import annotations

from django.conf import settings
from django.contrib.auth import authenticate
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import RefreshToken


def autenticar_usuario(email: str, password: str):
    usuario = authenticate(username=email, password=password)
    if usuario is None:
        raise AuthenticationFailed("Credenciais inválidas.")
    if not usuario.is_active:
        raise AuthenticationFailed("Usuário inativo.")
    return usuario


def gerar_tokens(usuario) -> RefreshToken:
    return RefreshToken.for_user(usuario)


def definir_cookie_access(response, access_token: str):
    response.set_cookie(
        key=settings.AUTH_COOKIE_ACCESS,
        value=access_token,
        max_age=settings.AUTH_COOKIE_ACCESS_MAX_AGE,
        path=settings.AUTH_COOKIE_ACCESS_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


def definir_cookie_refresh(response, refresh_token: str):
    response.set_cookie(
        key=settings.AUTH_COOKIE_REFRESH,
        value=refresh_token,
        max_age=settings.AUTH_COOKIE_REFRESH_MAX_AGE,
        path=settings.AUTH_COOKIE_REFRESH_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN,
        secure=settings.AUTH_COOKIE_SECURE,
        httponly=True,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )


def definir_cookies_autenticacao(response, refresh: RefreshToken):
    definir_cookie_access(response, str(refresh.access_token))
    definir_cookie_refresh(response, str(refresh))
    return response


def limpar_cookies_autenticacao(response):
    response.delete_cookie(
        settings.AUTH_COOKIE_ACCESS,
        # Precisa ser o mesmo path usado na criacao, senao o navegador mantem o cookie.
        path=settings.AUTH_COOKIE_ACCESS_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    response.delete_cookie(
        settings.AUTH_COOKIE_REFRESH,
        path=settings.AUTH_COOKIE_REFRESH_PATH,
        domain=settings.AUTH_COOKIE_DOMAIN,
        samesite=settings.AUTH_COOKIE_SAMESITE,
    )
    return response
