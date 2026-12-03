from __future__ import annotations

import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.enem.serializers import (
    QuestaoSerializer,
    SimuladoRequestSerializer,
    SimuladoResponseSerializer,
)
from apps.enem.services import EnemAPIError, EnemInsufficientQuestionsError, EnemService

logger = logging.getLogger(__name__)


class QuestaoListAPIView(APIView):
    def get(self, request):
        serializer = SimuladoRequestSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        filtros = serializer.validated_data

        try:
            questoes = EnemService().buscar_questoes(
                ano=filtros.get("ano"),
                disciplina=filtros["disciplina"],
                tema=filtros.get("tema", ""),
                quantidade=filtros["quantidade"],
            )
        except EnemInsufficientQuestionsError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except EnemAPIError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        page = self.paginate_queryset(questoes)
        if page is not None:
            data = QuestaoSerializer(page, many=True).data
            return self.get_paginated_response(data)

        return Response(QuestaoSerializer(questoes, many=True).data)

    @property
    def paginator(self):
        if not hasattr(self, "_paginator"):
            from rest_framework.settings import api_settings

            pagination_class = api_settings.DEFAULT_PAGINATION_CLASS
            self._paginator = pagination_class() if pagination_class else None
        return self._paginator

    def paginate_queryset(self, queryset):
        if self.paginator is None:
            return None
        return self.paginator.paginate_queryset(queryset, self.request, view=self)

    def get_paginated_response(self, data):
        return self.paginator.get_paginated_response(data)


class SimuladoCreateAPIView(APIView):
    def get(self, request):
        return Response(
            {
                "detail": "Use POST para gerar um simulado.",
                "endpoint": "/api/enem/simulados",
                "body_exemplo": {
                    "disciplina": "Matematica",
                    "quantidade": 4,
                },
                "campos_opcionais": {
                    "ano": 2023,
                    "tema": "Geometria",
                },
            }
        )

    def post(self, request):
        serializer = SimuladoRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        filtros = serializer.validated_data

        try:
            simulado = EnemService().gerar_simulado(
                ano=filtros.get("ano"),
                disciplina=filtros["disciplina"],
                tema=filtros.get("tema", ""),
                quantidade=filtros["quantidade"],
            )
        except EnemInsufficientQuestionsError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except EnemAPIError as exc:
            logger.exception("Falha ao gerar simulado")
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)

        return Response(
            SimuladoResponseSerializer(simulado).data,
            status=status.HTTP_201_CREATED,
        )
