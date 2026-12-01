"""
test_forecast.py – Tests for 7-day price forecast engine & endpoint (Phase 7).
Runs with: python manage.py test market_prices.test_forecast
"""
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from market_prices.models import CocoonPrice, FarmerLocation, Market

User = get_user_model()


class PriceForecastTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='forecastfarmer', password='password123')
        self.client.force_authenticate(user=self.user)
        self.url = '/api/market/forecast/'

        self.market = Market.objects.create(
            name='Ramanagara',
            location='Ramanagara',
            district='Ramanagara',
            latitude=12.7150,
            longitude=77.2810,
            is_active=True,
        )
        self.other_market = Market.objects.create(
            name='Siddlaghatta',
            location='Siddlaghatta',
            district='Chikkaballapur',
            latitude=13.3895,
            longitude=77.8648,
            is_active=True,
        )
        FarmerLocation.objects.create(
            farmer=self.user,
            village='Channapatna',
            latitude=12.6518,
            longitude=77.2067,
            cost_per_km=Decimal('6.00'),
            typical_load_kg=50,
        )

    def _seed_days(self, market, n_days, cocoon_type='crossbreed', base_price=400.0):
        today = timezone.localdate()
        for i in range(n_days):
            day = today - timedelta(days=(n_days - 1 - i))
            CocoonPrice.objects.create(
                market=market,
                cocoon_type=cocoon_type,
                price_per_kg=Decimal(str(round(base_price + i * 2.5, 2))),
                date=day,
            )

    def test_unauthenticated_returns_401(self):
        self.client.force_authenticate(user=None)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 401)

    def test_insufficient_history_returns_not_enough_history(self):
        self._seed_days(self.market, 6, cocoon_type='crossbreed')
        for lang in ('en', 'kn', 'hi'):
            resp = self.client.get(f'{self.url}?market_id={self.market.pk}&cocoon_type=crossbreed&lang={lang}')
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data['status'], 'not_enough_history')
            self.assertEqual(data['forecast'], [])
            self.assertEqual(data['history_points'], 6)
            self.assertIsNone(data['backtest_mae'])
            self.assertIn('message_en', data)
            self.assertIn('message_kn', data)
            self.assertIn('message_hi', data)
            self.assertTrue(len(data['message']) > 0)

    def test_forecast_returns_7_values_and_non_negative_mae(self):
        self._seed_days(self.market, 20, cocoon_type='crossbreed', base_price=410.0)
        resp = self.client.get(f'{self.url}?market_id={self.market.pk}&cocoon_type=crossbreed')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(len(data['forecast']), 7)
        self.assertIn(data['chosen_method'], ('moving_average', 'linear_trend', 'exponential_smoothing'))
        self.assertIsNotNone(data['backtest_mae'])
        self.assertGreaterEqual(data['backtest_mae'], 0.0)
        self.assertEqual(data['history_points'], 20)
        self.assertIsNotNone(data['best_market_and_day'])
        self.assertEqual(data['best_market_and_day']['market_name'], 'Ramanagara')

    @override_settings(MIN_PRICE_HISTORY_DAYS=10)
    def test_min_history_days_setting_respected(self):
        self._seed_days(self.market, 11, cocoon_type='bivoltine', base_price=500.0)
        resp = self.client.get(f'{self.url}?market_id={self.market.pk}&cocoon_type=bivoltine')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(len(data['forecast']), 7)
        self.assertGreaterEqual(data['backtest_mae'], 0.0)

    def test_existing_market_endpoints_unchanged(self):
        self._seed_days(self.market, 15, cocoon_type='crossbreed', base_price=420.0)
        today_resp = self.client.get('/api/market/today/?type=crossbreed')
        self.assertEqual(today_resp.status_code, 200)
        today_data = today_resp.json()
        self.assertEqual(today_data['best_market']['name'], 'Ramanagara')
        self.assertIn('recommendation', today_data)

        hist_resp = self.client.get('/api/market/history/?type=crossbreed&days=7')
        self.assertEqual(hist_resp.status_code, 200)
        self.assertIn('daily_average', hist_resp.json())

        mkts_resp = self.client.get('/api/market/markets/')
        self.assertEqual(mkts_resp.status_code, 200)
        self.assertEqual(len(mkts_resp.json()), 2)
