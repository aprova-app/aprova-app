from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient

from apps.redacao.contratos import EstadoRedacao
from apps.redacao.repositorio import RepositorioRedacaoMemoria, _repositorio_mock, obter_repositorio_redacao


@override_settings(DEBUG=True, ESSAY_REPOSITORY_MODE="mock")
class RedacaoAPITest(SimpleTestCase):
    def setUp(self):
        _repositorio_mock.cache_clear()
        self.addCleanup(_repositorio_mock.cache_clear)
        self.client = APIClient()
        self.usuario = SimpleNamespace(id=10, is_authenticated=True)
        self.client.force_authenticate(self.usuario)
        self.texto = "Texto ficticio para demonstracao academica. " * 10

    def criar(self, dados=None):
        resposta = self.client.post("/api/v1/essays/", dados or {}, format="json")
        self.assertEqual(resposta.status_code, 201, resposta.data)
        return resposta.data

    def enviar(self, redacao, **campos):
        return self.client.post(f"/api/v1/essays/{redacao['id']}/submit/", {
            "text": self.texto, "version": redacao["version"], "ai_processing_consent": True, **campos,
        }, format="json")

    def test_lista_temas_ficticios_e_cria_avulsa(self):
        temas = self.client.get("/api/v1/essay-topics/")
        self.assertEqual(temas.status_code, 200)
        self.assertTrue(all(t["is_mock"] for t in temas.data))
        redacao = self.criar({"topic_id": temas.data[0]["id"]})
        self.assertEqual(redacao["status"], "DRAFT")
        self.assertEqual(redacao["storage_mode"], "mock")
        self.assertEqual(redacao["text"], "")
        self.assertIsNone(redacao["mock_exam_id"])
        self.assertIsNone(redacao["estimated_score"])
        self.assertEqual(self.client.get(f"/api/v1/essays/{redacao['id']}/").data, redacao)

    def test_sorteia_tema_quando_nao_informado(self):
        self.assertIn(self.criar()["topic_id"], [1, 2, 3])

    def test_recusa_tema_inexistente_e_catalogo_vazio(self):
        self.assertEqual(self.client.post("/api/v1/essays/", {"topic_id": 999}, format="json").status_code, 404)
        with patch("apps.redacao.views.obter_repositorio_redacao", return_value=RepositorioRedacaoMemoria([])):
            self.assertEqual(self.client.post("/api/v1/essays/", {}, format="json").status_code, 404)

    def test_salva_recupera_e_normaliza_rascunho(self):
        redacao = self.criar()
        url = f"/api/v1/essays/{redacao['id']}/"
        salva = self.client.patch(url, {"text": "  Inicio\r\nFim  ", "version": 1}, format="json")
        self.assertEqual(salva.status_code, 200)
        self.assertEqual(salva.data["version"], 2)
        self.assertEqual(self.client.get(url).data["text"], "Inicio\nFim")
        self.assertEqual(salva.data["status"], "DRAFT")

    def test_recusa_sobrescrita_com_versao_antiga(self):
        redacao = self.criar()
        url = f"/api/v1/essays/{redacao['id']}/"
        self.client.patch(url, {"text": "Novo", "version": 1}, format="json")
        self.assertEqual(self.client.patch(url, {"text": "Antigo", "version": 1}, format="json").status_code, 409)
        self.assertEqual(self.client.get(url).data["text"], "Novo")
        self.assertEqual(self.enviar(redacao).status_code, 409)

    def test_rascunho_vazio_e_permitido_mas_campos_sao_obrigatorios(self):
        redacao = self.criar()
        url = f"/api/v1/essays/{redacao['id']}/"
        self.assertEqual(self.client.patch(url, {"text": "", "version": 1}, format="json").status_code, 200)
        self.assertEqual(self.client.patch(url, {"text": "Outro"}, format="json").status_code, 400)
        self.assertEqual(self.client.patch(url, {"version": 2}, format="json").status_code, 400)

    def test_envia_e_registra_consentimento_sem_corrigir(self):
        redacao = self.criar()
        enviada = self.enviar(redacao)
        self.assertEqual(enviada.status_code, 202)
        self.assertEqual(enviada.data["status"], "PENDING")
        self.assertEqual(enviada.data["text"], self.texto.strip())
        self.assertIsNone(enviada.data["estimated_score"])
        self.assertIsNone(enviada.data["points"])
        self.assertIsNone(enviada.data["feedback"])
        interna = obter_repositorio_redacao().obter_resposta(redacao["id"], 10)
        self.assertIsNotNone(interna.consent_at)
        self.assertEqual(interna.consent_version, "gemini-tcc-v2")
        self.assertEqual(interna.analysis_attempts, 0)

    def test_envio_repetido_reutiliza_mesmo_registro(self):
        redacao = self.criar()
        primeira = self.enviar(redacao)
        segunda = self.enviar(redacao)
        self.assertEqual(segunda.status_code, 200)
        self.assertEqual(primeira.data, segunda.data)
        self.assertEqual(self.client.get("/api/v1/essays/").data["count"], 1)
        self.assertEqual(self.enviar(redacao, text=self.texto + "Alteracao").status_code, 409)

    def test_bloqueia_edicao_de_texto_enviado(self):
        redacao = self.criar()
        enviada = self.enviar(redacao)
        resposta = self.client.patch(f"/api/v1/essays/{redacao['id']}/", {
            "text": "Substituicao", "version": enviada.data["version"],
        }, format="json")
        self.assertEqual(resposta.status_code, 409)
        for estado in (EstadoRedacao.FALHA, EstadoRedacao.EM_ANALISE, EstadoRedacao.CONCLUIDA):
            repo = obter_repositorio_redacao()
            atual = repo.obter_resposta(redacao["id"], 10)
            repo.salvar_resposta(replace(atual, status=estado), atual.version)
            self.assertEqual(self.client.patch(f"/api/v1/essays/{redacao['id']}/", {
                "text": "Outro texto", "version": atual.version + 1,
            }, format="json").status_code, 409)

    def test_recusa_envio_curto_ou_sem_consentimento(self):
        redacao = self.criar()
        self.assertEqual(self.enviar(redacao, text="Curto").status_code, 400)
        self.assertEqual(self.enviar(redacao, ai_processing_consent=False).status_code, 400)
        resposta = self.client.post(f"/api/v1/essays/{redacao['id']}/submit/", {
            "text": self.texto, "version": 1,
        }, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(obter_repositorio_redacao().obter_resposta(redacao["id"], 10).status, EstadoRedacao.RASCUNHO)

    def test_recusa_campos_controlados_pelo_servidor(self):
        for dados in ({"user_id": 20}, {"points": 100}, {"mock_exam_id": 1}):
            self.assertEqual(self.client.post("/api/v1/essays/", dados, format="json").status_code, 400)
        redacao = self.criar()
        self.assertEqual(self.client.patch(f"/api/v1/essays/{redacao['id']}/", {
            "version": 1, "text": "Rascunho", "status": "COMPLETED",
        }, format="json").status_code, 400)
        self.assertEqual(self.enviar(redacao, points=100).status_code, 400)

    def test_usuario_nao_acessa_redacao_de_outro(self):
        redacao = self.criar()
        self.client.force_authenticate(SimpleNamespace(id=20, is_authenticated=True))
        url = f"/api/v1/essays/{redacao['id']}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"text": "Outro", "version": 1}, format="json").status_code, 404)
        self.assertEqual(self.enviar(redacao).status_code, 404)
        self.assertEqual(self.client.post(url + "retake/", {}, format="json").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/essays/").data["count"], 0)

    def test_todas_as_rotas_exigem_login(self):
        self.client = APIClient()
        for metodo, url in [("get", "/essay-topics/"), ("get", "/essays/"), ("post", "/essays/"),
                            ("get", "/essays/1/"), ("patch", "/essays/1/"),
                            ("post", "/essays/1/submit/"), ("post", "/essays/1/retake/")]:
            self.assertIn(getattr(self.client, metodo)("/api/v1" + url).status_code, (401, 403))

    def test_escrita_com_cookie_exige_csrf(self):
        cliente = APIClient(enforce_csrf_checks=True)
        cliente.cookies["access_token"] = "token-de-teste"
        with patch("apps.usuarios.authentication.CookieJWTAuthentication.get_validated_token", return_value={}), \
             patch("apps.usuarios.authentication.CookieJWTAuthentication.get_user", return_value=self.usuario):
            sem_token = cliente.post("/api/v1/essays/", {}, format="json")
            self.assertEqual(sem_token.status_code, 403)
            cliente.get("/api/usuarios/csrf/")
            token = cliente.cookies["csrftoken"].value
            com_token = cliente.post("/api/v1/essays/", {}, format="json", HTTP_X_CSRFTOKEN=token)
            self.assertEqual(com_token.status_code, 201)

    def test_id_inexistente(self):
        self.assertEqual(self.client.get("/api/v1/essays/999/").status_code, 404)

    def test_lista_paginada_sem_texto_e_sem_outros_usuarios(self):
        for _ in range(3):
            self.criar()
        self.client.force_authenticate(SimpleNamespace(id=20, is_authenticated=True))
        self.criar()
        self.client.force_authenticate(self.usuario)
        resposta = self.client.get("/api/v1/essays/?limit=2")
        self.assertEqual(resposta.data["count"], 3)
        self.assertEqual(len(resposta.data["results"]), 2)
        self.assertNotIn("text", resposta.data["results"][0])
        self.assertIsNotNone(resposta.data["next"])

    def test_refazer_preserva_original_e_nao_copia_texto(self):
        original = self.criar()
        self.assertEqual(self.client.post(f"/api/v1/essays/{original['id']}/retake/", {}, format="json").status_code, 409)
        enviada = self.enviar(original)
        nova = self.client.post(f"/api/v1/essays/{original['id']}/retake/", {}, format="json")
        self.assertEqual(nova.status_code, 201)
        self.assertNotEqual(nova.data["id"], original["id"])
        self.assertEqual(nova.data["topic_id"], original["topic_id"])
        self.assertEqual(nova.data["previous_attempt_id"], original["id"])
        self.assertEqual(nova.data["text"], "")
        self.assertEqual(nova.data["status"], "DRAFT")
        self.assertEqual(self.client.get(f"/api/v1/essays/{original['id']}/").data, enviada.data)

    def test_vinculo_simulado_nao_e_criado_ou_enviado_pela_api_avulsa(self):
        interna = obter_repositorio_redacao().criar_resposta(10, 1, simulado_id=20)
        redacao = {"id": interna.id, "version": interna.version}
        self.assertEqual(self.enviar(redacao).status_code, 409)
        self.assertEqual(self.client.post(f"/api/v1/essays/{interna.id}/retake/", {}, format="json").status_code, 409)

    @override_settings(ESSAY_REPOSITORY_MODE="disabled")
    def test_recurso_desativado_retorna_503(self):
        self.assertEqual(self.client.get("/api/v1/essay-topics/").status_code, 503)

    @override_settings(DEBUG=False)
    def test_mock_em_producao_retorna_503(self):
        self.assertEqual(self.client.get("/api/v1/essay-topics/").status_code, 503)

    def test_envios_concorrentes_nao_duplicam_submissao(self):
        redacao = self.criar()
        barreira = Barrier(2)

        def enviar():
            cliente = APIClient()
            cliente.force_authenticate(self.usuario)
            barreira.wait(timeout=10)
            resposta = cliente.post(f"/api/v1/essays/{redacao['id']}/submit/", {
                "text": self.texto, "version": 1, "ai_processing_consent": True,
            }, format="json")
            return resposta.status_code, resposta.data["version"]

        with ThreadPoolExecutor(max_workers=2) as executor:
            tarefas = [executor.submit(enviar) for _ in range(2)]
            resultados = [tarefa.result(timeout=15) for tarefa in tarefas]
        self.assertEqual(sorted(codigo for codigo, _ in resultados), [200, 202])
        self.assertEqual({versao for _, versao in resultados}, {2})
