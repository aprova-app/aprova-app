from collections.abc import Mapping

from rest_framework import serializers

from .contratos import EnvioRedacaoSerializer, TextoRedacaoSerializer


class EntradaEstritaMixin:
    def to_internal_value(self, data):
        if isinstance(data, Mapping):
            extras = set(data) - set(self.fields)
            if extras:
                raise serializers.ValidationError({campo: "Campo nao permitido." for campo in sorted(extras)})
        return super().to_internal_value(data)


class CriarRedacaoSerializer(EntradaEstritaMixin, serializers.Serializer):
    topic_id = serializers.IntegerField(min_value=1, required=False)


class SalvarRedacaoSerializer(EntradaEstritaMixin, TextoRedacaoSerializer):
    version = serializers.IntegerField(min_value=1)


class SubmeterRedacaoSerializer(EntradaEstritaMixin, EnvioRedacaoSerializer):
    version = serializers.IntegerField(min_value=1)


class RefazerRedacaoSerializer(EntradaEstritaMixin, serializers.Serializer):
    pass


class TemaSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    exam_id = serializers.IntegerField()
    theme = serializers.CharField()
    year = serializers.IntegerField()
    application_type = serializers.CharField()
    source_url = serializers.CharField(allow_null=True)
    is_mock = serializers.BooleanField()


class RespostaSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    topic_id = serializers.IntegerField()
    mock_exam_id = serializers.IntegerField(allow_null=True)
    previous_attempt_id = serializers.IntegerField(allow_null=True)
    text = serializers.CharField(allow_blank=True)
    status = serializers.CharField()
    version = serializers.IntegerField()
    created_at = serializers.DateTimeField()
    updated_at = serializers.DateTimeField()
    submitted_at = serializers.DateTimeField(allow_null=True)
    evaluated_at = serializers.DateTimeField(allow_null=True)
    credited_at = serializers.DateTimeField(allow_null=True)
    ai_model = serializers.CharField(allow_null=True)
    prompt_version = serializers.CharField(allow_null=True)
    estimated_score = serializers.IntegerField(allow_null=True)
    points = serializers.IntegerField(allow_null=True)
    feedback = serializers.JSONField(allow_null=True)
    analysis_attempts = serializers.IntegerField()
    analysis_started_at = serializers.DateTimeField(allow_null=True)
    next_retry_at = serializers.DateTimeField(allow_null=True)
    last_error_code = serializers.CharField(allow_null=True)


def detalhe_resposta(repo, resposta):
    return {
        **RespostaSerializer(resposta).data,
        "topic": TemaSerializer(repo.obter_tema(resposta.topic_id)).data,
        "storage_mode": "mock",
    }


def resumo_resposta(dados):
    return {campo: valor for campo, valor in dados.items() if campo not in ("text", "feedback")}
