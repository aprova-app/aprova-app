from unittest.mock import patch

from django.db import connection
from django.test import TestCase, override_settings

from apps.enem.tests import test_mock_exam_api as exames
from apps.redacao.contratos import CRITERIOS
from apps.redacao.gemini import FalhaAnalise
from apps.redacao.processamento import _solicitacoes
from apps.redacao.repositorio import _repositorio_mock


@override_settings(DEBUG=True, ESSAY_REPOSITORY_MODE="mock", ESSAY_AI_ENABLED=True,
                   ESSAY_AI_ADULT_DEMO=True, GEMINI_API_KEY="chave-ficticia",
                   ESSAY_AI_MODEL="gemini-3.5-flash-lite")
class RedacaoSimuladoTests(TestCase):
    def setUp(self):
        exames.MockExamAPITest.setUp(self)
        _repositorio_mock.cache_clear()
        _solicitacoes.clear()
        self.addCleanup(_repositorio_mock.cache_clear)
        self.texto = "Texto ficticio para demonstracao. " * 15

    def tearDown(self):
        exames.MockExamAPITest.tearDown(self)

    def criar(self):
        criada = self.client.post("/api/v1/mock-exams/", {**self.filtros, "include_essay": True}, format="json")
        self.assertEqual(criada.status_code, 201, criada.data)
        simulado = criada.data["id"]
        detalhe = self.client.get(f"/api/v1/mock-exams/{simulado}/").data
        return simulado, detalhe["essay"]

    def enviar(self, simulado, essay):
        return self.client.post(f"/api/v1/mock-exams/{simulado}/submit/", {
            "answers": [{"question_id": 10, "alternative_id": 51}, {"question_id": 11, "alternative_id": 52}],
            "essay": {"text": self.texto, "version": essay["version"], "ai_processing_consent": True},
        }, format="json")

    def test_cria_salva_e_envia_junto_com_questoes(self):
        simulado, essay = self.criar()
        self.assertEqual(essay["mock_exam_id"], simulado)
        self.assertEqual(essay["status"], "DRAFT")
        salva = self.client.patch(f"/api/v1/essays/{essay['id']}/", {
            "text": self.texto, "version": essay["version"],
        }, format="json")
        self.assertEqual(salva.status_code, 200)
        self.assertEqual(self.enviar(simulado, salva.data).status_code, 201)
        self.assertEqual(self.client.get(f"/api/v1/essays/{essay['id']}/").data["status"], "PENDING")
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{simulado}/result/").status_code, 200)

    def test_nao_finaliza_sem_redacao_ou_com_versao_antiga(self):
        simulado, essay = self.criar()
        resposta = self.client.post(f"/api/v1/mock-exams/{simulado}/submit/", {
            "answers": [{"question_id": 10, "alternative_id": 51}, {"question_id": 11, "alternative_id": 52}],
        }, format="json")
        self.assertEqual(resposta.status_code, 400)
        self.assertEqual(self.enviar(simulado, {**essay, "version": 999}).status_code, 409)
        self.assertEqual(self.client.get(f"/api/v1/mock-exams/{simulado}/result/").status_code, 404)

    def test_rota_avulsa_nao_envia_ou_refaz_vinculada(self):
        _, essay = self.criar()
        resposta = self.client.post(f"/api/v1/essays/{essay['id']}/submit/", {
            "text": self.texto, "version": essay["version"], "ai_processing_consent": True,
        }, format="json")
        self.assertEqual(resposta.status_code, 409)
        self.assertEqual(self.client.post(f"/api/v1/essays/{essay['id']}/retake/", {}, format="json").status_code, 409)

    @patch("apps.redacao.processamento.ClienteGemini.avaliar")
    def test_falha_da_ia_preserva_objetivas_e_historia(self, avaliar):
        simulado, essay = self.criar()
        self.assertEqual(self.enviar(simulado, essay).status_code, 201)
        avaliar.side_effect = FalhaAnalise("AI_TIMEOUT")
        self.assertEqual(self.client.post(f"/api/v1/essays/{essay['id']}/analyze/", {}, format="json").status_code, 503)
        resultado = self.client.get(f"/api/v1/mock-exams/{simulado}/result/")
        self.assertEqual(resultado.status_code, 200)
        self.assertEqual(resultado.data["correct_answers"], 2)
        self.assertEqual(resultado.data["essay"]["status"], "FAILED")
        self.assertEqual(resultado.data["essay_points"], 0)
        self.assertEqual(resultado.data["total_points"], 40)
        historico = self.client.get("/api/v1/mock-exams/history/").data["results"][0]
        self.assertEqual(historico["essay"]["status"], "FAILED")
        self.assertNotIn("text", historico["essay"])

    @patch("apps.redacao.processamento.ClienteGemini.avaliar")
    def test_resultado_soma_sem_duplicar_e_refazer_mantem_tema(self, avaliar):
        avaliar.return_value = {"topic_adherence": "ON_TOPIC", "topic_feedback": "Atende ao tema.",
            "summary": "Texto organizado.", "criteria": [{"criterion": c, "score": 160, "feedback": "Bom."} for c in CRITERIOS],
            "strengths": ["Clareza"], "suggestions": ["Desenvolva os argumentos."]}
        simulado, essay = self.criar()
        self.enviar(simulado, essay)
        analise = self.client.post(f"/api/v1/essays/{essay['id']}/analyze/", {}, format="json")
        self.assertEqual(analise.status_code, 200, analise.data)
        resultado = self.client.get(f"/api/v1/mock-exams/{simulado}/result/").data
        self.assertEqual((resultado["objective_points"], resultado["essay_points"], resultado["total_points"]), (40, 80, 120))
        self.assertEqual(self.client.get("/api/v1/practice/recommendation/").data["total_points"], 120)
        nova = self.client.post(f"/api/v1/mock-exams/{simulado}/retake/", {}, format="json")
        self.assertEqual(nova.status_code, 201, nova.data)
        nova_redacao = self.client.get(f"/api/v1/mock-exams/{nova.data['id']}/").data["essay"]
        self.assertEqual(nova_redacao["topic_id"], essay["topic_id"])
        self.assertEqual(nova_redacao["previous_attempt_id"], essay["id"])
        self.assertEqual(nova_redacao["text"], "")
        self.assertIsNone(nova_redacao["points"])
        self.assertEqual(resultado["essay"]["status"], "COMPLETED")

    def test_mock_perdido_nao_apaga_resultado_objetivo(self):
        simulado, essay = self.criar()
        self.enviar(simulado, essay)
        _repositorio_mock.cache_clear()
        resultado = self.client.get(f"/api/v1/mock-exams/{simulado}/result/")
        self.assertEqual(resultado.status_code, 200)
        self.assertEqual(resultado.data["points"], 40)
        self.assertIsNone(resultado.data["essay"])
        self.assertIn("essay_error", resultado.data)
        self.assertEqual(self.client.post(f"/api/v1/mock-exams/{simulado}/retake/", {}, format="json").status_code, 409)

    @override_settings(ESSAY_REPOSITORY_MODE="disabled")
    def test_modo_desligado_nao_cria_simulado_parcial(self):
        self.assertFalse(self.client.get("/api/v1/essay-options/").data["available"])
        resposta = self.client.post("/api/v1/mock-exams/", {**self.filtros, "include_essay": True}, format="json")
        self.assertEqual(resposta.status_code, 503)
        with connection.cursor() as cursor:
            cursor.execute("SELECT count(*) FROM t_simulado")
            self.assertEqual(cursor.fetchone()[0], 0)
