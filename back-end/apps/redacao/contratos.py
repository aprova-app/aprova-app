from enum import StrEnum

from rest_framework import serializers


MIN_CARACTERES_ENVIO = 300
MAX_CARACTERES_TEXTO = 12000
VERSAO_AVALIACAO = "redacao-v3"
CRITERIOS = ("linguagem", "tema", "argumentacao", "coesao", "intervencao")
AVISO_ANALISE = (
    "Esta analise e automatica e simplificada. Pode conter erros e nao substitui "
    "a avaliacao de um professor nem uma correcao oficial do ENEM."
)


class EstadoRedacao(StrEnum):
    RASCUNHO = "DRAFT"
    PENDENTE = "PENDING"
    EM_ANALISE = "ANALYZING"
    CONCLUIDA = "COMPLETED"
    FALHA = "FAILED"


TRANSICOES = {
    EstadoRedacao.RASCUNHO: {EstadoRedacao.PENDENTE},
    EstadoRedacao.PENDENTE: {EstadoRedacao.EM_ANALISE},
    EstadoRedacao.EM_ANALISE: {EstadoRedacao.CONCLUIDA, EstadoRedacao.FALHA},
    EstadoRedacao.FALHA: {EstadoRedacao.PENDENTE},
    EstadoRedacao.CONCLUIDA: set(),
}


def pode_transicionar(atual, destino):
    return destino in TRANSICOES.get(atual, set())


def pontos_por_nota(nota):
    if type(nota) is not int or not 0 <= nota <= 1000:
        raise ValueError("A nota estimada deve ser um inteiro entre 0 e 1000.")
    return nota // 10


class TextoRedacaoSerializer(serializers.Serializer):
    text = serializers.CharField(allow_blank=True)

    def validate_text(self, texto):
        texto = texto.replace("\r\n", "\n").replace("\r", "\n")
        if len(texto) > MAX_CARACTERES_TEXTO:
            raise serializers.ValidationError("O texto nao pode ultrapassar 12000 caracteres.")
        return texto


class EnvioRedacaoSerializer(TextoRedacaoSerializer):
    ai_processing_consent = serializers.BooleanField()

    def validate_text(self, texto):
        texto = super().validate_text(texto)
        if len(texto) < MIN_CARACTERES_ENVIO:
            raise serializers.ValidationError("Escreva pelo menos 300 caracteres antes de enviar.")
        return texto

    def validate_ai_processing_consent(self, consentimento):
        if not consentimento:
            raise serializers.ValidationError("Confirme o envio do texto ao servico externo de IA.")
        return consentimento


class NotaCriterioField(serializers.IntegerField):
    def to_internal_value(self, data):
        if type(data) is not int:
            raise serializers.ValidationError("A nota do criterio deve ser um numero inteiro.")
        return super().to_internal_value(data)


class TextoAvaliacaoField(serializers.CharField):
    def to_internal_value(self, data):
        if not isinstance(data, str):
            raise serializers.ValidationError("O comentario deve ser um texto.")
        return super().to_internal_value(data)


class CriterioAvaliacaoSerializer(serializers.Serializer):
    criterion = serializers.ChoiceField(choices=CRITERIOS)
    score = NotaCriterioField(min_value=0, max_value=200)
    feedback = TextoAvaliacaoField(max_length=1500)


class AvaliacaoRedacaoSerializer(serializers.Serializer):
    topic_adherence = serializers.ChoiceField(choices=("ON_TOPIC", "PARTIAL", "OFF_TOPIC"))
    topic_feedback = TextoAvaliacaoField(max_length=1500)
    summary = TextoAvaliacaoField(max_length=2000)
    criteria = CriterioAvaliacaoSerializer(many=True, min_length=5, max_length=5)
    strengths = serializers.ListField(child=TextoAvaliacaoField(max_length=500), max_length=5)
    suggestions = serializers.ListField(child=TextoAvaliacaoField(max_length=500), min_length=1, max_length=5)

    def validate_criteria(self, criterios):
        if {item["criterion"] for item in criterios} != set(CRITERIOS):
            raise serializers.ValidationError("Informe cada um dos cinco criterios uma unica vez.")
        return criterios

    def validate(self, dados):
        # O backend calcula o total e os pontos, sem aceitar esses valores da IA.
        if dados["topic_adherence"] == "OFF_TOPIC":
            dados["criteria"] = [{**item, "score": 0} for item in dados["criteria"]]
        nota = sum(item["score"] for item in dados["criteria"])
        return {**dados, "estimated_score": nota, "points": pontos_por_nota(nota)}
