"""
v2_views.py – Phase 10 offline chatbot endpoints:
  POST api/chatbot/ask/
  GET  api/chatbot/questions/
"""
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from . import offline_matcher


class ChatbotAskView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        message = (request.data.get('message') or '').strip()
        lang = request.data.get('lang', 'en')
        if not message:
            return Response(
                {'error': 'message is required'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        result = offline_matcher.match_question(message=message, lang=lang)
        return Response(result, status=status.HTTP_200_OK)


class ChatbotQuestionsView(APIView):
    permission_classes = (AllowAny,)

    def get(self, request):
        lang = request.query_params.get('lang', 'en')
        questions = offline_matcher.get_questions(lang=lang, limit=8)
        return Response({'lang': lang, 'questions': questions}, status=status.HTTP_200_OK)
