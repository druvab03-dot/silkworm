"""
test_rearing_guide_v2.py – Tests for Phase 9 rearing roadmap endpoint.
Runs with: python manage.py test farm_management.test_rearing_guide_v2
"""
from datetime import date, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from farm_management.models import RearingSchedule
from farm_management.rearing_guide_views import load_roadmap_data

User = get_user_model()


class RearingGuideV2TestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.url = '/api/farm/rearing-guide/'

    def test_roadmap_starts_at_selected_stage(self):
        resp = self.client.get(f'{self.url}?stage=instar_3&lang=en')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        ids = [s['id'] for s in data['roadmap']]
        self.assertEqual(ids[0], 'instar_3')
        self.assertEqual(ids[-1], 'harvested')
        self.assertNotIn('egg', ids)
        self.assertNotIn('instar_1', ids)

    def test_today_marker_matches_batch_start_date(self):
        # Day 12 from start: egg(10) + instar_1(3) = 13 -> should be instar_1
        start = (date.today() - timedelta(days=11)).isoformat()
        resp = self.client.get(f'{self.url}?stage=egg&batch_start_date={start}')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['current_day'], 12)
        self.assertEqual(data['today_stage'], 'instar_1')
        today_flags = [s['id'] for s in data['roadmap'] if s['is_today']]
        self.assertEqual(today_flags, ['instar_1'])

    def test_every_stage_has_en_kn_hi_text_and_unverified(self):
        raw = load_roadmap_data()
        self.assertFalse(raw['verified'])
        for st in raw['stages']:
            self.assertFalse(st['verified'])
            self.assertIn('source', st)
            for lang in ('en', 'kn', 'hi'):
                self.assertTrue(len(st['name'][lang]) > 0)
                self.assertTrue(len(st['feeding']['leaf_guidance'][lang]) > 0)
                self.assertTrue(len(st['moulting_care'][lang]) > 0)
                self.assertTrue(len(st['spraying_disinfection_schedule'][lang]) > 0)
                self.assertTrue(len(st['bed_cleaning_schedule'][lang]) > 0)
                self.assertTrue(len(st['common_risks'][lang]) > 0)
                self.assertTrue(len(st['disease_check_timing'][lang]) > 0)

    def test_rearing_schedule_endpoints_unchanged(self):
        user = User.objects.create_user(username='rgfarmer', password='password123')
        self.client.force_authenticate(user=user)
        RearingSchedule.objects.create(
            farmer=user,
            batch_name='Batch R9',
            current_stage='instar2',
            start_date=date.today(),
        )
        resp = self.client.get('/api/farm/schedules/')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()), 1)
        self.assertEqual(resp.json()[0]['batch_name'], 'Batch R9')
