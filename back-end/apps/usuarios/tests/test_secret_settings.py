import os
import subprocess
import sys

from django.test import SimpleTestCase


class SecretSettingsTests(SimpleTestCase):
    def carregar(self, **valores):
        ambiente = os.environ.copy()
        ambiente.update({
            "DJANGO_DEBUG": "False",
            "DJANGO_ALLOWED_HOSTS": "localhost",
            "DJANGO_SECRET_KEY": "a" * 48,
            "SIMPLE_JWT_SIGNING_KEY": "",
        })
        ambiente.update(valores)
        return subprocess.run(
            [sys.executable, "-c", "import config.settings"],
            env=ambiente, capture_output=True, text=True, check=False,
        )

    def test_rejeita_chave_django_curta_em_producao(self):
        resultado = self.carregar(DJANGO_SECRET_KEY="curta")
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("DJANGO_SECRET_KEY must contain at least 32 bytes", resultado.stderr)

    def test_rejeita_chave_jwt_curta_em_producao(self):
        resultado = self.carregar(SIMPLE_JWT_SIGNING_KEY="curta")
        self.assertNotEqual(resultado.returncode, 0)
        self.assertIn("SIMPLE_JWT_SIGNING_KEY must contain at least 32 bytes", resultado.stderr)

    def test_aceita_chave_forte_com_jwt_usando_chave_django(self):
        self.assertEqual(self.carregar().returncode, 0)

    def _flags_https(self, **valores):
        ambiente = os.environ.copy()
        ambiente.update({"DJANGO_DEBUG": "False", "DJANGO_ALLOWED_HOSTS": "tactify.com.br",
                         "DJANGO_SECRET_KEY": "a" * 48, "SIMPLE_JWT_SIGNING_KEY": ""})
        for chave in ("AUTH_COOKIE_SECURE", "CSRF_COOKIE_SECURE", "SESSION_COOKIE_SECURE",
                      "DJANGO_SECURE_SSL_REDIRECT", "DJANGO_USE_HTTPS"):
            ambiente.pop(chave, None)
        ambiente.update(valores)
        codigo = ("import config.settings as s; print(s.AUTH_COOKIE_SECURE, s.CSRF_COOKIE_SECURE, "
                  "s.SESSION_COOKIE_SECURE, s.SECURE_SSL_REDIRECT, bool(s.SECURE_HSTS_SECONDS))")
        resultado = subprocess.run([sys.executable, "-c", codigo], env=ambiente,
                                   capture_output=True, text=True, check=True)
        return resultado.stdout.split()

    def test_producao_em_http_nao_marca_cookies_como_secure(self):
        self.assertEqual(self._flags_https(DJANGO_USE_HTTPS="False"), ["False"] * 5)

    def test_producao_assume_https_por_padrao(self):
        self.assertEqual(self._flags_https(), ["True"] * 5)

    def test_aceita_chave_jwt_independente(self):
        self.assertEqual(self.carregar(SIMPLE_JWT_SIGNING_KEY="b" * 48).returncode, 0)
