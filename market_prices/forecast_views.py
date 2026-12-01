"""
forecast_views.py – PriceForecastView for GET api/market/forecast/ (Phase 7).
Additive to market_prices; does not modify existing market views.
"""
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import forecast
from .models import Market
from .views import DEFAULT_TYPE, VALID_TYPES, invalid_type_response


class PriceForecastView(APIView):
    """GET /api/market/forecast/?market_id=1&cocoon_type=crossbreed&lang=en"""
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        cocoon_type = (
            request.query_params.get('cocoon_type')
            or request.query_params.get('type')
            or DEFAULT_TYPE
        )
        if cocoon_type not in VALID_TYPES:
            return invalid_type_response()

        market_id_raw = request.query_params.get('market_id')
        market_id = None
        if market_id_raw not in (None, ''):
            try:
                market_id = int(market_id_raw)
            except ValueError:
                return Response(
                    {'error': 'market_id must be a number.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if not Market.objects.filter(pk=market_id, is_active=True).exists():
                return Response(
                    {'error': 'Market not found.'},
                    status=status.HTTP_404_NOT_FOUND,
                )

        lang = request.query_params.get('lang', 'en')
        result = forecast.compute_forecast(
            cocoon_type=cocoon_type,
            market_id=market_id,
            lang=lang,
            farmer=request.user,
        )
        return Response(result, status=status.HTTP_200_OK)
