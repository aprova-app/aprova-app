from django.urls import path

from .views import (
    EssayDetailAPIView, EssayListCreateAPIView, EssayRetakeAPIView,
    EssaySubmitAPIView, EssayTopicListAPIView,
    EssayAnalyzeAPIView, EssayRetryAnalysisAPIView,
    EssayResultAPIView,
    EssayOptionsAPIView,
)


urlpatterns = [
    path("essay-options/", EssayOptionsAPIView.as_view(), name="essay-options"),
    path("essays/<int:essay_id>/result/", EssayResultAPIView.as_view(), name="essay-result"),
    path("essays/<int:essay_id>/analyze/", EssayAnalyzeAPIView.as_view(), name="essay-analyze"),
    path("essays/<int:essay_id>/retry-analysis/", EssayRetryAnalysisAPIView.as_view(), name="essay-retry-analysis"),
    path("essay-topics/", EssayTopicListAPIView.as_view(), name="essay-topics"),
    path("essays/", EssayListCreateAPIView.as_view(), name="essays"),
    path("essays/<int:essay_id>/", EssayDetailAPIView.as_view(), name="essay-detail"),
    path("essays/<int:essay_id>/submit/", EssaySubmitAPIView.as_view(), name="essay-submit"),
    path("essays/<int:essay_id>/retake/", EssayRetakeAPIView.as_view(), name="essay-retake"),
]
