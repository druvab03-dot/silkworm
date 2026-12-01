"""
outbreak_views.py – Anonymised outbreak summary endpoint (Phase 8).
GET api/disease/outbreak-summary/?lang=en|kn|hi
"""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import outbreak


class OutbreakSummaryView(APIView):
    """Return anonymised diseased detection counts grouped by village/taluk."""
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        lang = request.query_params.get('lang', 'en')
        data = outbreak.get_outbreak_summary(farmer=request.user, lang=lang)
        return Response(data, status=status.HTTP_200_OK)
