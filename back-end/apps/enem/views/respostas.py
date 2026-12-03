from django.db import connection, transaction
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .catalogos import _query


class AnswerSaveSerializer(serializers.Serializer):
    alternative_id = serializers.IntegerField(min_value=1)


class MockExamAnswerAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def put(self, request, mock_exam_id, question_id):
        serializer = AnswerSaveSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        alternativa_id = serializer.validated_data["alternative_id"]
        with transaction.atomic():
            simulados = _query(
                "SELECT id_usuario FROM t_simulado WHERE cd_simulado = %s AND st_ativo FOR UPDATE",
                [mock_exam_id],
            )
            if not simulados:
                return Response({"detail": "Simulado nao encontrado."}, status=404)
            if simulados[0]["id_usuario"] != request.user.id:
                return Response({"detail": "Acesso negado."}, status=403)
            if _query("SELECT 1 FROM t_resultado_simulado WHERE cd_simulado = %s", [mock_exam_id]):
                return Response({"detail": "Este simulado ja foi finalizado."}, status=409)
            if not _query(
                "SELECT 1 FROM t_simulado_questao sq JOIN t_alternativa a ON a.cd_questao = sq.cd_questao "
                "WHERE sq.cd_simulado = %s AND sq.cd_questao = %s AND sq.st_ativo AND a.cd_alternativa = %s",
                [mock_exam_id, question_id, alternativa_id],
            ):
                return Response({"detail": "Questao ou alternativa invalida para este simulado."}, status=400)
            with connection.cursor() as cursor:
                # O acerto so e calculado na finalizacao; respostas parciais nao dao pontos.
                cursor.execute(
                    """INSERT INTO t_resposta (cd_usuario, cd_simulado, cd_questao, cd_alternativa, in_acertou)
                       VALUES (%s, %s, %s, %s, FALSE)
                       ON CONFLICT (cd_usuario, cd_simulado, cd_questao)
                       DO UPDATE SET cd_alternativa = EXCLUDED.cd_alternativa, dt_resposta = CURRENT_TIMESTAMP""",
                    [request.user.id, mock_exam_id, question_id, alternativa_id],
                )
        return Response({"question_id": question_id, "alternative_id": alternativa_id})
