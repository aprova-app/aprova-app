from copy import deepcopy

from django.test import SimpleTestCase

from apps.redacao.contratos import (
    CRITERIOS, AvaliacaoRedacaoSerializer, EnvioRedacaoSerializer,
    EstadoRedacao, TextoRedacaoSerializer, pode_transicionar, pontos_por_nota,
)


class ContratosRedacaoTest(SimpleTestCase):
    def avaliacao(self):
        return {
            "topic_adherence": "ON_TOPIC",
            "topic_feedback": "O texto aborda o tema proposto.",
            "summary": "Analise simplificada do texto.",
            "criteria": [{"criterion": nome, "score": 170, "feedback": "Justificativa."} for nome in CRITERIOS],
            "strengths": ["Ideias organizadas."],
            "suggestions": ["Desenvolver os exemplos."],
        }

    def test_pontuacao_arredonda_para_baixo(self):
        for nota, pontos in [(0, 0), (9, 0), (100, 10), (685, 68), (850, 85), (1000, 100)]:
            with self.subTest(nota=nota):
                self.assertEqual(pontos_por_nota(nota), pontos)

    def test_recusa_notas_invalidas(self):
        for nota in [-1, 1001, 500.5, True, "500", None]:
            with self.subTest(nota=nota), self.assertRaises(ValueError):
                pontos_por_nota(nota)

    def test_rascunho_aceita_vazio(self):
        self.assertTrue(TextoRedacaoSerializer(data={"text": ""}).is_valid())

    def test_texto_tem_limite(self):
        self.assertTrue(TextoRedacaoSerializer(data={"text": "a" * 12000}).is_valid())
        self.assertFalse(TextoRedacaoSerializer(data={"text": "a" * 12001}).is_valid())

    def test_envio_exige_tamanho_minimo(self):
        for tamanho, valido in [(0, False), (299, False), (300, True), (12000, True), (12001, False)]:
            with self.subTest(tamanho=tamanho):
                serializer = EnvioRedacaoSerializer(data={"text": "a" * tamanho, "ai_processing_consent": True})
                self.assertEqual(serializer.is_valid(), valido)

    def test_envio_exige_consentimento_explicito(self):
        for dados in [{"text": "a" * 300}, {"text": "a" * 300, "ai_processing_consent": False}]:
            self.assertFalse(EnvioRedacaoSerializer(data=dados).is_valid())

    def test_normaliza_espacos_externos_e_quebras_de_linha(self):
        serializer = TextoRedacaoSerializer(data={"text": "  Inicio\r\nMeio\rFim  "})
        self.assertTrue(serializer.is_valid())
        self.assertEqual(serializer.validated_data["text"], "Inicio\nMeio\nFim")

    def test_limite_e_verificado_apos_normalizar_quebras_de_linha(self):
        texto = "a\r\n" * 5999 + "aa"
        serializer = TextoRedacaoSerializer(data={"text": texto})
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(len(serializer.validated_data["text"]), 12000)
        self.assertFalse(TextoRedacaoSerializer(data={"text": texto + "a"}).is_valid())

    def test_caracteres_unicode_usam_o_mesmo_limite(self):
        self.assertTrue(TextoRedacaoSerializer(data={"text": "😀" * 12000}).is_valid())
        self.assertFalse(TextoRedacaoSerializer(data={"text": "😀" * 12001}).is_valid())

    def test_calcula_total_por_criterio_e_ignora_pontos_recebidos(self):
        dados = {**self.avaliacao(), "estimated_score": 1000, "points": 999}
        serializer = AvaliacaoRedacaoSerializer(data=dados)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["estimated_score"], 850)
        self.assertEqual(serializer.validated_data["points"], 85)

    def test_fuga_total_zera_mesmo_com_notas_positivas(self):
        dados = {**self.avaliacao(), "topic_adherence": "OFF_TOPIC", "topic_feedback": "O texto trata de outro assunto."}
        serializer = AvaliacaoRedacaoSerializer(data=dados)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["estimated_score"], 0)
        self.assertEqual(serializer.validated_data["points"], 0)
        self.assertTrue(all(item["score"] == 0 for item in serializer.validated_data["criteria"]))

    def test_abordagem_parcial_nao_zera_automaticamente(self):
        dados = {**self.avaliacao(), "topic_adherence": "PARTIAL"}
        serializer = AvaliacaoRedacaoSerializer(data=dados)
        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["estimated_score"], 850)

    def test_exige_classificacao_e_justificativa_do_tema(self):
        for campo in ("topic_adherence", "topic_feedback"):
            dados = self.avaliacao()
            dados.pop(campo)
            self.assertFalse(AvaliacaoRedacaoSerializer(data=dados).is_valid())
        dados = {**self.avaliacao(), "topic_feedback": " "}
        self.assertFalse(AvaliacaoRedacaoSerializer(data=dados).is_valid())

    def test_recusa_criterio_duplicado_ausente_ou_desconhecido(self):
        original = self.avaliacao()
        for tipo in ["duplicado", "ausente", "desconhecido"]:
            dados = deepcopy(original)
            if tipo == "duplicado":
                dados["criteria"][0]["criterion"] = CRITERIOS[1]
            elif tipo == "ausente":
                dados["criteria"].pop()
            else:
                dados["criteria"][0]["criterion"] = "outro"
            with self.subTest(tipo=tipo):
                self.assertFalse(AvaliacaoRedacaoSerializer(data=dados).is_valid())

    def test_recusa_nota_fora_do_intervalo_por_criterio(self):
        for nota in [-1, 201, 1.5]:
            dados = self.avaliacao()
            dados["criteria"][0]["score"] = nota
            self.assertFalse(AvaliacaoRedacaoSerializer(data=dados).is_valid())

    def test_recusa_avaliacao_sem_feedback(self):
        dados = self.avaliacao()
        dados["criteria"][0]["feedback"] = " "
        self.assertFalse(AvaliacaoRedacaoSerializer(data=dados).is_valid())

    def test_estados_nao_permitem_reabrir_concluida(self):
        self.assertTrue(pode_transicionar(EstadoRedacao.RASCUNHO, EstadoRedacao.PENDENTE))
        self.assertTrue(pode_transicionar(EstadoRedacao.FALHA, EstadoRedacao.PENDENTE))
        self.assertFalse(pode_transicionar(EstadoRedacao.CONCLUIDA, EstadoRedacao.RASCUNHO))
        self.assertFalse(pode_transicionar(EstadoRedacao.RASCUNHO, EstadoRedacao.CONCLUIDA))
        self.assertFalse(pode_transicionar("INVALIDO", EstadoRedacao.PENDENTE))
