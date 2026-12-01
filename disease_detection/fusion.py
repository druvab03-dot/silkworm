"""
fusion.py – Hybrid disease identification from model diseased probability,
optional symptom ids, and regional disease priors.
Never invents image-based per-disease probabilities.
"""
import os
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / 'data'
CONFIG_PATH = DATA_DIR / 'fusion_config.json'
PRECAUTIONS_PATH = DATA_DIR / 'precautions.json'

_config_cache = None
_precautions_cache = None


def _load_data():
    global _config_cache, _precautions_cache
    if _config_cache is None:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            _config_cache = json.load(f)
    if _precautions_cache is None:
        with open(PRECAUTIONS_PATH, 'r', encoding='utf-8') as f:
            _precautions_cache = json.load(f)
    return _config_cache, _precautions_cache


_UNIDENTIFIED_MSG = {
    'en': 'Diseased. Specific disease not identified.',
    'kn': 'ರೋಗಪೀಡಿತ. ನಿರ್ದಿಷ್ಟ ರೋಗ ಗುರುತಿಸಲಾಗಿಲ್ಲ.',
    'hi': 'रोगग्रस्त। विशिष्ट रोग की पहचान नहीं हुई।',
}


def compute_fusion(diseased_prob: float, symptoms: list = None, lang: str = 'en') -> dict:
    """
    Computes disease probabilities and precautions card.
    Args:
        diseased_prob: float in [0, 100] from binary model
        symptoms: list of symptom id strings
        lang: 'en' | 'kn' | 'hi'
    """
    config, prec_data = _load_data()
    lang = lang if lang in ('en', 'kn', 'hi') else 'en'

    diseases = config['diseases']
    priors = config['priors']
    symptom_weights = config['symptom_weights']
    symptoms = [s for s in (symptoms or []) if s in symptom_weights]

    has_symptoms = len(symptoms) > 0
    general_precautions = prec_data.get('general_precautions', {}).get(lang, [])
    disclaimer = prec_data.get('disclaimer', {}).get(lang, prec_data['disclaimer']['en'])

    if not has_symptoms:
        return {
            'possible_disease': None,
            'score': None,
            'alternatives': [],
            'precautions': general_precautions,
            'general_precautions': general_precautions,
            'disclaimer': disclaimer,
            'status_message': _UNIDENTIFIED_MSG[lang],
            'has_symptoms': False,
        }

    # With symptoms: calculate symptom match evidence + prior
    scores = {}
    match_scores = {d: 0.0 for d in diseases}
    for s in symptoms:
        weights = symptom_weights[s]
        for d, w in weights.items():
            match_scores[d] += w

    max_match = max(match_scores.values()) if match_scores else 1.0
    if max_match == 0:
        max_match = 1.0

    for d in diseases:
        norm_match = match_scores[d] / max_match
        prior_val = priors.get(d, 0.1)
        # Combined score: 65% symptom evidence, 15% prior, 20% model diseased probability
        combined = (norm_match * 65.0) + (prior_val * 15.0) + ((diseased_prob / 100.0) * 20.0)
        scores[d] = round(min(combined, 95.0), 1)

    # Rank diseases
    sorted_diseases = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    top_id, top_score = sorted_diseases[0]

    prec_entry = prec_data['diseases'].get(top_id, {})
    top_name = prec_entry.get('name', {}).get(lang, top_id.title())

    # Build up to 2 alternatives
    alternatives = []
    for alt_id, alt_score in sorted_diseases[1:3]:
        alt_entry = prec_data['diseases'].get(alt_id, {})
        alt_name = alt_entry.get('name', {}).get(lang, alt_id.title())
        alternatives.append({
            'id': alt_id,
            'name': alt_name,
            'score': alt_score
        })

    disease_precautions = prec_entry.get('precautions', {}).get(lang, [])

    return {
        'possible_disease': {
            'id': top_id,
            'name': top_name,
            'score': top_score,
            'confirmed': True,
            'status': 'confirmed'
        },
        'score': top_score,
        'alternatives': alternatives,
        'precautions': disease_precautions,
        'general_precautions': general_precautions,
        'disclaimer': disclaimer,
        'has_symptoms': True
    }
