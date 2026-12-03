from django.urls import path

from apps.enem.views import QuestaoListAPIView, SimuladoCreateAPIView

urlpatterns = [
    path("questoes", QuestaoListAPIView.as_view(), name="enem-questoes"),
    path("simulados", SimuladoCreateAPIView.as_view(), name="enem-simulados"),
]
