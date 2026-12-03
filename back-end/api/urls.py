from django.urls import include, path
from apps.enem.views.dashboard import DashboardAPIView
from apps.enem.views.desafio_diario import DailyChallengeAPIView
from apps.enem.views.retentativas import MockExamRetakeAPIView
from apps.enem.views.respostas import MockExamAnswerAPIView
from apps.enem.views.pratica import (
    MockExamHistoryAPIView, PracticeRecommendationAPIView, PracticeCreateAPIView,
)

from apps.enem.views import (
    DifficultyLevelListAPIView,
    ExamEditionListAPIView,
    ExamListAPIView,
    LanguageListAPIView,
    MockExamCreateAPIView,
    MockExamDetailAPIView,
    MockExamResultAPIView,
    MockExamSubmitAPIView,
    SubjectListAPIView,
)

urlpatterns = [
    path("dashboard/", DashboardAPIView.as_view(), name="dashboard"),
    path("", include("apps.redacao.urls")),
    path("daily-challenge/", DailyChallengeAPIView.as_view(), name="daily-challenge"),
    path("practice/recommendation/", PracticeRecommendationAPIView.as_view(), name="practice-recommendation"),
    path("practice/", PracticeCreateAPIView.as_view(), name="practice-create"),
    path("exams", ExamListAPIView.as_view(), name="v1-exams"),
    path("exams/", ExamListAPIView.as_view(), name="v1-exams-slash"),
    path(
        "exams/<int:exam_id>/editions",
        ExamEditionListAPIView.as_view(),
        name="v1-exam-editions",
    ),
    path(
        "exams/<int:exam_id>/editions/",
        ExamEditionListAPIView.as_view(),
        name="v1-exam-editions-slash",
    ),
    path("subjects", SubjectListAPIView.as_view(), name="v1-subjects"),
    path("subjects/", SubjectListAPIView.as_view(), name="v1-subjects-slash"),
    path("languages", LanguageListAPIView.as_view(), name="v1-languages"),
    path("languages/", LanguageListAPIView.as_view(), name="v1-languages-slash"),
    path(
        "difficulty-levels",
        DifficultyLevelListAPIView.as_view(),
        name="v1-difficulty-levels",
    ),
    path(
        "difficulty-levels/",
        DifficultyLevelListAPIView.as_view(),
        name="v1-difficulty-levels-slash",
    ),
    path("mock-exams", MockExamCreateAPIView.as_view(), name="v1-mock-exams"),
    path("mock-exams/", MockExamCreateAPIView.as_view(), name="v1-mock-exams-slash"),
    path("mock-exams/history/", MockExamHistoryAPIView.as_view(), name="mock-exam-history"),
    path("mock-exams/<int:mock_exam_id>/answers/<int:question_id>/", MockExamAnswerAPIView.as_view(), name="mock-exam-answer"),
    path("mock-exams/<int:mock_exam_id>/retake/", MockExamRetakeAPIView.as_view(), name="mock-exam-retake"),
    path("mock-exams/<int:mock_exam_id>/", MockExamDetailAPIView.as_view(), name="v1-mock-exam-detail"),
    path(
        "mock-exams/<int:mock_exam_id>/submit/",
        MockExamSubmitAPIView.as_view(),
        name="v1-mock-exam-submit",
    ),
    path(
        "mock-exams/<int:mock_exam_id>/result/",
        MockExamResultAPIView.as_view(),
        name="v1-mock-exam-result",
    ),
]
