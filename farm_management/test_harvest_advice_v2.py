"""
test_harvest_advice_v2.py – Tests for disease-aware harvest advice endpoint (Phase 6).
Runs with: python manage.py test farm_management.test_harvest_advice_v2
"""
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from disease_detection.models import DiseaseReport
from farm_management.models import RearingSchedule
from market_prices.models import CocoonPrice, FarmerLocation, Market

User = get_user_model()


class HarvestAdviceV2TestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='advicefarmer', password='password123')
        self.client.force_authenticate(user=self.user)
        self.url = '/api/farm/harvest-advice-v2/'

        today = timezone.localdate()
        self.batch = RearingSchedule.objects.create(
            farmer=self.user,
            batch_name='Batch Alpha',
            current_stage='instar5',
            cocoon_type='crossbreed',
            start_date=today - timedelta(days=20),
            expected_harvest_date=today + timedelta(days=3),
        )

        self.market_near = Market.objects.create(
            name='Ramanagara',
            location='Ramanagara',
            district='Ramanagara',
            latitude=12.7150,
            longitude=77.2810,
            is_active=True,
        )
        self.market_far = Market.objects.create(
            name='Kollegal',
            location='Kollegal',
            district='Chamarajanagar',
            latitude=12.1536,
            longitude=77.1086,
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

        CocoonPrice.objects.create(
            market=self.market_near,
            cocoon_type='crossbreed',
            price_per_kg=Decimal('460.00'),
            date=today,
        )
        CocoonPrice.objects.create(
            market=self.market_far,
            cocoon_type='crossbreed',
            price_per_kg=Decimal('470.00'),
            date=today,
        )
        # Higher earlier prices so recommendation code is 'wait'
        CocoonPrice.objects.create(
            market=self.market_near,
            cocoon_type='crossbreed',
            price_per_kg=Decimal('560.00'),
            date=today - timedelta(days=2),
        )

    def test_unauthenticated_returns_401(self):
        self.client.force_authenticate(user=None)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 401)

    def test_no_detection_shows_no_recent_detection_message(self):
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data['latest_detection']['available'])
        self.assertIn('no recent detection', data['message'].lower())
        self.assertEqual(len(data['batches']), 1)
        rule_ids = [a['id'] for a in data['batches'][0]['advice']]
        self.assertIn('no_recent_detection', rule_ids)
        self.assertEqual(data['batches'][0]['disease_advice'], [])

    def test_diseased_batch_gets_early_harvest_advice_and_market_ranking(self):
        DiseaseReport.objects.create(
            farmer=self.user,
            image='disease_images/sample.jpg',
            predicted_disease='grasserie',
            confidence_score=87.5,
            treatment_suggestion='Isolate larvae',
        )
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['latest_detection']['available'])
        self.assertEqual(data['latest_detection']['status'], 'diseased')
        self.assertFalse(data['verified'])

        batch_data = data['batches'][0]
        rule_ids = [a['id'] for a in batch_data['advice']]
        self.assertIn('diseased_near_harvest_early_sale', rule_ids)
        self.assertIn('diseased_nearest_suitable_market', rule_ids)
        self.assertTrue(len(batch_data['disease_advice']) >= 2)
        self.assertEqual(batch_data['ranking_basis'], 'net_price')
        self.assertEqual(len(batch_data['market_ranking']), 2)
        self.assertEqual(batch_data['nearest_market']['market_name'], 'Ramanagara')

    def test_healthy_batch_gets_no_disease_advice(self):
        DiseaseReport.objects.create(
            farmer=self.user,
            image='disease_images/healthy.jpg',
            predicted_disease='healthy',
            confidence_score=93.0,
            treatment_suggestion='Normal care',
        )
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['latest_detection']['status'], 'healthy')

        batch_data = data['batches'][0]
        self.assertEqual(batch_data['disease_advice'], [])
        rule_ids = [a['id'] for a in batch_data['advice']]
        self.assertEqual(rule_ids, ['healthy_no_change'])

    def test_trilingual_kn_hi_responses(self):
        DiseaseReport.objects.create(
            farmer=self.user,
            image='disease_images/sample.jpg',
            predicted_disease='diseased',
            confidence_score=85.0,
            treatment_suggestion='Isolate larvae',
        )
        for lang in ('en', 'kn', 'hi'):
            resp = self.client.get(f'{self.url}?lang={lang}')
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertEqual(data['lang'], lang)
            self.assertTrue(len(data['batches'][0]['advice'][0]['text']) > 0)
            self.assertTrue(len(data['disclaimer']) > 0)

    def test_existing_endpoints_unchanged(self):
        adv_resp = self.client.get('/api/market/harvest-advisory/')
        self.assertEqual(adv_resp.status_code, 200)
        adv_data = adv_resp.json()
        self.assertIsInstance(adv_data, list)
        self.assertEqual(len(adv_data), 1)
        self.assertEqual(adv_data[0]['batch_name'], 'Batch Alpha')
        self.assertEqual(adv_data[0]['best_market']['name'], 'Kollegal')

        today_resp = self.client.get('/api/market/today/?type=crossbreed')
        self.assertEqual(today_resp.status_code, 200)
        self.assertEqual(today_resp.json()['best_market']['name'], 'Kollegal')

        sched_resp = self.client.get('/api/farm/schedules/')
        self.assertEqual(sched_resp.status_code, 200)
        self.assertEqual(len(sched_resp.json()), 1)

        dash_resp = self.client.get('/api/farm/dashboard/')
        self.assertEqual(dash_resp.status_code, 200)
        self.assertEqual(dash_resp.json()['farm_summary']['total_batches'], 1)
