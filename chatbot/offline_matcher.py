"""
offline_matcher.py – Offline TF-IDF + keyword overlap matcher (Phase 10).
Uses pure Python + numpy only. No external APIs.
"""
import json
import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
from django.conf import settings

KB_PATH = Path(settings.BASE_DIR) / 'knowledge_base' / 'chatbot_kb.json'
_KB_CACHE = None

SUPPORTED_LANGS = ('en', 'kn', 'hi')

_FALLBACK = {
    'en': "I don't know, please contact your sericulture officer.",
    'kn': "ನನಗೆ ತಿಳಿದಿಲ್ಲ, ದಯವಿಟ್ಟು ನಿಮ್ಮ ರೇಷ್ಮೆ ಅಧಿಕಾರಿಯನ್ನು ಸಂಪರ್ಕಿಸಿ.",
    'hi': "मुझे नहीं पता, कृपया अपने रेशम अधिकारी से संपर्क करें।",
}


def load_kb():
    global _KB_CACHE
    if _KB_CACHE is None:
        with open(KB_PATH, 'r', encoding='utf-8') as f:
            _KB_CACHE = json.load(f)
    return _KB_CACHE


def _normalize_lang(lang):
    return lang if lang in SUPPORTED_LANGS else 'en'


def normalize_text(text):
    """Lowercase and tokenize Unicode words (works for Latin, Kannada, Devanagari)."""
    if not text:
        return []
    cleaned = re.sub(r'[^\w\s\u0C80-\u0CFF\u0900-\u097F]', ' ', text.lower(), flags=re.UNICODE)
    return [tok for tok in cleaned.split() if len(tok) > 1]


def _entry_tokens(entry, lang):
    q_text = entry.get('question', {}).get(lang, '')
    kw_list = entry.get('keywords', {}).get(lang, [])
    tokens = normalize_text(q_text)
    for kw in kw_list:
        tokens.extend(normalize_text(kw))
    return tokens


def match_question(message, lang='en'):
    """
    Score `message` against all KB entries using keyword overlap + TF-IDF cosine.
    Returns fallback + top 3 suggested questions if best score < settings.CHATBOT_MIN_SCORE.
    """
    lang = _normalize_lang(lang)
    kb = load_kb()
    entries = kb.get('entries', [])
    min_score = float(getattr(settings, 'CHATBOT_MIN_SCORE', 0.15))

    query_tokens = normalize_text(message)
    if not query_tokens or not entries:
        suggestions = [e['question'][lang] for e in entries[:3]]
        return {
            'matched': False,
            'score': 0.0,
            'answer': _FALLBACK[lang],
            'suggestions': suggestions,
            'lang': lang,
            'verified': False,
        }

    # Build document token lists and IDF
    doc_tokens = [_entry_tokens(e, lang) for e in entries]
    n_docs = len(doc_tokens)
    df = Counter()
    for toks in doc_tokens:
        for t in set(toks):
            df[t] += 1

    vocab = list(df.keys())
    vocab_idx = {t: i for i, t in enumerate(vocab)}
    idf = np.array([math.log((n_docs + 1) / (df[t] + 1)) + 1.0 for t in vocab], dtype=np.float64)

    q_counts = Counter(query_tokens)
    q_vec = np.zeros(len(vocab), dtype=np.float64)
    for t, c in q_counts.items():
        if t in vocab_idx:
            q_vec[vocab_idx[t]] = (1.0 + math.log(c)) * idf[vocab_idx[t]]
    q_norm = float(np.linalg.norm(q_vec))

    q_set = set(query_tokens)
    scored = []
    for idx, entry in enumerate(entries):
        toks = doc_tokens[idx]
        d_counts = Counter(toks)
        d_vec = np.zeros(len(vocab), dtype=np.float64)
        for t, c in d_counts.items():
            d_vec[vocab_idx[t]] = (1.0 + math.log(c)) * idf[vocab_idx[t]]
        d_norm = float(np.linalg.norm(d_vec))

        cosine = float(np.dot(q_vec, d_vec) / (q_norm * d_norm)) if (q_norm > 0 and d_norm > 0) else 0.0
        overlap = len(q_set & set(toks)) / max(1, len(q_set))
        score = round(0.65 * cosine + 0.35 * overlap, 4)
        scored.append((score, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    best_score, best_entry = scored[0]
    top_suggestions = [e['question'][lang] for _, e in scored[:3]]

    if best_score < min_score:
        return {
            'matched': False,
            'score': best_score,
            'answer': _FALLBACK[lang],
            'suggestions': top_suggestions,
            'lang': lang,
            'verified': False,
        }

    return {
        'matched': True,
        'id': best_entry['id'],
        'category': best_entry.get('category', ''),
        'question': best_entry['question'][lang],
        'answer': best_entry['answer'][lang],
        'score': best_score,
        'suggestions': top_suggestions,
        'source': best_entry.get('source', ''),
        'verified': bool(best_entry.get('verified', False)),
        'lang': lang,
    }


def get_questions(lang='en', limit=8):
    lang = _normalize_lang(lang)
    kb = load_kb()
    entries = kb.get('entries', [])
    return [
        {
            'id': e['id'],
            'category': e.get('category', ''),
            'question': e['question'][lang],
        }
        for e in entries[:limit]
    ]
