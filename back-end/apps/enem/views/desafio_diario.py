from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.enem.services.desafio_diario import (
    QuestoesInsuficientesError, consultar_desafio, obter_ou_criar_desafio,
)


class DailyChallengeAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(consultar_desafio(request.user.id))

    def post(self, request):
        try:
            simulado_id, criado = obter_ou_criar_desafio(request.user.id)
        except QuestoesInsuficientesError as erro:
            return Response({"detail": str(erro)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        return Response(
            consultar_desafio(request.user.id, simulado_id),
            status=status.HTTP_201_CREATED if criado else status.HTTP_200_OK,
        )
