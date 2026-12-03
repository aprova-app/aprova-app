import json
import random

from django.conf import settings
from django.db import connection, transaction
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .catalogos import _query
from apps.enem.services.questoes_elegiveis import QUESTOES_COMPLETAS_SQL
from apps.enem.services.desempenho import desempenho
from apps.redacao.resultados import pontos_redacao
from apps.redacao.serializers import resumo_resposta
from apps.redacao.simulados import dados_associada


def pontuacao(acertos, dificuldade):
    valores = getattr(settings, "SIMULADO_PONTOS_POR_ACERTO", {1: 10, 2: 20, 3: 30})
    return acertos * valores.get(int(dificuldade or 2), 20)


def materias():
    return _query("""SELECT row_number() OVER (ORDER BY ds_diciplina) AS id,
                     ds_diciplina AS name FROM t_disciplina ORDER BY ds_diciplina""")


class PracticeRecommendationAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        dados = desempenho(request.user.id)
        recomendado = next((item for item in dados if item["incorrect_answers"] > 0), None)
        pontos = _query("SELECT coalesce(sum(nr_pontos), 0) AS total FROM t_resultado_simulado WHERE cd_usuario = %s", [request.user.id])[0]["total"]
        pontos_redacoes = pontos_redacao(request.user.id)
        return Response({"recommended_subject": recomendado, "subjects": dados,
                         "total_points": pontos + pontos_redacoes,
                         "objective_points": pontos, "essay_points": pontos_redacoes})


class PracticeRequestSerializer(serializers.Serializer):
    mode = serializers.ChoiceField(choices=["recommended", "random"])
    question_count = serializers.IntegerField(min_value=1, max_value=180)


class PracticeCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = PracticeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        filtros = serializer.validated_data
        materia_id = None
        if filtros["mode"] == "recommended":
            materia = next((item for item in desempenho(request.user.id) if item["incorrect_answers"] > 0), None)
            if materia is None:
                return Response({"detail": "Ainda nao ha uma materia recomendada. Use a pratica aleatoria."}, status=400)
            materia_id = materia["subject_id"]

        # Exclui questoes sem alternativas completas ou com gabarito inconsistente.
        questoes = _query(
            """SELECT q.cd_questao, q.cd_disciplina FROM t_questao q
               WHERE (%s::bigint IS NULL OR q.cd_disciplina = %s)
               """ + QUESTOES_COMPLETAS_SQL, [materia_id, materia_id]
        )
        quantidade = filtros["question_count"]
        if len(questoes) < quantidade:
            return Response({"detail": "Nao existem questoes suficientes para esta pratica.", "available_questions": len(questoes)}, status=422)
        selecionadas = random.sample(questoes, quantidade)
        parametros = {**filtros, "kind": "PRACTICE", "subject_ids": sorted({q["cd_disciplina"] for q in selecionadas})}
        with transaction.atomic():
            with connection.cursor() as cursor:
                cursor.execute("INSERT INTO t_simulado (id_usuario, js_parametros) VALUES (%s, %s::jsonb) RETURNING cd_simulado", [request.user.id, json.dumps(parametros)])
                simulado_id = cursor.fetchone()[0]
                cursor.executemany("INSERT INTO t_simulado_questao (cd_simulado, cd_questao, nr_ordem) VALUES (%s, %s, %s)", [(simulado_id, q["cd_questao"], i) for i, q in enumerate(selecionadas, 1)])
        from apps.enem.services.numeracao import identificacao_simulado
        return Response({"id": simulado_id, **identificacao_simulado(simulado_id, request.user.id), "question_count": quantidade, "status": "CREATED"}, status=status.HTTP_201_CREATED)


class MockExamHistoryAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        pagina = serializers.IntegerField(min_value=1)
        numero = pagina.run_validation(request.query_params.get("page", 1))
        total = _query("SELECT count(*) AS total FROM t_simulado WHERE id_usuario = %s AND st_ativo", [request.user.id])[0]["total"]
        from apps.enem.services.numeracao import NUMERACAO_SQL
        resultados = _query(
            f"""WITH numerados AS ({NUMERACAO_SQL})
               SELECT s.cd_simulado AS id, n.number, anterior.number AS retake_number,
                      s.js_parametros AS parameters, s.dt_cadastro AS created_at,
                      r.dt_finalizacao AS finished_at, r.nr_questoes AS total_questions,
                      r.nr_acertos AS correct_answers, r.nr_erros AS incorrect_answers,
                      r.vl_percentual AS score_percentage, r.nr_pontos AS points,
                      (SELECT count(*) FROM t_simulado_questao sq WHERE sq.cd_simulado = s.cd_simulado AND sq.st_ativo) AS question_count
               FROM t_simulado s LEFT JOIN t_resultado_simulado r ON r.cd_simulado = s.cd_simulado AND r.cd_usuario = s.id_usuario
               JOIN numerados n ON n.cd_simulado = s.cd_simulado
               LEFT JOIN numerados anterior ON anterior.cd_simulado::text = s.js_parametros ->> 'retake_of'
               WHERE s.id_usuario = %s AND s.st_ativo
               ORDER BY s.dt_cadastro DESC, s.cd_simulado DESC LIMIT 20 OFFSET %s""", [request.user.id, request.user.id, (numero - 1) * 20]
        )
        for resultado in resultados:
            resultado["status"] = "COMPLETED" if resultado["finished_at"] else "CREATED"
            redacao = dados_associada(resultado["id"], request.user.id, resultado["parameters"])
            if redacao.get("essay"):
                redacao["essay"] = resumo_resposta(redacao["essay"])
            resultado.update(redacao)
        return Response({"count": total, "page": numero, "page_size": 20, "results": resultados})
