from dataclasses import replace

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase, override_settings

from apps.redacao.contratos import EstadoRedacao
from apps.redacao.repositorio import (
    ConflitoDeVersao, RegistroNaoEncontrado, RepositorioRedacaoMemoria,
    TEMAS_MOCK, _repositorio_mock, obter_repositorio_redacao,
)


class RepositorioRedacaoTest(SimpleTestCase):
    def setUp(self):
        self.repo = RepositorioRedacaoMemoria()
        self.addCleanup(_repositorio_mock.cache_clear)

    def test_temas_sao_ficticios_e_nao_dependem_do_banco(self):
        temas = self.repo.listar_temas()
        self.assertEqual(len(temas), 3)
        self.assertTrue(all(t.is_mock and t.source_url is None for t in temas))

    def test_tema_ausente_ou_inativo_nao_e_retornado(self):
        repo = RepositorioRedacaoMemoria([replace(TEMAS_MOCK[0], active=False)])
        self.assertEqual(repo.listar_temas(), [])
        for tema_id in (1, 999):
            with self.assertRaises(RegistroNaoEncontrado):
                repo.obter_tema(tema_id)

    def test_cria_redacao_avulsa_sem_nota(self):
        resposta = self.repo.criar_resposta(10, 1)
        self.assertEqual(resposta.status, EstadoRedacao.RASCUNHO)
        self.assertEqual(resposta.text, "")
        self.assertIsNone(resposta.mock_exam_id)
        self.assertIsNone(resposta.estimated_score)
        self.assertIsNone(resposta.points)

    def test_cria_uma_redacao_por_simulado(self):
        resposta = self.repo.criar_resposta(10, 1, simulado_id=20)
        self.assertEqual(resposta.mock_exam_id, 20)
        with self.assertRaises(ValueError):
            self.repo.criar_resposta(10, 1, simulado_id=20)

    def test_nao_consulta_respostas_de_outro_usuario(self):
        resposta = self.repo.criar_resposta(10, 1)
        self.assertEqual(self.repo.listar_respostas(11), [])
        with self.assertRaises(RegistroNaoEncontrado):
            self.repo.obter_resposta(resposta.id, 11)

    def test_salva_e_recupera_uma_copia(self):
        resposta = self.repo.criar_resposta(10, 1)
        salva = self.repo.salvar_resposta(replace(resposta, text="Rascunho de teste"), resposta.version)
        self.assertEqual(salva.version, 2)
        self.assertEqual(self.repo.obter_resposta(resposta.id, 10).text, "Rascunho de teste")
        self.assertNotIn("Rascunho de teste", repr(salva))

    def test_nao_sobrescreve_atualizacao_mais_recente(self):
        resposta = self.repo.criar_resposta(10, 1)
        self.repo.salvar_resposta(replace(resposta, text="Primeira alteracao"), 1)
        with self.assertRaises(ConflitoDeVersao):
            self.repo.salvar_resposta(replace(resposta, text="Alteracao antiga"), 1)
        self.assertEqual(self.repo.obter_resposta(resposta.id, 10).text, "Primeira alteracao")

    def test_feedback_nao_pode_ser_alterado_por_referencia(self):
        resposta = self.repo.criar_resposta(10, 1)
        salva = self.repo.salvar_resposta(replace(resposta, feedback={"summary": "Original"}), 1)
        salva.feedback["summary"] = "Alterado fora do repositorio"
        self.assertEqual(self.repo.obter_resposta(resposta.id, 10).feedback["summary"], "Original")

    def test_refazer_cria_registro_separado_sem_copiar_texto(self):
        original = self.repo.criar_resposta(10, 1)
        self.repo.salvar_resposta(replace(original, text="Texto anterior"), 1)
        nova = self.repo.criar_resposta(10, 1, tentativa_anterior_id=original.id)
        self.assertNotEqual(original.id, nova.id)
        self.assertEqual(nova.text, "")
        self.assertEqual(nova.previous_attempt_id, original.id)
        self.assertEqual(len(self.repo.listar_respostas(10)), 2)

    def test_refazer_nao_vincula_outro_autor_ou_tema(self):
        original = self.repo.criar_resposta(10, 1)
        with self.assertRaises(RegistroNaoEncontrado):
            self.repo.criar_resposta(11, 1, tentativa_anterior_id=original.id)
        with self.assertRaises(ValueError):
            self.repo.criar_resposta(10, 2, tentativa_anterior_id=original.id)

    def test_nao_altera_vinculos_existentes(self):
        resposta = self.repo.criar_resposta(10, 1)
        with self.assertRaises(ValueError):
            self.repo.salvar_resposta(replace(resposta, topic_id=2), 1)

    def test_instancias_nao_compartilham_dados(self):
        self.repo.criar_resposta(10, 1)
        self.assertEqual(RepositorioRedacaoMemoria().listar_respostas(10), [])

    @override_settings(DEBUG=True, ESSAY_REPOSITORY_MODE="mock")
    def test_ativacao_explicita_reutiliza_mesma_instancia_no_processo(self):
        self.assertIs(obter_repositorio_redacao(), obter_repositorio_redacao())

    @override_settings(DEBUG=True, ESSAY_REPOSITORY_MODE="disabled")
    def test_mock_desativado_por_padrao(self):
        with self.assertRaises(ImproperlyConfigured):
            obter_repositorio_redacao()

    @override_settings(DEBUG=False, ESSAY_REPOSITORY_MODE="mock")
    def test_mock_bloqueado_em_producao(self):
        with self.assertRaises(ImproperlyConfigured):
            obter_repositorio_redacao()
