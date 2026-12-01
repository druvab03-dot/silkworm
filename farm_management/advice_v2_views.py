"""
advice_v2_views.py – Disease-aware harvest & market advice endpoint (Phase 6).
GET api/farm/harvest-advice-v2/?lang=en|kn|hi&schedule_id=<id>
Additive to farm_management; does not modify existing endpoints.
"""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import harvest_rules


class HarvestAdviceV2View(APIView):
    """Return rule-based, disease-aware harvest and market advice."""
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        lang = request.query_params.get('lang', 'en')
        schedule_id_raw = request.query_params.get('schedule_id')
        schedule_id = None
        if schedule_id_raw:
            try:
                schedule_id = int(schedule_id_raw)
            except ValueError:
                return Response(
                    {'error': 'schedule_id must be an integer.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        payload = harvest_rules.compute_harvest_advice(
            request=request,
            lang=lang,
            schedule_id=schedule_id,
        )
        return Response(payload, status=status.HTTP_200_OK)
