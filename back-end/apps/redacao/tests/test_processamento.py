import json
from dataclasses import replace
from datetime import timedelta
from unittest.mock import MagicMock, patch
from types import SimpleNamespace

import requests
from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.redacao.contratos import CRITERIOS, EstadoRedacao
from apps.redacao.gemini import ClienteGemini, FalhaAnalise
from apps.redacao.processamento import _solicitacoes, analisar
from apps.redacao.repositorio import RegistroNaoEncontrado, RepositorioRedacaoMemoria
from apps.redacao.servicos import ConflitoRedacao, ServicoRedacao


@override_settings(DEBUG=True, ESSAY_REPOSITORY_MODE="mock", ESSAY_AI_ENABLED=True,
                   ESSAY_AI_ADULT_DEMO=True, GEMINI_API_KEY="chave-ficticia",
                   ESSAY_AI_MODEL="gemini-3.5-flash-lite")
class ProcessamentoTests(SimpleTestCase):
    def setUp(self):
        _solicitacoes.clear()
        self.repo = RepositorioRedacaoMemoria()
        servico = ServicoRedacao(self.repo)
        inicial = servico.criar(10)
        self.redacao, _ = servico.enviar(inicial.id, 10, "Texto ficticio. " * 30, inicial.version)
        self.avaliacao = {
            "topic_adherence": "ON_TOPIC", "topic_feedback": "Atende ao tema.",
            "summary": "Boa organizacao.", "criteria": [
                {"criterion": c, "score": 160, "feedback": "Pode melhorar."} for c in CRITERIOS
            ], "strengths": ["Clareza"], "suggestions": ["Desenvolva os argumentos."],
        }

    def resposta_http(self, status=200, payload=None):
        resposta = MagicMock()
        resposta.status_code = status
        resposta.headers = {"Retry-After": "120"}
        dados = payload or {"candidates": [{"finishReason": "STOP", "content": {
            "parts": [{"text": json.dumps(self.avaliacao)}]}}]}
        resposta.iter_content.return_value = [json.dumps(dados).encode()]
        contexto = MagicMock()
        contexto.__enter__.return_value = resposta
        return contexto

    @patch("apps.redacao.gemini.requests.post")
    def test_sucesso_calcula_nota_e_preserva_texto(self, post):
        post.return_value = self.resposta_http()
        resultado = analisar(self.repo, self.redacao.id, 10)
        self.assertEqual(resultado.status, EstadoRedacao.CONCLUIDA)
        self.assertEqual((resultado.estimated_score, resultado.points), (800, 80))
        self.assertEqual(resultado.text, self.redacao.text)
        self.assertIsNotNone(resultado.credited_at)
        self.assertEqual(self.repo.total_pontos(10), 80)
        analisar(self.repo, resultado.id, 10)
        self.assertEqual(self.repo.total_pontos(10), 80)
        post.assert_called_once()
        self.assertEqual(post.call_args.kwargs["timeout"], (5, 45))
        self.assertFalse(post.call_args.kwargs["allow_redirects"])

    @patch("apps.redacao.processamento.ClienteGemini")
    def test_exclusao_durante_analise_nao_recria_redacao(self, cliente):
        def responder(*args):
            self.repo.excluir_respostas_usuario(10)
            return self.avaliacao
        cliente.return_value.avaliar.side_effect = responder
        with self.assertRaises(RegistroNaoEncontrado):
            analisar(self.repo, self.redacao.id, 10)
        self.assertEqual(self.repo.listar_respostas(10), [])
        self.assertEqual(self.repo.total_pontos(10), 0)

    @patch("apps.redacao.gemini.requests.post")
    def test_fuga_total_zera(self, post):
        self.avaliacao["topic_adherence"] = "OFF_TOPIC"
        post.return_value = self.resposta_http()
        resultado = analisar(self.repo, self.redacao.id, 10)
        self.assertEqual((resultado.estimated_score, resultado.points), (0, 0))

    @patch("apps.redacao.gemini.requests.post")
    def test_timeout_nao_repete_e_nao_expoe_detalhes(self, post):
        post.side_effect = requests.Timeout("chave-ficticia texto privado")
        with self.assertRaises(FalhaAnalise) as erro:
            analisar(self.repo, self.redacao.id, 10)
        self.assertEqual(str(erro.exception), "AI_TIMEOUT")
        atual = self.repo.obter_resposta(self.redacao.id, 10)
        self.assertEqual(atual.status, EstadoRedacao.FALHA)
        self.assertIsNone(atual.estimated_score)
        self.assertIsNone(atual.credited_at)
        self.assertEqual(self.repo.total_pontos(10), 0)
        self.assertEqual(atual.analysis_attempts, 1)
        post.assert_called_once()
        with self.assertRaises(ConflitoRedacao):
            analisar(self.repo, atual.id, 10, repetir=True)

    @patch("apps.redacao.gemini.requests.post")
    def test_limite_remoto_respeita_espera(self, post):
        post.return_value = self.resposta_http(status=429)
        with self.assertRaises(FalhaAnalise) as erro:
            analisar(self.repo, self.redacao.id, 10)
        self.assertEqual(erro.exception.espera, 120)

    @override_settings(ESSAY_AI_ENABLED=False)
    @patch("apps.redacao.gemini.requests.post")
    def test_desativado_nao_consume_tentativa(self, post):
        with self.assertRaises(FalhaAnalise):
            analisar(self.repo, self.redacao.id, 10)
        self.assertEqual(self.repo.obter_resposta(self.redacao.id, 10).analysis_attempts, 0)
        post.assert_not_called()

    @patch("apps.redacao.gemini.requests.post")
    def test_resposta_invalida_ou_recusa(self, post):
        for dados in ({"candidates": []}, {"candidates": [{"finishReason": "MAX_TOKENS"}]}):
            post.return_value = self.resposta_http(payload=dados)
            with self.assertRaises(FalhaAnalise):
                ClienteGemini().avaliar("Tema", "Texto")
        self.avaliacao["criteria"][0]["score"] = True
        post.return_value = self.resposta_http()
        with self.assertRaises(FalhaAnalise):
            ClienteGemini().avaliar("Tema", "Texto")

    @patch("apps.redacao.gemini.requests.post")
    def test_recupera_interrupcao_e_limita_tentativas(self, post):
        atual = self.repo.salvar_resposta(replace(
            self.redacao, status=EstadoRedacao.EM_ANALISE, analysis_attempts=2,
            analysis_started_at=timezone.now() - timedelta(minutes=3),
        ), self.redacao.version)
        post.return_value = self.resposta_http(status=500)
        with self.assertRaises(FalhaAnalise):
            analisar(self.repo, atual.id, 10, repetir=True)
        atual = self.repo.obter_resposta(atual.id, 10)
        self.assertEqual(atual.analysis_attempts, 3)
        with self.assertRaises(ConflitoRedacao):
            analisar(self.repo, atual.id, 10, repetir=True)
        post.assert_called_once()

    @patch("apps.redacao.gemini.requests.post")
    def test_analise_em_andamento_nao_duplica(self, post):
        atual = self.repo.salvar_resposta(replace(
            self.redacao, status=EstadoRedacao.EM_ANALISE, analysis_started_at=timezone.now(),
        ), self.redacao.version)
        with self.assertRaises(ConflitoRedacao):
            analisar(self.repo, atual.id, 10)
        post.assert_not_called()

    @patch("apps.redacao.views.obter_repositorio_redacao")
    @patch("apps.redacao.gemini.requests.post")
    def test_rotas_autoria_e_validacao(self, post, obter_repo):
        obter_repo.return_value = self.repo
        post.return_value = self.resposta_http()
        cliente = APIClient()
        cliente.force_authenticate(SimpleNamespace(id=20, is_authenticated=True))
        rota = f"/api/v1/essays/{self.redacao.id}/analyze/"
        self.assertEqual(cliente.post(rota, {}, format="json").status_code, 404)
        cliente.force_authenticate(SimpleNamespace(id=10, is_authenticated=True))
        self.assertEqual(cliente.post(rota, {"points": 100}, format="json").status_code, 400)
        self.assertEqual(cliente.post(rota, {}, format="json").status_code, 200)
        post.assert_called_once()

    @patch("apps.redacao.gemini.requests.post")
    def test_limite_por_usuario(self, post):
        from apps.redacao.processamento import limitar

        for _ in range(5):
            limitar(10)
        with self.assertRaises(FalhaAnalise) as erro:
            analisar(self.repo, self.redacao.id, 10)
        self.assertEqual(erro.exception.codigo, "USER_RATE_LIMIT")
        post.assert_not_called()

    @patch("apps.redacao.gemini.requests.post")
    def test_modelos_atuais_usam_parametros_compativeis_e_registram_modelo(self, post):
        for modelo in ("gemini-3.8-flash", "gemini-3.5-flash-lite"):
            with self.subTest(modelo=modelo), override_settings(ESSAY_AI_MODEL=modelo):
                _solicitacoes.clear()
                servico = ServicoRedacao(self.repo)
                inicial = servico.criar(10)
                enviada, _ = servico.enviar(inicial.id, 10, "Texto ficticio. " * 30, inicial.version)
                post.reset_mock()
                post.return_value = self.resposta_http()
                resultado = analisar(self.repo, enviada.id, 10)
                self.assertEqual(resultado.ai_model, modelo)
                self.assertIn('/models/' + modelo + ':generateContent', post.call_args.args[0])
                config = post.call_args.kwargs["json"]["generationConfig"]
                self.assertEqual(config["thinkingConfig"], {"thinkingLevel": "LOW"})
                self.assertNotIn("temperature", config)
                self.assertNotIn("thinkingBudget", config["thinkingConfig"])

    @patch("apps.redacao.gemini.requests.post")
    def test_erros_do_provedor_possuem_codigos_especificos(self, post):
        for http, codigo in ((400, "AI_REQUEST_REJECTED"), (401, "AI_ACCESS_DENIED"),
                             (403, "AI_ACCESS_DENIED"), (404, "AI_MODEL_UNAVAILABLE")):
            with self.subTest(http=http):
                post.return_value = self.resposta_http(status=http)
                from apps.redacao.gemini import ClienteGemini
                with self.assertRaises(FalhaAnalise) as erro:
                    ClienteGemini().avaliar("Tema ficticio", "Texto ficticio")
                self.assertEqual(erro.exception.codigo, codigo)

    @override_settings(ESSAY_AI_MODEL="gemini-2.5-flash")
    @patch("apps.redacao.gemini.requests.post")
    def test_modelo_antigo_nao_e_usado_como_fallback(self, post):
        with self.assertRaises(FalhaAnalise):
            analisar(self.repo, self.redacao.id, 10)
        post.assert_not_called()

    @patch("apps.redacao.gemini.requests.post")
    def test_fuga_total_preserva_texto_e_zera_credito_na_conclusao(self, post):
        texto = (
            "O acesso aos livros amplia o conhecimento e desenvolve a escrita. "
            "O custo das obras impede que muitas familias mantenham o habito da leitura. "
            "As escolas podem oferecer livros digitais gratuitos e rodas de leitura. "
            "Projetos educacionais devem incentivar estudantes a conhecer diferentes autores. "
            "Assim, a distribuicao gratuita de livros pode ampliar as oportunidades de aprendizagem."
        )
        servico = ServicoRedacao(self.repo)
        rascunho = servico.criar(10, tema_id=3)
        enviada, _ = servico.enviar(rascunho.id, 10, texto, rascunho.version)
        self.avaliacao["topic_adherence"] = "OFF_TOPIC"
        self.avaliacao["topic_feedback"] = "O texto discute acesso a leitura, sem desenvolver o convivio em espacos urbanos."
        post.return_value = self.resposta_http()
        resultado = analisar(self.repo, enviada.id, 10)
        self.assertEqual(resultado.estimated_score, 0)
        self.assertEqual(resultado.points, 0)
        self.assertEqual(self.repo.total_pontos(10), 0)
        self.assertEqual(resultado.text, texto)
        self.assertEqual(resultado.prompt_version, "redacao-v3")
        self.assertTrue(all(c["score"] == 0 for c in resultado.feedback["criteria"]))
        post.assert_called_once()
