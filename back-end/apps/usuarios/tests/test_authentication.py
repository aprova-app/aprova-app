from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status

from apps.usuarios.models import Usuario


class AuthenticationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = Client(enforce_csrf_checks=True)
        self.user = Usuario.objects.create_user(
            email="test@example.com",
            password="strong_password_123",
            nome="Teste Usuário",
        )

    def _get_csrf(self):
        self.client.get(reverse("usuarios-csrf"))
        return self.client.cookies.get("csrftoken").value

    def _login(self):
        csrf = self._get_csrf()
        response = self.client.post(
            reverse("usuarios-login"),
            {"email": "test@example.com", "password": "strong_password_123"},
            HTTP_X_CSRFTOKEN=csrf,
            content_type="application/json",
        )
        return response

    def test_login_valido_define_cookies_http_only(self):
        response = self._login()

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(settings.AUTH_COOKIE_ACCESS, response.cookies)
        self.assertIn(settings.AUTH_COOKIE_REFRESH, response.cookies)
        self.assertTrue(response.cookies[settings.AUTH_COOKIE_ACCESS]["httponly"])
        self.assertTrue(response.cookies[settings.AUTH_COOKIE_REFRESH]["httponly"])
        self.assertEqual(response.cookies[settings.AUTH_COOKIE_ACCESS]["path"], settings.AUTH_COOKIE_ACCESS_PATH)
        self.assertEqual(response.cookies[settings.AUTH_COOKIE_REFRESH]["path"], settings.AUTH_COOKIE_REFRESH_PATH)

    def test_login_invalido_nao_define_cookies(self):
        csrf = self._get_csrf()
        response = self.client.post(
            reverse("usuarios-login"),
            {"email": "test@example.com", "password": "wrong_password"},
            HTTP_X_CSRFTOKEN=csrf,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertNotIn(settings.AUTH_COOKIE_ACCESS, response.cookies)
        self.assertNotIn(settings.AUTH_COOKIE_REFRESH, response.cookies)

    def test_acesso_com_token_valido_retorna_usuario(self):
        self._login()
        response = self.client.get(reverse("usuarios-me"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.json()["email"], self.user.email)

    def test_acesso_sem_autenticacao_retorna_401(self):
        response = self.client.get(reverse("usuarios-me"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_csrf_nao_presente_no_login_retorna_403(self):
        response = self.client.post(
            reverse("usuarios-login"),
            {"email": "test@example.com", "password": "strong_password_123"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_refresh_valido_renova_access_token(self):
        self._login()
        csrf = self._get_csrf()
        response = self.client.post(
            reverse("usuarios-token-refresh"),
            {},
            HTTP_X_CSRFTOKEN=csrf,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(settings.AUTH_COOKIE_ACCESS, response.cookies)

    def test_refresh_invalido_limpa_cookies(self):
        csrf = self._get_csrf()
        self.client.cookies[settings.AUTH_COOKIE_REFRESH] = "invalid-token"
        response = self.client.post(
            reverse("usuarios-token-refresh"),
            {},
            HTTP_X_CSRFTOKEN=csrf,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(response.cookies[settings.AUTH_COOKIE_ACCESS].value, "")
        self.assertEqual(response.cookies[settings.AUTH_COOKIE_REFRESH].value, "")

    def test_refresh_reutilizado_falha_apos_rotacao(self):
        first_response = self._login()
        old_refresh = first_response.cookies[settings.AUTH_COOKIE_REFRESH].value

        csrf = self._get_csrf()
        response1 = self.client.post(
            reverse("usuarios-token-refresh"),
            {},
            HTTP_X_CSRFTOKEN=csrf,
            content_type="application/json",
        )
        self.assertEqual(response1.status_code, status.HTTP_200_OK)

        self.client.cookies[settings.AUTH_COOKIE_REFRESH] = old_refresh
        response2 = self.client.post(
            reverse("usuarios-token-refresh"),
            {},
            HTTP_X_CSRFTOKEN=csrf,
            content_type="application/json",
        )
        self.assertEqual(response2.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_limpa_e_revoga_refresh_token(self):
        login_response = self._login()
        refresh_token = login_response.cookies[settings.AUTH_COOKIE_REFRESH].value

        csrf = self._get_csrf()
        response = self.client.post(
            reverse("usuarios-logout"),
            {},
            HTTP_X_CSRFTOKEN=csrf,
            content_type="application/json",
        )

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(response.cookies[settings.AUTH_COOKIE_ACCESS].value, "")
        self.assertEqual(response.cookies[settings.AUTH_COOKIE_REFRESH].value, "")
        # O navegador so apaga o cookie se o path for o mesmo usado na criacao.
        self.assertEqual(response.cookies[settings.AUTH_COOKIE_ACCESS]["path"],
                         login_response.cookies[settings.AUTH_COOKIE_ACCESS]["path"])
        self.assertEqual(response.cookies[settings.AUTH_COOKIE_REFRESH]["path"],
                         login_response.cookies[settings.AUTH_COOKIE_REFRESH]["path"])

        self.client.cookies[settings.AUTH_COOKIE_REFRESH] = refresh_token
        response = self.client.post(
            reverse("usuarios-token-refresh"),
            {},
            HTTP_X_CSRFTOKEN=csrf,
            content_type="application/json",
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token_reutilizado_em_duas_requisicoes_simultaneas(self):
        login_response = self._login()
        old_refresh = login_response.cookies[settings.AUTH_COOKIE_REFRESH].value

        client1 = Client(enforce_csrf_checks=True)
        client2 = Client(enforce_csrf_checks=True)
        client1.cookies["csrftoken"] = self._get_csrf()
        client2.cookies["csrftoken"] = self._get_csrf()
        client1.cookies[settings.AUTH_COOKIE_REFRESH] = old_refresh
        client2.cookies[settings.AUTH_COOKIE_REFRESH] = old_refresh

        response1 = client1.post(
            reverse("usuarios-token-refresh"),
            {},
            HTTP_X_CSRFTOKEN=client1.cookies["csrftoken"].value,
            content_type="application/json",
        )
        response2 = client2.post(
            reverse("usuarios-token-refresh"),
            {},
            HTTP_X_CSRFTOKEN=client2.cookies["csrftoken"].value,
            content_type="application/json",
        )

        self.assertTrue(
            {response1.status_code, response2.status_code} == {status.HTTP_200_OK, status.HTTP_401_UNAUTHORIZED}
        )

    @override_settings(DEBUG=False, AUTH_COOKIE_SECURE=True)
    def test_cookies_de_https_sao_secure_em_producao(self):
        response = self._login()
        self.assertTrue(response.cookies[settings.AUTH_COOKIE_ACCESS]["secure"])
        self.assertTrue(response.cookies[settings.AUTH_COOKIE_REFRESH]["secure"])
