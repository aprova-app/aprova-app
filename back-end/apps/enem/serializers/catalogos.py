from __future__ import annotations

from rest_framework import serializers

from apps.enem.models import Disciplina, Edicao, Exame, Idioma, NivelDificuldade


class ExamSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="cd_exame")
    name = serializers.CharField(source="ds_exame")

    class Meta:
        model = Exame
        fields = ["id", "name"]


class EditionSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="cd_edicao")
    name = serializers.CharField(source="nr_ano_aplicacao")

    class Meta:
        model = Edicao
        fields = ["id", "name"]


class SubjectSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="cd_disciplina")
    name = serializers.CharField(source="ds_disciplina")

    class Meta:
        model = Disciplina
        fields = ["id", "name"]


class LanguageSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="cd_idioma")
    name = serializers.CharField(source="ds_idioma")

    class Meta:
        model = Idioma
        fields = ["id", "name"]


class DifficultyLevelSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="cd_nivel")
    name = serializers.CharField(source="ds_nivel")

    class Meta:
        model = NivelDificuldade
        fields = ["id", "name"]


class SubjectQuestionCountSerializer(serializers.Serializer):
    subject_id = serializers.IntegerField(min_value=1)
    question_count = serializers.IntegerField(min_value=1, max_value=180)


class MockExamCreateSerializer(serializers.Serializer):
    include_essay = serializers.BooleanField(required=False)
    exam_id = serializers.IntegerField(min_value=1)
    edition_id = serializers.IntegerField(min_value=1)
    subject_id = serializers.IntegerField(min_value=1, required=False)
    subject_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        allow_empty=False,
        required=False,
    )
    subject_question_counts = SubjectQuestionCountSerializer(
        many=True,
        allow_empty=False,
        required=False,
    )
    language_id = serializers.IntegerField(min_value=1)
    difficulty_level_id = serializers.IntegerField(min_value=1)
    question_count = serializers.IntegerField(min_value=1, max_value=180, required=False)
    user_id = serializers.IntegerField(min_value=1, required=False)

    def validate(self, data):
        subject_id = data.pop("subject_id", None)
        subject_ids = data.get("subject_ids")
        subject_question_counts = data.get("subject_question_counts")

        if subject_question_counts:
            if subject_id is not None or subject_ids:
                raise serializers.ValidationError(
                    {
                        "subject_question_counts":
                        "Informe as quantidades por materia ou os ids das materias, nao os dois formatos."
                    }
                )

            selected_subject_ids = [
                item["subject_id"] for item in subject_question_counts
            ]
            if len(selected_subject_ids) != len(set(selected_subject_ids)):
                raise serializers.ValidationError(
                    {"subject_question_counts": "Cada materia deve ser informada uma unica vez."}
                )

            total = sum(item["question_count"] for item in subject_question_counts)
            if total > 180:
                raise serializers.ValidationError(
                    {"subject_question_counts": "O total de questoes nao pode ser maior que 180."}
                )
            if "question_count" in data and data["question_count"] != total:
                raise serializers.ValidationError(
                    {"question_count": "A quantidade total deve ser igual a soma das materias."}
                )

            data["subject_ids"] = selected_subject_ids
            data["question_count"] = total
            return data

        if subject_id is None and not subject_ids:
            raise serializers.ValidationError(
                {"subject_ids": "Informe subject_id ou subject_ids."}
            )
        if subject_id is not None and subject_ids:
            raise serializers.ValidationError(
                {"subject_ids": "Informe apenas subject_id ou subject_ids."}
            )

        if "question_count" not in data:
            raise serializers.ValidationError(
                {"question_count": "Informe a quantidade total de questoes."}
            )

        data["subject_ids"] = list(dict.fromkeys(subject_ids or [subject_id]))
        if data["question_count"] < len(data["subject_ids"]):
            raise serializers.ValidationError(
                {
                    "question_count":
                    "A quantidade deve permitir ao menos uma questao por disciplina."
                }
            )
        return data


class MockExamResponseSerializer(serializers.Serializer):
    id = serializers.IntegerField(allow_null=True)
    number = serializers.IntegerField(required=False)
    retake_number = serializers.IntegerField(required=False, allow_null=True)
    question_count = serializers.IntegerField()
    status = serializers.CharField()
    detail = serializers.CharField(required=False)


class MockExamAnswerSerializer(serializers.Serializer):
    question_id = serializers.IntegerField(min_value=1)
    alternative_id = serializers.IntegerField(min_value=1)


class MockExamSubmitSerializer(serializers.Serializer):
    essay = serializers.DictField(required=False)
    answers = MockExamAnswerSerializer(many=True, allow_empty=False)

    def validate_answers(self, answers):
        question_ids = [answer["question_id"] for answer in answers]
        if len(question_ids) != len(set(question_ids)):
            raise serializers.ValidationError(
                "Cada questao deve possuir somente uma resposta."
            )
        return answers
