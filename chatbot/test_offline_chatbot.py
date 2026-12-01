"""
test_offline_chatbot.py – Tests for Phase 10 offline chatbot.
Runs with: python manage.py test chatbot.test_offline_chatbot
"""
from django.test import TestCase
from rest_framework.test import APIClient

from chatbot.offline_matcher import load_kb


class OfflineChatbotTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.ask_url = '/api/chatbot/ask/'
        self.questions_url = '/api/chatbot/questions/'

    def test_kb_has_50_entries_in_all_three_languages(self):
        kb = load_kb()
        self.assertFalse(kb['verified'])
        entries = kb['entries']
        self.assertEqual(len(entries), 50)
        for e in entries:
            self.assertFalse(e['verified'])
            self.assertIn('source', e)
            for lang in ('en', 'kn', 'hi'):
                self.assertTrue(len(e['question'][lang]) > 0)
                self.assertTrue(len(e['answer'][lang]) > 0)
                self.assertTrue(len(e['keywords'][lang]) > 0)

    def test_known_question_matches(self):
        resp = self.client.post(self.ask_url, {'message': 'What is Grasserie disease in silkworms?', 'lang': 'en'}, format='json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data['matched'])
        self.assertEqual(data['id'], 'd1')
        self.assertIn('Grasserie', data['answer'])

    def test_nonsense_returns_fallback_with_3_suggestions(self):
        resp = self.client.post(self.ask_url, {'message': 'xyzzy qqqqq zzzzz', 'lang': 'en'}, format='json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertFalse(data['matched'])
        self.assertIn("don't know", data['answer'].lower())
        self.assertEqual(len(data['suggestions']), 3)

    def test_all_three_languages_work(self):
        for lang, msg in [
            ('en', 'How many times a day should I feed silkworms?'),
            ('kn', 'ರೇಷ್ಮೆ ಹುಳುಗಳಿಗೆ ದಿನಕ್ಕೆ ಎಷ್ಟು ಬಾರಿ ಆಹಾರ ನೀಡಬೇಕು?'),
            ('hi', 'रेशमकीटों को दिन में कितनी बार खिलाना चाहिए?'),
        ]:
            resp = self.client.post(self.ask_url, {'message': msg, 'lang': lang}, format='json')
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data['matched'])
            self.assertEqual(data['lang'], lang)
            self.assertTrue(len(data['answer']) > 0)

            q_resp = self.client.get(f'{self.questions_url}?lang={lang}')
            self.assertEqual(q_resp.status_code, 200)
            self.assertTrue(len(q_resp.json()['questions']) > 0)
