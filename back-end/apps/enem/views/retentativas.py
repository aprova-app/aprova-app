import json

from django.db import connection, transaction
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.enem.services.questoes_elegiveis import QUESTOES_COMPLETAS_SQL
from apps.enem.services.numeracao import identificacao_simulado
from .catalogos import _query


class MockExamRetakeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, mock_exam_id):
        with transaction.atomic():
            simulados = _query(
                "SELECT id_usuario, js_parametros FROM t_simulado "
                "WHERE cd_simulado = %s AND st_ativo FOR UPDATE", [mock_exam_id],
            )
            if not simulados:
                return Response({"detail": "Simulado nao encontrado."}, status=404)
            original = simulados[0]
            if original["id_usuario"] != request.user.id:
                return Response({"detail": "Acesso negado."}, status=403)
            if not _query(
                "SELECT 1 FROM t_resultado_simulado WHERE cd_simulado = %s AND cd_usuario = %s",
                [mock_exam_id, request.user.id],
            ):
                return Response({"detail": "Finalize o simulado antes de refaze-lo."}, status=409)

            questoes = _query(
                "SELECT cd_questao, nr_ordem FROM t_simulado_questao "
                "WHERE cd_simulado = %s AND st_ativo ORDER BY nr_ordem", [mock_exam_id],
            )
            validas = _query(
                "SELECT q.cd_questao FROM t_questao q "
                "JOIN t_simulado_questao sq ON sq.cd_questao = q.cd_questao "
                "WHERE sq.cd_simulado = %s AND sq.st_ativo " + QUESTOES_COMPLETAS_SQL,
                [mock_exam_id],
            )
            if not questoes or {q["cd_questao"] for q in questoes} != {q["cd_questao"] for q in validas}:
                return Response({"detail": "Uma ou mais questoes nao estao disponiveis para refazer este simulado."}, status=422)

            parametros = {**original["js_parametros"], "retake_of": mock_exam_id}
            if parametros.get("include_essay"):
                from apps.redacao.simulados import exigir_repositorio, RedacaoSimuladoIndisponivel
                if exigir_repositorio().obter_por_simulado(mock_exam_id, request.user.id) is None:
                    raise RedacaoSimuladoIndisponivel()
            with connection.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO t_simulado (id_usuario, js_parametros) VALUES (%s, %s::jsonb) RETURNING cd_simulado",
                    [request.user.id, json.dumps(parametros)],
                )
                novo_id = cursor.fetchone()[0]
                cursor.executemany(
                    "INSERT INTO t_simulado_questao (cd_simulado, cd_questao, nr_ordem) VALUES (%s, %s, %s)",
                    [(novo_id, q["cd_questao"], q["nr_ordem"]) for q in questoes],
                )
            if parametros.get("include_essay"):
                from apps.redacao.simulados import criar_associada
                criar_associada(novo_id, request.user.id, original_id=mock_exam_id)
        return Response({"id": novo_id, **identificacao_simulado(novo_id, request.user.id), "question_count": len(questoes), "status": "CREATED", "retake_of": mock_exam_id}, status=201)
