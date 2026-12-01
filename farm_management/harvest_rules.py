"""
harvest_rules.py – Disease-aware harvest & market advice rule engine (Phase 6).

Combines:
  (a) farmer's batch stage and expected harvest date (RearingSchedule + HarvestAdvisoryView),
  (b) latest detection result (DiseaseReport),
  (c) net-price market ranking (using market_prices.views & market_prices.geocode helpers).

Additive only; does not modify existing harvest advisory or market views.
"""
import json
from pathlib import Path

from django.utils import timezone

from disease_detection.models import DiseaseReport
from market_prices.geocode import haversine_km
from market_prices.models import CocoonPrice, FarmerLocation
from market_prices.views import (
    HarvestAdvisoryView,
    get_recommendation,
    latest_best_price,
)
from .models import RearingSchedule

RULES_FILE = Path(__file__).resolve().parent / 'data' / 'harvest_rules.json'
_RULES_CACHE = None

SUPPORTED_LANGS = ('en', 'kn', 'hi')


def load_rules_data():
    """Load and cache harvest_rules.json."""
    global _RULES_CACHE
    if _RULES_CACHE is None:
        with open(RULES_FILE, 'r', encoding='utf-8') as f:
            _RULES_CACHE = json.load(f)
    return _RULES_CACHE


def _normalize_lang(lang):
    return lang if lang in SUPPORTED_LANGS else 'en'


def _get_latest_detection(farmer):
    """
    Return the farmer's latest valid DiseaseReport summary, or None-status dict.
    Excludes 'unknown' predictions (failed model loads).
    """
    report = (
        DiseaseReport.objects
        .filter(farmer=farmer)
        .exclude(predicted_disease='unknown')
        .order_by('-created_at')
        .first()
    )
    if report is None:
        return {
            'available': False,
            'status': 'none',
            'report_id': None,
            'predicted_disease': None,
            'confidence_score': None,
            'created_at': None,
        }

    pred = (report.predicted_disease or '').lower()
    det_status = 'healthy' if pred == 'healthy' else 'diseased'
    return {
        'available': True,
        'status': det_status,
        'report_id': report.pk,
        'predicted_disease': report.predicted_disease,
        'confidence_score': report.confidence_score,
        'created_at': report.created_at.isoformat() if report.created_at else None,
    }


def _build_market_ranking(cocoon_type, farmer):
    """
    Build market ranking for cocoon_type using latest_best_price() +
    get_recommendation() from market_prices.views and haversine_km() from
    market_prices.geocode when coordinates are available.
    Never invents coordinates or prices.
    """
    best, week_avg = latest_best_price(cocoon_type)
    recommendation = get_recommendation(
        best.price_per_kg if best else None,
        week_avg,
    )

    if best is None:
        return {
            'cocoon_type': cocoon_type,
            'ranking_basis': 'unavailable',
            'best_market': None,
            'nearest_market': None,
            'week_average': None,
            'recommendation': recommendation,
            'markets': [],
        }

    today = timezone.localdate()
    latest_date = best.date
    rows = list(
        CocoonPrice.objects
        .filter(
            cocoon_type=cocoon_type,
            market__is_active=True,
            date=latest_date,
            date__lte=today,
        )
        .select_related('market')
        .order_by('-price_per_kg')
    )

    farmer_loc = FarmerLocation.objects.filter(farmer=farmer).first()
    has_farmer_coords = bool(
        farmer_loc
        and farmer_loc.latitude is not None
        and farmer_loc.longitude is not None
    )

    ranked = []
    for row in rows:
        gross = float(row.price_per_kg)
        dist_km = None
        travel_cost_per_kg = None
        net_price = None

        if (
            has_farmer_coords
            and row.market.latitude is not None
            and row.market.longitude is not None
        ):
            dist_km = round(
                haversine_km(
                    farmer_loc.latitude,
                    farmer_loc.longitude,
                    row.market.latitude,
                    row.market.longitude,
                ),
                2,
            )
            load_kg = max(1, int(farmer_loc.typical_load_kg or 50))
            travel_cost_per_kg = round(
                (2.0 * dist_km * float(farmer_loc.cost_per_km)) / load_kg,
                2,
            )
            net_price = round(gross - travel_cost_per_kg, 2)

        ranked.append({
            'market_id': row.market_id,
            'market_name': row.market.name,
            'district': row.market.district,
            'location': row.market.location,
            'date': str(row.date),
            'price_per_kg': round(gross, 2),
            'distance_km': dist_km,
            'travel_cost_per_kg': travel_cost_per_kg,
            'net_price_per_kg': net_price,
        })

    has_net = any(item['net_price_per_kg'] is not None for item in ranked)
    if has_net:
        ranked.sort(
            key=lambda x: (
                x['net_price_per_kg'] is not None,
                x['net_price_per_kg'] if x['net_price_per_kg'] is not None else x['price_per_kg'],
                x['price_per_kg'],
            ),
            reverse=True,
        )
        ranking_basis = 'net_price'
    else:
        ranked.sort(key=lambda x: x['price_per_kg'], reverse=True)
        ranking_basis = 'gross_price'

    with_dist = [item for item in ranked if item['distance_km'] is not None]
    nearest_market = (
        min(with_dist, key=lambda x: (x['distance_km'], -x['price_per_kg']))
        if with_dist else None
    )

    return {
        'cocoon_type': cocoon_type,
        'ranking_basis': ranking_basis,
        'best_market': ranked[0] if ranked else None,
        'nearest_market': nearest_market,
        'week_average': round(float(week_avg), 2) if week_avg is not None else None,
        'recommendation': recommendation,
        'markets': ranked,
    }


def _match_rules(rules, lang, detection_status, is_near_harvest, market_rec_code, has_market_ranking):
    """Evaluate declarative rules from harvest_rules.json for one batch."""
    matched = []
    for rule in rules:
        cond = rule.get('condition', {})
        if cond.get('detection_status') != detection_status:
            continue
        if 'near_harvest' in cond and cond['near_harvest'] != is_near_harvest:
            continue
        if 'market_rec_code' in cond and cond['market_rec_code'] != market_rec_code:
            continue
        if 'has_market_ranking' in cond and cond['has_market_ranking'] != has_market_ranking:
            continue

        advice_map = rule.get('advice', {})
        matched.append({
            'id': rule['id'],
            'category': rule.get('category', 'info'),
            'severity': rule.get('severity', 'low'),
            'text': advice_map.get(lang, advice_map.get('en', '')),
            'source': rule.get('source', ''),
            'verified': bool(rule.get('verified', False)),
        })
    return matched


def compute_harvest_advice(request, lang='en', schedule_id=None):
    """
    Build disease-aware harvest advice for the authenticated farmer.
    Reuses HarvestAdvisoryView, latest_best_price, and get_recommendation.
    """
    lang = _normalize_lang(lang)
    rules_data = load_rules_data()
    rules = rules_data.get('rules', [])

    # Call existing HarvestAdvisoryView logic without modifying it
    advisory_resp = HarvestAdvisoryView().get(request)
    advisory_rows = advisory_resp.data if isinstance(advisory_resp.data, list) else []
    advisory_by_id = {row['batch_id']: row for row in advisory_rows}

    batches_qs = (
        RearingSchedule.objects
        .filter(farmer=request.user)
        .exclude(current_stage='harvested')
        .order_by('expected_harvest_date', 'batch_name')
    )
    if schedule_id is not None:
        batches_qs = batches_qs.filter(pk=schedule_id)

    batches = list(batches_qs)
    detection = _get_latest_detection(request.user)
    today = timezone.localdate()

    # Cache market rankings per cocoon type
    rankings_by_type = {}
    for b in batches:
        if b.cocoon_type not in rankings_by_type:
            rankings_by_type[b.cocoon_type] = _build_market_ranking(b.cocoon_type, request.user)

    batch_results = []
    flat_advice = []

    for batch in batches:
        adv_row = advisory_by_id.get(batch.pk)
        days_until_harvest = (
            adv_row['days_until_harvest']
            if adv_row is not None
            else (
                (batch.expected_harvest_date - today).days
                if batch.expected_harvest_date else None
            )
        )
        is_near_harvest = bool(
            adv_row is not None
            or batch.current_stage in HarvestAdvisoryView.NEAR_HARVEST_STAGES
            or (days_until_harvest is not None and 0 <= days_until_harvest <= HarvestAdvisoryView.ADVISORY_WINDOW_DAYS)
        )

        ranking_info = rankings_by_type[batch.cocoon_type]
        market_rec = ranking_info['recommendation']
        has_market_ranking = len(ranking_info['markets']) > 0

        matched_advice = _match_rules(
            rules=rules,
            lang=lang,
            detection_status=detection['status'],
            is_near_harvest=is_near_harvest,
            market_rec_code=market_rec.get('code', 'none'),
            has_market_ranking=has_market_ranking,
        )
        disease_advice = [a for a in matched_advice if a['category'] == 'disease']

        for item in matched_advice:
            flat_advice.append({
                'batch_id': batch.pk,
                'batch_name': batch.batch_name,
                **item,
            })

        batch_results.append({
            'batch_id': batch.pk,
            'batch_name': batch.batch_name,
            'current_stage': batch.current_stage,
            'cocoon_type': batch.cocoon_type,
            'expected_harvest_date': str(batch.expected_harvest_date) if batch.expected_harvest_date else None,
            'days_until_harvest': days_until_harvest,
            'is_near_harvest': is_near_harvest,
            'detection_status': detection['status'],
            'advice': matched_advice,
            'disease_advice': disease_advice,
            'market_recommendation': market_rec,
            'best_market': ranking_info['best_market'],
            'nearest_market': ranking_info['nearest_market'],
            'ranking_basis': ranking_info['ranking_basis'],
            'market_ranking': ranking_info['markets'],
        })

    # Primary market ranking returned at top-level as well
    if batch_results:
        primary_ranking = batch_results[0]['market_ranking']
        primary_basis = batch_results[0]['ranking_basis']
    else:
        default_ranking = _build_market_ranking('crossbreed', request.user)
        primary_ranking = default_ranking['markets']
        primary_basis = default_ranking['ranking_basis']

    disclaimer_map = rules_data.get('disclaimer', {})
    no_detection_msg = {
        'en': 'No recent detection scan found. Scan a silkworm photo on Detect Disease for disease-aware advice.',
        'kn': 'ಇತ್ತೀಚಿನ ರೋಗ ಪತ್ತೆ ಸ್ಕ್ಯಾನ್ ಕಂಡುಬಂದಿಲ್ಲ. ರೋಗ-ಆಧಾರಿತ ಸಲಹೆಗಾಗಿ ರೋಗ ಪತ್ತೆ ಪುಟದಲ್ಲಿ ಫೋಟೋ ಸ್ಕ್ಯಾನ್ ಮಾಡಿ.',
        'hi': 'कोई हालिया रोग पहचान स्कैन नहीं मिला। रोग-आधारित सलाह के लिए रोग पहचान पृष्ठ पर फ़ोटो स्कैन करें।',
    }
    no_batches_msg = {
        'en': 'No active batches yet. Add a rearing batch above to receive harvest advice.',
        'kn': 'ಇನ್ನೂ ಸಕ್ರಿಯ ತಂಡಗಳಿಲ್ಲ. ಕೊಯ್ಲು ಸಲಹೆ ಪಡೆಯಲು ಮೇಲೆ ಸಾಕಾಣಿಕೆ ತಂಡವನ್ನು ಸೇರಿಸಿ.',
        'hi': 'अभी तक कोई सक्रिय बैच नहीं है। कटाई सलाह पाने के लिए ऊपर एक पालन बैच जोड़ें।',
    }
    if not batch_results:
        status_message = no_batches_msg[lang]
    elif not detection['available']:
        status_message = no_detection_msg[lang]
    else:
        status_message = ''

    return {
        'lang': lang,
        'source': rules_data.get('source', ''),
        'verified': bool(rules_data.get('verified', False)),
        'disclaimer': disclaimer_map.get(lang, disclaimer_map.get('en', '')),
        'message': status_message,
        'latest_detection': detection,
        'batches': batch_results,
        'advice': flat_advice,
        'ranking_basis': primary_basis,
        'market_ranking': primary_ranking,
    }
