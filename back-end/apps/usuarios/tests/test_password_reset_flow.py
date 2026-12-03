from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.contrib.auth.tokens import PasswordResetTokenGenerator

from apps.usuarios.models import Usuario


class PasswordResetFlowTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.user = Usuario.objects.create_user(
            email="flow@example.com",
            password="SenhaForte123!",
            nome="Fluxo Usuário",
        )

    def _get_csrf(self):
        self.client.get(reverse("usuarios-csrf"))
        return self.client.cookies.get("csrftoken").value

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_request_envia_email_para_conta_cadastrada(self):
        csrf = self._get_csrf()
        response = self.client.post(
            reverse("usuarios-password-reset-request"),
            {"email": self.user.email},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.user.email, mail.outbox[0].to)
        self.assertIn("AprovaApp", mail.outbox[0].subject)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_request_autenticado_envia_email_para_usuario_da_sessao(self):
        csrf = self._get_csrf()
        login_response = self.client.post(
            reverse("usuarios-login"),
            {"email": self.user.email, "password": "SenhaForte123!"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(login_response.status_code, 200)

        csrf = self._get_csrf()
        response = self.client.post(
            reverse("usuarios-password-reset-request"),
            {},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_confirm_reset_updates_password_and_invalidates_token(self):
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = PasswordResetTokenGenerator().make_token(self.user)
        csrf = self._get_csrf()

        response = self.client.post(
            reverse("usuarios-password-reset-confirm"),
            {
                "uid": uid,
                "token": token,
                "password": "NovaSenhaSegura123!",
                "password2": "NovaSenhaSegura123!",
            },
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )

        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NovaSenhaSegura123!"))

        login_response = self.client.post(
            reverse("usuarios-login"),
            {"email": self.user.email, "password": "NovaSenhaSegura123!"},
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )
        self.assertEqual(login_response.status_code, 200)

        token_after_update = PasswordResetTokenGenerator().make_token(self.user)
        self.assertNotEqual(token_after_update, token)

        response2 = self.client.post(
            reverse("usuarios-password-reset-confirm"),
            {
                "uid": uid,
                "token": token,
                "password": "OutraSenhaSegura123!",
                "password2": "OutraSenhaSegura123!",
            },
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf,
        )

        self.assertEqual(response2.status_code, 400)
