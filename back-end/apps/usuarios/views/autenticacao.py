from django.conf import settings
from django.middleware.csrf import get_token
from rest_framework import status
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.usuarios.authentication import CookieJWTAuthentication, enforce_csrf
from apps.usuarios.serializers import (
    ExclusaoContaSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    UsuarioSerializer,
    UsuarioUpdateSerializer,
)
from apps.usuarios.services import (
    autenticar_usuario, definir_cookie_access, definir_cookie_refresh,
    definir_cookies_autenticacao, gerar_tokens, limpar_cookies_autenticacao,
)
from apps.usuarios.throttles import ExclusaoContaThrottle, LoginRateThrottle
from apps.usuarios.models import Usuario
from apps.usuarios.services.exclusao import excluir_conta


class CsrfCookieView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({"detail": get_token(request)})


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [LoginRateThrottle]

    def post(self, request):
        enforce_csrf(request)
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        usuario = autenticar_usuario(**serializer.validated_data)

        response = Response(UsuarioSerializer(usuario).data, status=status.HTTP_200_OK)
        return definir_cookies_autenticacao(response, gerar_tokens(usuario))


class LogoutView(APIView):
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH)
        if refresh_token:
            try:
                RefreshToken(refresh_token).blacklist()
            except TokenError:
                pass
        return limpar_cookies_autenticacao(Response(status=status.HTTP_204_NO_CONTENT))


class CookieTokenRefreshView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        enforce_csrf(request)
        raw_refresh = request.COOKIES.get(settings.AUTH_COOKIE_REFRESH)
        if raw_refresh is None:
            raise AuthenticationFailed("Refresh token não encontrado.")

        serializer = TokenRefreshSerializer(data={"refresh": raw_refresh})
        try:
            token = RefreshToken(raw_refresh)
            if not Usuario.objects.filter(pk=token["user_id"], is_active=True).exists():
                return limpar_cookies_autenticacao(Response(status=status.HTTP_401_UNAUTHORIZED))
            serializer.is_valid(raise_exception=True)
        except (TokenError, InvalidToken):
            response = Response(status=status.HTTP_401_UNAUTHORIZED)
            return limpar_cookies_autenticacao(response)

        dados = serializer.validated_data
        response = Response(status=status.HTTP_200_OK)
        definir_cookie_access(response, dados["access"])
        if "refresh" in dados:
            definir_cookie_refresh(response, dados["refresh"])
        return response


class MeView(APIView):
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        return [ExclusaoContaThrottle()] if self.request.method == "DELETE" else super().get_throttles()

    def delete(self, request):
        serializer = ExclusaoContaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        excluir_conta(request.user.pk, serializer.validated_data["password"])
        return limpar_cookies_autenticacao(Response(status=status.HTTP_204_NO_CONTENT))

    def get(self, request):
        return Response(UsuarioSerializer(request.user).data)

    def patch(self, request):
        serializer = UsuarioUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(UsuarioSerializer(request.user).data)


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        if request.user.is_authenticated:
            serializer = PasswordResetRequestSerializer(
                data={},
                context={"request": request, "frontend_url": settings.FRONTEND_URLS.split(",")[0].strip()},
            )
        else:
            serializer = PasswordResetRequestSerializer(
                data=request.data,
                context={"request": request, "frontend_url": settings.FRONTEND_URLS.split(",")[0].strip()},
            )

        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Se a conta existir, um e-mail de recuperação foi enviado."}, status=status.HTTP_200_OK)


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "Senha redefinida com sucesso."}, status=status.HTTP_200_OK)
