from django.urls import path

from .views import (
    HarvestAdvisoryView,
    MarketListView,
    PriceAlertDetailView,
    PriceAlertView,
    PriceHistoryView,
    SeedMarketDataView,
    TodayPricesView,
)
from .forecast_views import PriceForecastView

urlpatterns = [
    path('today/',             TodayPricesView.as_view(),      name='today-prices'),
    path('history/',           PriceHistoryView.as_view(),     name='price-history'),
    path('markets/',           MarketListView.as_view(),       name='markets'),
    path('alerts/',            PriceAlertView.as_view(),       name='price-alerts'),
    path('alerts/<int:pk>/',   PriceAlertDetailView.as_view(), name='price-alert-detail'),
    path('seed-data/',         SeedMarketDataView.as_view(),   name='seed-market-data'),
    path('harvest-advisory/',  HarvestAdvisoryView.as_view(),  name='harvest-advisory'),
    path('forecast/',          PriceForecastView.as_view(),    name='price-forecast'),
]