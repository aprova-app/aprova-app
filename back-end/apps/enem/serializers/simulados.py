from __future__ import annotations

from rest_framework import serializers

DISCIPLINAS_PERMITIDAS = {
    "linguagens": "linguagens",
    "linguagens, códigos e suas tecnologias": "linguagens",
    "matemática": "matematica",
    "matematica": "matematica",
    "matemática e suas tecnologias": "matematica",
    "ciencias-humanas": "ciencias-humanas",
    "ciências humanas": "ciencias-humanas",
    "ciencias humanas": "ciencias-humanas",
    "ciências humanas e suas tecnologias": "ciencias-humanas",
    "ciencias-humanas-e-suas-tecnologias": "ciencias-humanas",
    "ciencias-natureza": "ciencias-natureza",
    "ciências da natureza": "ciencias-natureza",
    "ciencias da natureza": "ciencias-natureza",
    "ciências da natureza e suas tecnologias": "ciencias-natureza",
    "ciencias-da-natureza-e-suas-tecnologias": "ciencias-natureza",
}


class SimuladoRequestSerializer(serializers.Serializer):
    ano = serializers.IntegerField(
        min_value=2009,
        max_value=2100,
        required=False,
        allow_null=True,
    )
    disciplina = serializers.CharField(max_length=80)
    tema = serializers.CharField(max_length=160, required=False, allow_blank=True)
    quantidade = serializers.IntegerField(min_value=1, max_value=180, default=10)

    def validate_disciplina(self, value: str) -> str:
        normalizada = value.strip().lower()
        if normalizada not in DISCIPLINAS_PERMITIDAS:
            raise serializers.ValidationError(
                "Disciplina inválida. Use Linguagens, Matemática, Ciências Humanas ou Ciências da Natureza."
            )
        return DISCIPLINAS_PERMITIDAS[normalizada]

    def validate_tema(self, value: str) -> str:
        return value.strip()


class AlternativaSerializer(serializers.Serializer):
    letra = serializers.CharField()
    texto = serializers.CharField(allow_blank=True, allow_null=True)
    correta = serializers.BooleanField(required=False)


class QuestaoSerializer(serializers.Serializer):
    id = serializers.CharField()
    titulo = serializers.CharField()
    enunciado = serializers.CharField(allow_blank=True, allow_null=True)
    ano = serializers.IntegerField()
    disciplina = serializers.CharField()
    alternativas = AlternativaSerializer(many=True)


class SimuladoResponseSerializer(serializers.Serializer):
    simulado_id = serializers.IntegerField()
    quantidade = serializers.IntegerField()
    questoes = QuestaoSerializer(many=True)
