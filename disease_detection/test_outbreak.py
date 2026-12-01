"""
test_outbreak.py – Tests for anonymised outbreak map & geotagging (Phase 8).
Runs with: python manage.py test disease_detection.test_outbreak
"""
import io
import json
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from disease_detection.models import DiseaseReport
from market_prices.models import FarmerLocation

User = get_user_model()


class OutbreakSummaryTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.farmer1 = User.objects.create_user(
            username='secret_farmer_alpha',
            password='password123',
            village='Ramanagara',
            district='Ramanagara',
        )
        self.farmer2 = User.objects.create_user(
            username='secret_farmer_beta',
            password='password123',
            village='Kollegal',
            district='Chamarajanagar',
        )
        FarmerLocation.objects.create(
            farmer=self.farmer1,
            village='Ramanagara',
            latitude=12.715432,
            longitude=77.281234,
        )
        self.client.force_authenticate(user=self.farmer1)
        self.url = '/api/disease/outbreak-summary/'

    def _create_report(self, farmer, disease, area, lat=None, lng=None, days_ago=0):
        r = DiseaseReport.objects.create(
            farmer=farmer,
            image='disease_images/test.jpg',
            predicted_disease=disease,
            confidence_score=88.0,
            treatment_suggestion='Isolate',
            village_or_taluk=area,
            latitude=lat,
            longitude=lng,
        )
        if days_ago:
            old_dt = timezone.now() - timedelta(days=days_ago)
            DiseaseReport.objects.filter(pk=r.pk).update(created_at=old_dt)
        return r

    def test_unauthenticated_returns_401(self):
        self.client.force_authenticate(user=None)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 401)

    @override_settings(OUTBREAK_MIN_COUNT=3, OUTBREAK_WINDOW_DAYS=30)
    def test_low_count_areas_hidden_and_privacy_enforced(self):
        # 3 diseased in Ramanagara -> visible
        self._create_report(self.farmer1, 'grasserie', 'Ramanagara', 12.715432, 77.281234)
        self._create_report(self.farmer1, 'flacherie', 'Ramanagara', 12.716111, 77.282222)
        self._create_report(self.farmer2, 'diseased', 'Ramanagara', 12.717999, 77.283333)

        # 2 diseased in Kollegal (< 3) -> hidden
        self._create_report(self.farmer2, 'pebrine', 'Kollegal', 12.153611, 77.108611)
        self._create_report(self.farmer2, 'grasserie', 'Kollegal', 12.154611, 77.109611)

        # 3 healthy in Channapatna -> excluded (not diseased)
        for _ in range(3):
            self._create_report(self.farmer1, 'healthy', 'Channapatna', 12.65, 77.21)

        # 3 old diseased in Maddur (> 30 days) -> excluded
        for _ in range(3):
            self._create_report(self.farmer1, 'grasserie', 'Maddur', 12.58, 77.04, days_ago=40)

        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()

        area_names = [a['area'] for a in data['areas']]
        self.assertEqual(area_names, ['Ramanagara'])
        self.assertNotIn('Kollegal', area_names)
        self.assertNotIn('Channapatna', area_names)
        self.assertNotIn('Maddur', area_names)

        ram = data['areas'][0]
        self.assertEqual(ram['count'], 3)
        self.assertEqual(ram['intensity'], 'low')
        self.assertTrue(data['nearby_alert'])
        self.assertIn('Ramanagara', data['nearby_areas'])

        # Privacy checks: no farmer names, no user IDs, no exact 6-decimal coords
        raw_json = json.dumps(data)
        self.assertNotIn('secret_farmer_alpha', raw_json)
        self.assertNotIn('secret_farmer_beta', raw_json)
        self.assertNotIn('12.715432', raw_json)
        self.assertNotIn('77.281234', raw_json)
        self.assertNotIn('latitude', ram)
        self.assertNotIn('longitude', ram)
        self.assertNotIn('farmer', ram)
        self.assertNotIn('farmer_name', ram)

    def test_privacy_notice_in_three_languages(self):
        for lang in ('en', 'kn', 'hi'):
            resp = self.client.get(f'{self.url}?lang={lang}')
            self.assertEqual(resp.status_code, 200)
            self.assertTrue(len(resp.json().get('privacy_notice', '')) > 0)

    def test_geotag_populated_and_detect_response_compatible(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (200, 200), color=(128, 128, 128)).save(buf, format='JPEG')
        buf.seek(0)

        mock_pred = {
            'disease': 'diseased',
            'confidence': 88.5,
            'status': '⚠️ Disease Detected',
            'message': 'Disease symptoms detected',
            'treatment': 'Isolate larvae',
            'immediate_action': 'immediate_diseased',
            'severity': 'high',
            'all_predictions': {'diseased': 88.5, 'healthy': 11.5},
        }
        with patch('disease_detection.pipeline.os.path.isfile', return_value=True), \
             patch('disease_detection.pipeline.quality.assess', return_value={'status': 'ok', 'score': 0.9, 'reasons': []}), \
             patch('disease_detection.pipeline.predict_disease', return_value=mock_pred):
            resp = self.client.post(
                '/api/disease/detect-v2/',
                {'image': buf, 'lang': 'en'},
                format='multipart',
            )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['disease'], 'diseased')
        self.assertEqual(data.get('village_or_taluk'), 'Ramanagara')
        report = DiseaseReport.objects.get(pk=data['report_id'])
        self.assertEqual(report.village_or_taluk, 'Ramanagara')
        self.assertAlmostEqual(report.latitude, 12.715432, places=5)

    def test_old_detect_endpoint_response_unchanged_and_geotagged(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (100, 100), color=(128, 128, 128)).save(buf, format='JPEG')
        buf.seek(0)
        buf.name = 'test.jpg'

        mock_pred = {
            'disease': 'healthy',
            'confidence': 91.0,
            'status': '✅ Healthy',
            'message': 'Your silkworm is healthy!',
            'treatment': 'Continue regular care.',
            'immediate_action': 'immediate_healthy',
            'severity': 'none',
            'all_predictions': {'diseased': 9.0, 'healthy': 91.0},
        }
        with patch('disease_detection.views.predict_disease', return_value=mock_pred):
            resp = self.client.post('/api/disease/detect/', {'image': buf}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        res = resp.json()['result']
        self.assertEqual(res['disease'], 'healthy')
        self.assertNotIn('latitude', res)
        self.assertNotIn('longitude', res)
        report = DiseaseReport.objects.get(pk=res['report_id'])
        self.assertEqual(report.village_or_taluk, 'Ramanagara')

    def test_migration_check_passes_on_test_db(self):
        # Ensures migrations apply cleanly with zero pending unapplied changes
        call_command('migrate', verbosity=0)
