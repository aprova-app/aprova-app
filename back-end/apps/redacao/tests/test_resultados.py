from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.exceptions import ValidationError

from apps.redacao.contratos import CRITERIOS, EstadoRedacao
from apps.redacao.repositorio import ConflitoDeVersao, _repositorio_mock
from apps.redacao.resultados import pontos_redacao
from apps.redacao.servicos import ServicoRedacao


@override_settings(DEBUG=True, ESSAY_REPOSITORY_MODE="mock")
class ResultadosTests(SimpleTestCase):
    def setUp(self):
        _repositorio_mock.cache_clear()
        self.addCleanup(_repositorio_mock.cache_clear)
        self.repo = _repositorio_mock()
        self.cliente = APIClient()
        self.cliente.force_authenticate(SimpleNamespace(id=10, is_authenticated=True))
        self.avaliacao = {
            "topic_adherence": "ON_TOPIC", "topic_feedback": "Atende ao tema.",
            "summary": "Texto organizado.", "criteria": [
                {"criterion": c, "score": 160, "feedback": "Pode melhorar."} for c in CRITERIOS
            ], "strengths": ["Clareza"], "suggestions": ["Desenvolva os argumentos."],
        }

    def em_analise(self, usuario=10):
        servico = ServicoRedacao(self.repo)
        inicial = servico.criar(usuario, 1)
        enviada, _ = servico.enviar(inicial.id, usuario, "Texto ficticio. " * 30, inicial.version)
        return self.repo.salvar_resposta(replace(enviada, status=EstadoRedacao.EM_ANALISE), enviada.version)

    def concluir(self, resposta, avaliacao=None):
        return self.repo.concluir_avaliacao(
            resposta.id, resposta.user_id, avaliacao or self.avaliacao,
            "gemini-3.5-flash-lite", resposta.version,
        )

    def test_resultado_exibe_feedback_aviso_e_credito(self):
        resposta = self.concluir(self.em_analise())
        resultado = self.cliente.get(f"/api/v1/essays/{resposta.id}/result/")
        self.assertEqual(resultado.status_code, 200)
        self.assertEqual(resultado.data["estimated_score"], 800)
        self.assertEqual(resultado.data["points"], 80)
        self.assertEqual(len(resultado.data["feedback"]["criteria"]), 5)
        self.assertIsNotNone(resultado.data["credited_at"])
        self.assertIn("simplificada", resultado.data["analysis_notice"])
        self.assertEqual(pontos_redacao(10), 80)

    def test_consultas_e_repeticoes_nao_duplicam_credito(self):
        resposta = self.em_analise()
        primeira = self.concluir(resposta)
        segunda = self.concluir(resposta)
        self.assertEqual(primeira, segunda)
        for _ in range(3):
            self.cliente.get(f"/api/v1/essays/{resposta.id}/result/")
        self.assertEqual(pontos_redacao(10), 80)

    def test_credito_concorrente_unico(self):
        resposta = self.em_analise()
        barreira = Barrier(2)

        def executar():
            barreira.wait(timeout=5)
            return self.concluir(resposta)

        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(executor.map(lambda _: executar(), range(2)))
        self.assertEqual(resultados[0], resultados[1])
        self.assertEqual(pontos_redacao(10), 80)

    def test_resultado_de_outro_autor_nao_e_exposto(self):
        resposta = self.concluir(self.em_analise(20))
        self.assertEqual(self.cliente.get(f"/api/v1/essays/{resposta.id}/result/").status_code, 404)
        self.assertEqual(pontos_redacao(10), 0)
        self.assertEqual(pontos_redacao(20), 80)

    def test_falha_pendente_e_rascunho_nao_creditam(self):
        for estado in (EstadoRedacao.RASCUNHO, EstadoRedacao.PENDENTE, EstadoRedacao.FALHA):
            resposta = self.repo.criar_resposta(10, 1)
            self.repo.salvar_resposta(replace(resposta, status=estado), resposta.version)
            self.assertEqual(self.cliente.get(f"/api/v1/essays/{resposta.id}/result/").status_code, 409)
        self.assertEqual(pontos_redacao(10), 0)

    def test_fuga_total_credita_zero_sem_confundir_com_falha(self):
        resposta = self.concluir(self.em_analise(), {**self.avaliacao, "topic_adherence": "OFF_TOPIC"})
        self.assertEqual((resposta.estimated_score, resposta.points), (0, 0))
        self.assertIsNotNone(resposta.credited_at)
        self.assertEqual(self.cliente.get(f"/api/v1/essays/{resposta.id}/result/").status_code, 200)

    def test_refazer_preserva_original_e_ganha_credito_proprio(self):
        original = self.concluir(self.em_analise())
        servico = ServicoRedacao(self.repo)
        nova = servico.refazer(original.id, 10)
        self.assertIsNone(nova.credited_at)
        self.assertIsNone(nova.points)
        self.assertEqual(pontos_redacao(10), 80)
        enviada, _ = servico.enviar(nova.id, 10, "Outro texto ficticio. " * 30, nova.version)
        analise = self.repo.salvar_resposta(replace(enviada, status=EstadoRedacao.EM_ANALISE), enviada.version)
        self.concluir(analise)
        self.assertEqual(pontos_redacao(10), 160)
        self.assertEqual(self.repo.obter_resposta(original.id, 10), original)

    def test_nao_altera_credito_existente_ou_aceita_resultado_antigo(self):
        atual = self.em_analise()
        recente = self.repo.salvar_resposta(replace(atual, analysis_attempts=2), atual.version)
        with self.assertRaises(ConflitoDeVersao):
            self.concluir(atual)
        concluida = self.concluir(recente)
        with self.assertRaises(ValueError):
            self.repo.salvar_resposta(replace(concluida, points=100), concluida.version)
        self.assertEqual(pontos_redacao(10), 80)

    def test_ignora_total_e_pontos_informados_fora_dos_criterios(self):
        resposta = self.concluir(self.em_analise(), {**self.avaliacao, "points": 999, "estimated_score": 9999})
        self.assertEqual((resposta.estimated_score, resposta.points), (800, 80))

    def test_avaliacao_invalida_nao_salva_credito_parcial(self):
        resposta = self.em_analise()
        with self.assertRaises(ValidationError):
            self.concluir(resposta, {**self.avaliacao, "criteria": []})
        self.assertEqual(self.repo.obter_resposta(resposta.id, 10), resposta)
        self.assertEqual(pontos_redacao(10), 0)

    @override_settings(ESSAY_AI_ENABLED=False)
    def test_desligar_novas_analises_nao_remove_credito_existente(self):
        self.concluir(self.em_analise())
        self.assertEqual(pontos_redacao(10), 80)

    @patch("apps.enem.views.pratica.desempenho", return_value=[])
    @patch("apps.enem.views.pratica._query", return_value=[{"total": 140}])
    def test_saldo_combina_objetivas_e_redacao(self, consulta, desempenho):
        self.concluir(self.em_analise())
        resultado = self.cliente.get("/api/v1/practice/recommendation/")
        self.assertEqual(resultado.status_code, 200)
        self.assertEqual(resultado.data["objective_points"], 140)
        self.assertEqual(resultado.data["essay_points"], 80)
        self.assertEqual(resultado.data["total_points"], 220)

    @override_settings(ESSAY_REPOSITORY_MODE="disabled")
    @patch("apps.enem.views.pratica.desempenho", return_value=[])
    @patch("apps.enem.views.pratica._query", return_value=[{"total": 140}])
    def test_recurso_desativado_preserva_saldo_objetivo(self, consulta, desempenho):
        self.concluir(self.em_analise())
        resultado = self.cliente.get("/api/v1/practice/recommendation/")
        self.assertEqual(resultado.data["total_points"], 140)
        self.assertEqual(resultado.data["essay_points"], 0)

    @override_settings(DEBUG=False)
    def test_producao_nao_soma_mock(self):
        self.concluir(self.em_analise())
        self.assertEqual(pontos_redacao(10), 0)

    def test_resultado_exige_login(self):
        resposta = self.concluir(self.em_analise())
        cliente = APIClient()
        self.assertIn(cliente.get(f"/api/v1/essays/{resposta.id}/result/").status_code, (401, 403))
