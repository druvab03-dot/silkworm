from django.urls import path
from .v2_views import ChatbotAskView, ChatbotQuestionsView

urlpatterns = [
    path('ask/', ChatbotAskView.as_view(), name='chatbot-ask'),
    path('questions/', ChatbotQuestionsView.as_view(), name='chatbot-questions'),
]
