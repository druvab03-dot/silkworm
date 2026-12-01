"""
tests_v2.py – Tests for detect-v2 endpoint (Phase 1).
Runs with: python manage.py test disease_detection.tests_v2
"""
import io
import os
import tempfile
from unittest.mock import patch, MagicMock
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from django.contrib.auth import get_user_model

User = get_user_model()


def _make_tiny_png() -> bytes:
    """Return a minimal valid 10x10 white PNG as bytes (Pillow)."""
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (10, 10), color=(200, 200, 200)).save(buf, format='PNG')
    return buf.getvalue()


class DetectV2BaseTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testfarmer', password='testpass123'
        )
        self.client.force_authenticate(user=self.user)
        self.url = '/api/disease/detect-v2/'


class TestDetectV2Auth(DetectV2BaseTest):
    def test_unauthenticated_returns_401(self):
        self.client.force_authenticate(user=None)
        resp = self.client.post(self.url, {})
        self.assertEqual(resp.status_code, 401)

    def test_no_image_returns_400(self):
        resp = self.client.post(self.url, {}, format='multipart')
        self.assertEqual(resp.status_code, 400)


class TestDetectV2LowQuality(DetectV2BaseTest):
    """Low-quality (tiny) image must return status=retake, not a fake result."""

    def test_tiny_image_retake(self):
        # 10x10 image is below MIN_DIM (100px) -> retake
        img_bytes = _make_tiny_png()
        resp = self.client.post(
            self.url,
            {'image': io.BytesIO(img_bytes), 'lang': 'en'},
            format='multipart',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('status'), 'retake')
        self.assertIn('message', data)
        self.assertIn('reasons', data)

    def test_retake_message_kn(self):
        img_bytes = _make_tiny_png()
        resp = self.client.post(
            self.url,
            {'image': io.BytesIO(img_bytes), 'lang': 'kn'},
            format='multipart',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('status'), 'retake')
        # Kannada message must be non-empty
        self.assertTrue(len(data.get('message', '')) > 0)


class TestDetectV2ModelMissing(DetectV2BaseTest):
    """When model file is absent -> must return 503 in all three languages."""

    def _post_ok_quality_image(self):
        """Return a 200x200 image that passes quality gate."""
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (200, 200), color=(128, 128, 128)).save(buf, format='JPEG')
        buf.seek(0)
        return buf

    @patch('disease_detection.pipeline.os.path.isfile')
    def test_model_missing_returns_503(self, mock_isfile):
        # gate model absent (False), main model absent (False)
        mock_isfile.return_value = False

        # Bypass quality gate so we reach stage 3
        with patch('disease_detection.pipeline.quality.assess',
                   return_value={'status': 'ok', 'score': 0.9, 'reasons': []}):
            resp = self.client.post(
                self.url,
                {'image': self._post_ok_quality_image(), 'lang': 'en'},
                format='multipart',
            )
        self.assertEqual(resp.status_code, 503)
        data = resp.json()
        self.assertEqual(data.get('error'), 'model_unavailable')
        # Must have all three language messages
        self.assertIn('message_en', data)
        self.assertIn('message_kn', data)
        self.assertIn('message_hi', data)

    @patch('disease_detection.pipeline.os.path.isfile')
    def test_model_missing_503_hi(self, mock_isfile):
        mock_isfile.return_value = False
        with patch('disease_detection.pipeline.quality.assess',
                   return_value={'status': 'ok', 'score': 0.9, 'reasons': []}):
            resp = self.client.post(
                self.url,
                {'image': self._post_ok_quality_image(), 'lang': 'hi'},
                format='multipart',
            )
        self.assertEqual(resp.status_code, 503)
        data = resp.json()
        # Hindi message must be non-empty
        self.assertTrue(len(data.get('message', '')) > 0)

    @patch('disease_detection.pipeline.os.path.isfile')
    def test_model_load_exception_returns_503(self, mock_isfile):
        mock_isfile.return_value = True   # file "exists"

        with patch('disease_detection.pipeline.quality.assess',
                   return_value={'status': 'ok', 'score': 0.9, 'reasons': []}):
            with patch('disease_detection.pipeline.predict_disease',
                       side_effect=RuntimeError('torch load failed')):
                resp = self.client.post(
                    self.url,
                    {'image': self._post_ok_quality_image(), 'lang': 'en'},
                    format='multipart',
                )
        self.assertEqual(resp.status_code, 503)


class TestDetectV2OldEndpointUnchanged(TestCase):
    """Existing detect/ endpoint must still respond (URL still registered)."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testfarmer2', password='testpass456'
        )
        self.client.force_authenticate(user=self.user)

    def test_old_detect_url_exists(self):
        # POST with no image should return 400 or 500, NOT 404
        resp = self.client.post('/api/disease/detect/', {}, format='multipart')
        self.assertNotEqual(resp.status_code, 404)


class TestPhase2Fusion(DetectV2BaseTest):
    """Tests for Phase 2: fusion, possible-disease card, healthy unchanged."""

    def _post_mock_image(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (200, 200), color=(128, 128, 128)).save(buf, format='JPEG')
        buf.seek(0)
        return buf

    @patch('disease_detection.pipeline.os.path.isfile', return_value=True)
    @patch('disease_detection.pipeline.quality.assess', return_value={'status': 'ok', 'score': 0.9, 'reasons': []})
    def test_diseased_without_checklist_gives_possible_disease_and_precautions(self, mock_quality, mock_isfile):
        mock_pred = {
            'disease': 'diseased',
            'confidence': 88.5,
            'status': '⚠️ Disease Detected',
            'message': 'Disease symptoms detected',
            'treatment': 'Isolate larvae',
            'immediate_action': 'immediate_diseased',
            'severity': 'high',
            'all_predictions': {'diseased': 88.5, 'healthy': 11.5}
        }
        with patch('disease_detection.pipeline.predict_disease', return_value=mock_pred):
            resp = self.client.post(self.url, {'image': self._post_mock_image(), 'lang': 'en'}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('disease'), 'diseased')
        self.assertIn('possible_disease', data)
        self.assertIn('score', data)
        self.assertIn('alternatives', data)
        self.assertIn('precautions', data)
        self.assertIn('general_precautions', data)
        self.assertIn('disclaimer', data)
        self.assertIsNone(data['possible_disease'])
        self.assertIsNone(data['score'])
        self.assertEqual(data['alternatives'], [])
        self.assertEqual(data['precautions'], data['general_precautions'])

    @patch('disease_detection.pipeline.os.path.isfile', return_value=True)
    @patch('disease_detection.pipeline.quality.assess', return_value={'status': 'ok', 'score': 0.9, 'reasons': []})
    def test_healthy_unchanged(self, mock_quality, mock_isfile):
        mock_pred = {
            'disease': 'healthy',
            'confidence': 92.0,
            'status': '✅ Healthy',
            'message': 'Your silkworm is healthy!',
            'treatment': 'Continue regular care.',
            'immediate_action': 'immediate_healthy',
            'severity': 'none',
            'all_predictions': {'diseased': 8.0, 'healthy': 92.0}
        }
        with patch('disease_detection.pipeline.predict_disease', return_value=mock_pred):
            resp = self.client.post(self.url, {'image': self._post_mock_image(), 'lang': 'en'}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('disease'), 'healthy')
        self.assertNotIn('possible_disease', data)


class TestRefineEndpoint(TestCase):
    """Tests for POST api/disease/refine/."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(username='farmer1', password='pass123')
        self.other_user = User.objects.create_user(username='farmer2', password='pass123')
        self.client.force_authenticate(user=self.user)
        self.url = '/api/disease/refine/'

        from disease_detection.models import DiseaseReport
        self.report = DiseaseReport.objects.create(
            farmer=self.user,
            image='disease_images/test.jpg',
            predicted_disease='diseased',
            confidence_score=85.0,
            treatment_suggestion='Initial treatment'
        )

    def test_refine_with_symptoms_updates_card(self):
        resp = self.client.post(self.url, {
            'report_id': self.report.pk,
            'symptoms': ['white_powder', 'hard_body'],
            'lang': 'en'
        }, format='json')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('status'), 'ok')
        self.assertEqual(data['possible_disease']['id'], 'white_muscardine')
        self.assertEqual(data['possible_disease']['confirmed'], True)
        self.assertIn('precautions', data)

    def test_refine_unauthorized_user_forbidden(self):
        self.client.force_authenticate(user=self.other_user)
        resp = self.client.post(self.url, {
            'report_id': self.report.pk,
            'symptoms': ['white_powder']
        }, format='json')
        self.assertEqual(resp.status_code, 403)

    def test_refine_nonexistent_report_404(self):
        resp = self.client.post(self.url, {
            'report_id': 99999,
            'symptoms': ['white_powder']
        }, format='json')
        self.assertEqual(resp.status_code, 404)


class TestPhase3RetakeAndGate(DetectV2BaseTest):
    """Tests for Phase 3: low confidence retake, gate skip, not_silkworm stop."""

    def _post_mock_image(self):
        from PIL import Image
        buf = io.BytesIO()
        Image.new('RGB', (200, 200), color=(128, 128, 128)).save(buf, format='JPEG')
        buf.seek(0)
        return buf

    @patch('disease_detection.pipeline.os.path.isfile', return_value=True)
    @patch('disease_detection.pipeline.quality.assess', return_value={'status': 'ok', 'score': 0.9, 'reasons': []})
    def test_low_confidence_gives_retake(self, mock_quality, mock_isfile):
        # 25% confidence is below 30% RETAKE_CONFIDENCE_THRESHOLD -> retake with tips
        mock_pred = {
            'disease': 'diseased',
            'confidence': 25.0,
            'top_class': 'Grasserie',
            'boxes': 1,
            'status': '⚠️ Disease Detected',
            'message': 'Disease symptoms detected',
            'treatment': 'Isolate larvae',
            'immediate_action': 'immediate_diseased',
            'severity': 'high',
            'all_predictions': {'diseased': 25.0, 'healthy': 0.0}
        }
        with patch('disease_detection.pipeline.predict_disease', return_value=mock_pred):
            resp = self.client.post(self.url, {'image': self._post_mock_image(), 'lang': 'en'}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('status'), 'retake')
        self.assertIn('tips', data)
        self.assertIn('reasons', data)

    @patch('disease_detection.pipeline.os.path.isfile', return_value=True)
    @patch('disease_detection.pipeline.quality.assess', return_value={'status': 'ok', 'score': 0.9, 'reasons': []})
    def test_yolo_no_boxes_gives_not_silkworm(self, mock_quality, mock_isfile):
        mock_pred = {
            'disease': 'not_silkworm',
            'confidence': 0.0,
            'top_class': None,
            'boxes': 0,
            'status': '🔍 Not a Silkworm',
            'message': 'No silkworm detected in this image.',
            'treatment': 'Please upload a clear photo of a silkworm.',
            'immediate_action': '',
            'severity': 'none',
            'all_predictions': {'diseased': 0.0, 'healthy': 0.0}
        }
        with patch('disease_detection.pipeline.predict_disease', return_value=mock_pred):
            resp = self.client.post(self.url, {'image': self._post_mock_image(), 'lang': 'en'}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json().get('status'), 'not_silkworm')

    @patch('disease_detection.pipeline.quality.assess', return_value={'status': 'ok', 'score': 0.9, 'reasons': []})
    def test_gate_absent_is_skipped(self, mock_quality):
        # When gate_model.pth is absent, pipeline continues to predict_disease
        def fake_isfile(path):
            if 'gate_model' in str(path):
                return False
            return True

        mock_pred = {
            'disease': 'healthy',
            'confidence': 90.0,
            'status': '✅ Healthy',
            'message': 'Healthy',
            'treatment': 'Normal',
            'immediate_action': 'none',
            'severity': 'none',
            'all_predictions': {'diseased': 10.0, 'healthy': 90.0}
        }
        with patch('disease_detection.pipeline.os.path.isfile', side_effect=fake_isfile):
            with patch('disease_detection.pipeline.predict_disease', return_value=mock_pred):
                resp = self.client.post(self.url, {'image': self._post_mock_image(), 'lang': 'en'}, format='multipart')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json().get('disease'), 'healthy')

    @patch('disease_detection.pipeline.os.path.isfile', return_value=True)
    @patch('disease_detection.pipeline.quality.assess', return_value={'status': 'ok', 'score': 0.9, 'reasons': []})
    @patch('disease_detection.pipeline._run_gate', return_value={'is_silkworm': False, 'score': 0.99})
    def test_not_silkworm_stops_pipeline(self, mock_gate, mock_quality, mock_isfile):
        with patch('disease_detection.pipeline.predict_disease') as mock_predict:
            resp = self.client.post(self.url, {'image': self._post_mock_image(), 'lang': 'kn'}, format='multipart')
            # Stage 3 predict_disease must NOT be called
            mock_predict.assert_not_called()

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data.get('status'), 'not_silkworm')
        self.assertIn('message', data)
        self.assertIn('message_en', data)
        self.assertIn('message_kn', data)
        self.assertIn('message_hi', data)


