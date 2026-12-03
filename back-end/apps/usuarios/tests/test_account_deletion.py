from unittest.mock import patch

from django.conf import settings
from django.core.cache import cache
from django.db import connection
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

from apps.redacao.repositorio import RepositorioRedacaoMemoria
from apps.usuarios.models import Usuario


@override_settings(DEBUG=True, ESSAY_REPOSITORY_MODE="mock")
class AccountDeletionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.client = Client(enforce_csrf_checks=True)
        self.usuario = Usuario.objects.create_user(email="excluir@example.com", password="senha-teste-123", nome="Aluno")
        self.outro = Usuario.objects.create_user(email="manter@example.com", password="senha-teste-456", nome="Outro")
        self.repo = RepositorioRedacaoMemoria()
        self.repo.criar_resposta(self.usuario.id, 1)
        self.repo.criar_resposta(self.outro.id, 1)
        self.repo_patch = patch("apps.usuarios.services.exclusao.obter_repositorio_redacao", return_value=self.repo)
        self.repo_patch.start()
        self.addCleanup(self.repo_patch.stop)
        self.csrf = self.client.get(reverse("usuarios-csrf")).cookies["csrftoken"].value
        response = self.client.post(reverse("usuarios-login"), {"email": self.usuario.email, "password": "senha-teste-123"}, content_type="application/json", HTTP_X_CSRFTOKEN=self.csrf)
        self.assertEqual(response.status_code, 200)
        self.tokens = {key: self.client.cookies[key].value for key in (settings.AUTH_COOKIE_ACCESS, settings.AUTH_COOKIE_REFRESH)}

    def excluir(self, dados=None, csrf=True):
        kwargs = {"HTTP_X_CSRFTOKEN": self.csrf} if csrf else {}
        with self.captureOnCommitCallbacks(execute=True):
            return self.client.delete(reverse("usuarios-me"), dados if dados is not None else {"password": "senha-teste-123", "confirm": True}, content_type="application/json", **kwargs)

    def criar_prova(self, usuario):
        with connection.cursor() as c:
            c.execute("INSERT INTO t_simulado (id_usuario, js_parametros) VALUES (%s, '{}'::jsonb) RETURNING cd_simulado", [usuario.id])
            simulado = c.fetchone()[0]
            c.execute("INSERT INTO t_simulado_questao (cd_simulado,cd_questao,nr_ordem) VALUES (%s,100,1)", [simulado])
            c.execute("INSERT INTO t_resposta (cd_usuario,cd_simulado,cd_questao,cd_alternativa,in_acertou) VALUES (%s,%s,100,1,true)", [usuario.id, simulado])
            c.execute("INSERT INTO t_resultado_simulado (cd_usuario,cd_simulado,nr_questoes,nr_respondidas,nr_acertos,nr_erros,vl_percentual,nr_pontos) VALUES (%s,%s,1,1,1,0,100,20)", [usuario.id, simulado])
            c.execute("INSERT INTO t_desafio_diario (cd_usuario,cd_simulado,dt_referencia) VALUES (%s,%s,CURRENT_DATE)", [usuario.id, simulado])
        return simulado

    def test_remove_conta_historico_tokens_e_redacoes_sem_afetar_outro_usuario(self):
        usuario_id = self.usuario.id
        simulado = self.criar_prova(self.usuario)
        outro_simulado = self.criar_prova(self.outro)
        response = self.excluir()
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Usuario.objects.filter(pk=usuario_id).exists())
        self.assertTrue(Usuario.objects.filter(pk=self.outro.id).exists())
        self.assertFalse(OutstandingToken.objects.filter(user_id=usuario_id).exists())
        self.assertEqual(self.repo.listar_respostas(usuario_id), [])
        self.assertEqual(len(self.repo.listar_respostas(self.outro.id)), 1)
        with connection.cursor() as c:
            for tabela in ("t_resposta", "t_resultado_simulado", "t_desafio_diario", "t_simulado_questao", "t_simulado"):
                c.execute(f"SELECT count(*) FROM {tabela} WHERE cd_simulado=%s", [simulado])
                self.assertEqual(c.fetchone()[0], 0)
                c.execute(f"SELECT count(*) FROM {tabela} WHERE cd_simulado=%s", [outro_simulado])
                self.assertEqual(c.fetchone()[0], 1)
        for nome in self.tokens:
            self.assertEqual(response.cookies[nome]["max-age"], 0)

    def test_senha_incorreta_nao_exclui(self):
        self.assertEqual(self.excluir({"password": "errada", "confirm": True}).status_code, 400)
        self.assertTrue(Usuario.objects.filter(pk=self.usuario.id).exists())

    def test_exige_senha_e_confirmacao(self):
        for dados in ({}, {"password": "senha-teste-123"}, {"password": "senha-teste-123", "confirm": False}):
            self.assertEqual(self.excluir(dados).status_code, 400)
        self.assertTrue(Usuario.objects.filter(pk=self.usuario.id).exists())

    def test_exige_csrf(self):
        self.assertEqual(self.excluir(csrf=False).status_code, 403)
        self.assertTrue(Usuario.objects.filter(pk=self.usuario.id).exists())

    def test_exige_autenticacao(self):
        self.client.cookies.pop(settings.AUTH_COOKIE_ACCESS)
        self.assertEqual(self.excluir().status_code, 401)

    def test_tokens_antigos_e_login_nao_funcionam_apos_exclusao(self):
        self.assertEqual(self.excluir().status_code, 204)
        for key, value in self.tokens.items():
            self.client.cookies[key] = value
        self.assertEqual(self.client.get(reverse("usuarios-me")).status_code, 401)
        self.client.cookies.pop(settings.AUTH_COOKIE_ACCESS)
        self.assertEqual(self.client.post(reverse("usuarios-token-refresh"), {}, content_type="application/json", HTTP_X_CSRFTOKEN=self.csrf).status_code, 401)
        self.assertEqual(self.client.post(reverse("usuarios-login"), {"email": self.usuario.email, "password": "senha-teste-123"}, content_type="application/json", HTTP_X_CSRFTOKEN=self.csrf).status_code, 401)

    def test_falha_no_banco_reverte_historico_e_preserva_redacoes(self):
        simulado = self.criar_prova(self.usuario)
        with patch.object(Usuario, "delete", side_effect=RuntimeError("falha simulada")):
            with self.assertRaises(RuntimeError):
                self.excluir()
        self.assertTrue(Usuario.objects.filter(pk=self.usuario.id).exists())
        self.assertEqual(len(self.repo.listar_respostas(self.usuario.id)), 1)
        with connection.cursor() as c:
            c.execute("SELECT count(*) FROM t_simulado WHERE cd_simulado=%s", [simulado])
            self.assertEqual(c.fetchone()[0], 1)

    def test_limita_tentativas_de_senha(self):
        for _ in range(5):
            self.assertEqual(self.excluir({"password": "errada", "confirm": True}).status_code, 400)
        self.assertEqual(self.excluir().status_code, 429)
