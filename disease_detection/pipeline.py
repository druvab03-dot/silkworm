"""
pipeline.py – Three-stage detection pipeline for detect-v2.

Stage 1: quality gate  (quality.py)
Stage 2: optional silkworm gate model (skipped silently if GATE_MODEL_FILE absent)
Stage 3: existing ResNet call via predict_disease() + fusion (fusion.py)

Returns a dict with keys:
  status      : 'ok' | 'retake' | 'not_silkworm' | 'error'
  http_status : int (200 | 503)
  payload     : dict  (the result or error body)
"""
import os
from django.conf import settings
from . import quality
from . import fusion
from .views import predict_disease   # do NOT modify predict_disease

MODEL_FILE      = getattr(settings, 'DISEASE_MODEL_FILE', settings.BASE_DIR / 'ml_model' / 'disease_model.pt')
GATE_MODEL_FILE = getattr(settings, 'GATE_MODEL_FILE', settings.BASE_DIR / 'ml_model' / 'gate_model.pth')

_503_MSG = {
    'en': 'AI model could not be loaded on this computer',
    'kn': 'ಈ ಕಂಪ್ಯೂಟರ್‌ನಲ್ಲಿ AI ಮಾಡೆಲ್ ಅನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ',
    'hi': 'इस कंप्यूटर पर AI मॉडल लोड नहीं किया जा सका',
}

_RETAKE_MSG = {
    'en': 'Please retake the photo — the image is too blurry, dark, or small.',
    'kn': 'ದಯವಿಟ್ಟು ಫೋಟೋ ಮತ್ತೆ ತೆಗೆಯಿರಿ — ಚಿತ್ರ ತುಂಬಾ ಮಸುಕು, ಕತ್ತಲೆ ಅಥವಾ ಚಿಕ್ಕದಾಗಿದೆ.',
    'hi': 'कृपया फ़ोटो फिर से लें — छवि बहुत धुंधली, अंधेरी या छोटी है।',
}

_NOT_SILKWORM_MSG = {
    'en': 'No silkworm detected in this image. Please choose another photo.',
    'kn': 'ಈ ಚಿತ್ರದಲ್ಲಿ ರೇಷ್ಮೆ ಹುಳು ಕಂಡುಬಂದಿಲ್ಲ. ದಯವಿಟ್ಟು ಮತ್ತೊಂದು ಫೋಟೋ ಆಯ್ಕೆಮಾಡಿ.',
    'hi': 'इस छवि में कोई रेशमकीट नहीं मिला। कृपया दूसरी फ़ोटो चुनें।',
}

_CONF_RETAKE_MSG = {
    'en': 'Confidence is low. Please retake the photo for an accurate diagnosis.',
    'kn': 'ವಿಶ್ವಾಸಾರ್ಹತೆ ಕಡಿಮೆಯಾಗಿದೆ. ನಿಖರ ರೋಗನಿರ್ಣಯಕ್ಕಾಗಿ ದಯವಿಟ್ಟು ಫೋಟೋ ಮತ್ತೆ ತೆಗೆಯಿರಿ.',
    'hi': 'विश्वसनीयता कम है। सटीक निदान के लिए कृपया फ़ोटो फिर से लें।',
}

_CONF_RETAKE_TIPS = {
    'en': 'Take a closer photo with good lighting, ensure worm is in focus against a plain background.',
    'kn': 'ಉತ್ತಮ ಬೆಳಕಿನಲ್ಲಿ ಹತ್ತಿರದಿಂದ ಫೋಟೋ ತೆಗೆಯಿರಿ, ಸ್ಪಷ್ಟ ಹಿನ್ನೆಲೆಯಲ್ಲಿ ಹುಳು ಸ್ಪಷ್ಟವಾಗಿ ಕಾಣಲಿ.',
    'hi': 'अच्छी रोशनी में पास से फ़ोटो लें, सुनिश्चित करें कि कीट स्पष्ट पृष्ठभूमि पर फोकस में हो।',
}


def run(image_path: str, lang: str = 'en', symptoms: list = None) -> dict:
    """
    Returns:
      {'status': 'ok'|'retake'|'not_silkworm'|'error', 'http_status': int, 'payload': dict}
    """
    lang = lang if lang in ('en', 'kn', 'hi') else 'en'

    # --- Stage 1: Quality gate ---
    q = quality.assess(image_path)
    if q['status'] == 'retake':
        return {
            'status': 'retake',
            'http_status': 200,
            'payload': {
                'status': 'retake',
                'message': _RETAKE_MSG[lang],
                'message_en': _RETAKE_MSG['en'],
                'message_kn': _RETAKE_MSG['kn'],
                'message_hi': _RETAKE_MSG['hi'],
                'reasons': q['reasons'],
                'quality_score': q['score'],
            }
        }

    # --- Stage 2: Optional silkworm gate model (skip silently if file absent) ---
    gate_path = str(GATE_MODEL_FILE)
    if os.path.isfile(gate_path):
        try:
            _result = _run_gate(gate_path, image_path)
            if not _result.get('is_silkworm', True):
                return {
                    'status': 'not_silkworm',
                    'http_status': 200,
                    'payload': {
                        'status': 'not_silkworm',
                        'message': _NOT_SILKWORM_MSG[lang],
                        'message_en': _NOT_SILKWORM_MSG['en'],
                        'message_kn': _NOT_SILKWORM_MSG['kn'],
                        'message_hi': _NOT_SILKWORM_MSG['hi'],
                        'reasons': ['No silkworm detected in image'],
                        'quality_score': q['score'],
                    }
                }
        except Exception:
            pass   # gate model failure is non-fatal; proceed to stage 3

    # --- Stage 3: Main YOLO model ---
    model_path = str(getattr(settings, 'DISEASE_MODEL_FILE', MODEL_FILE))
    if not os.path.isfile(model_path):
        return {
            'status': 'error',
            'http_status': 503,
            'payload': {
                'error': 'model_unavailable',
                'message': _503_MSG[lang],
                'message_en': _503_MSG['en'],
                'message_kn': _503_MSG['kn'],
                'message_hi': _503_MSG['hi'],
            }
        }

    try:
        result = predict_disease(image_path)
        if result.get('disease') == 'unknown':
            return {
                'status': 'error',
                'http_status': 503,
                'payload': {
                    'error': 'model_unavailable',
                    'message': _503_MSG[lang],
                    'message_en': _503_MSG['en'],
                    'message_kn': _503_MSG['kn'],
                    'message_hi': _503_MSG['hi'],
                }
            }

        if result.get('disease') == 'not_silkworm':
            return {
                'status': 'not_silkworm',
                'http_status': 200,
                'payload': {
                    'status': 'not_silkworm',
                    'message': _NOT_SILKWORM_MSG[lang],
                    'message_en': _NOT_SILKWORM_MSG['en'],
                    'message_kn': _NOT_SILKWORM_MSG['kn'],
                    'message_hi': _NOT_SILKWORM_MSG['hi'],
                    'reasons': ['No silkworm detected in image'],
                    'quality_score': q['score'],
                    'boxes': result.get('boxes', 0),
                }
            }

        # Check YOLO top confidence threshold (low confidence -> retake)
        conf = float(result.get('confidence', 0.0))
        thresh = float(getattr(settings, 'RETAKE_CONFIDENCE_THRESHOLD', 0.30))
        conf_min = thresh if thresh > 1.0 else (thresh * 100.0)

        if conf < conf_min:
            return {
                'status': 'retake',
                'http_status': 200,
                'payload': {
                    'status': 'retake',
                    'message': _CONF_RETAKE_MSG[lang],
                    'message_en': _CONF_RETAKE_MSG['en'],
                    'message_kn': _CONF_RETAKE_MSG['kn'],
                    'message_hi': _CONF_RETAKE_MSG['hi'],
                    'tips': _CONF_RETAKE_TIPS[lang],
                    'reasons': [f'Confidence too low ({conf}% < {conf_min}%)'],
                    'confidence': conf,
                    'quality_score': q['score'],
                }
            }

        result['quality_score'] = q['score']
        result['lang'] = lang

        # If diseased: compute fusion (possible disease, score, alternatives, precautions)
        if result.get('disease') == 'diseased':
            diseased_prob = result.get('all_predictions', {}).get('diseased', conf)
            fusion_data = fusion.compute_fusion(diseased_prob=diseased_prob, symptoms=symptoms or [], lang=lang)
            result.update({
                'possible_disease': fusion_data['possible_disease'],
                'score': fusion_data['score'],
                'alternatives': fusion_data['alternatives'],
                'precautions': fusion_data['precautions'],
                'general_precautions': fusion_data['general_precautions'],
                'disclaimer': fusion_data['disclaimer'],
                'status_message': fusion_data.get('status_message', ''),
            })

        return {'status': 'ok', 'http_status': 200, 'payload': result}
    except Exception as exc:
        return {
            'status': 'error',
            'http_status': 503,
            'payload': {
                'error': 'model_unavailable',
                'message': _503_MSG[lang],
                'message_en': _503_MSG['en'],
                'message_kn': _503_MSG['kn'],
                'message_hi': _503_MSG['hi'],
                'detail': str(exc),
            }
        }


def _run_gate(gate_path: str, image_path: str) -> dict:
    """Run silkworm/not_silkworm classifier."""
    try:
        import torch
        from torchvision import transforms, models
        from PIL import Image

        m = models.resnet18(weights=None)
        m.fc = torch.nn.Linear(m.fc.in_features, 2)
        m.load_state_dict(torch.load(gate_path, map_location='cpu'))
        m.eval()

        transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
        ])
        img = Image.open(image_path).convert('RGB')
        tensor = transform(img).unsqueeze(0)
        with torch.no_grad():
            outputs = m(tensor)
            pred = torch.argmax(outputs, dim=1).item()
        # Class 1: silkworm, Class 0: not_silkworm
        return {'is_silkworm': (pred == 1), 'score': 1.0}
    except Exception:
        return {'is_silkworm': True, 'score': 1.0}
