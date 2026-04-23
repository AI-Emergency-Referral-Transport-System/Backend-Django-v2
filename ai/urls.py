from django.urls import path

from ai.views import AIAnalyzeAPIView, AIMessageListCreateAPIView


urlpatterns = [
    path("messages/", AIMessageListCreateAPIView.as_view(), name="ai-message-list-create"),
    path("analyze/", AIAnalyzeAPIView.as_view(), name="ai-analyze"),
]
