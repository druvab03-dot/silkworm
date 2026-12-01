"""
forecast.py – Pure-numpy 7-day cocoon price forecast with backtest MAE (Phase 7).

Methods compared via holdout backtest (last 7 days):
  - moving_average
  - linear_trend
  - exponential_smoothing

Never fabricates forecasts when stored history < settings.MIN_PRICE_HISTORY_DAYS.
"""
from datetime import timedelta
import numpy as np
from django.conf import settings
from django.db.models import Avg
from django.utils import timezone

from .geocode import haversine_km
from .models import CocoonPrice, FarmerLocation, Market

FORECAST_HORIZON_DAYS = 7
BACKTEST_HOLDOUT_DAYS = 7
SUPPORTED_LANGS = ('en', 'kn', 'hi')

_NOT_ENOUGH_MSG = {
    'en': 'Not enough price history to forecast yet (need at least {min_days} days, found {count}).',
    'kn': 'ಮುನ್ಸೂಚನೆ ನೀಡಲು ಸಾಕಷ್ಟು ಬೆಲೆ ಇತಿಹಾಸ ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ (ಕನಿಷ್ಠ {min_days} ದಿನಗಳು ಅಗತ್ಯ, {count} ದಿನಗಳು ಮಾತ್ರ ಇವೆ).',
    'hi': 'पूर्वानुमान के लिए अभी पर्याप्त भाव इतिहास उपलब्ध नहीं है (कम से कम {min_days} दिन आवश्यक हैं, {count} दिन मिले)।',
}

_DISCLAIMER = {
    'en': 'Statistical estimate from stored history only; actual market prices may vary.',
    'kn': 'ಸಂಗ್ರಹಿಸಿದ ಇತಿಹಾಸದಿಂದ ಮಾತ್ರ ಅಂಕಿಅಂಶಗಳ ಅಂದಾಜು; ನಿಜವಾದ ಮಾರುಕಟ್ಟೆ ಬೆಲೆಗಳು ಬದಲಾಗಬಹುದು.',
    'hi': 'केवल संग्रहीत इतिहास से सांख्यिकीय अनुमान; वास्तविक बाज़ार भाव भिन्न हो सकते हैं।',
}


def _normalize_lang(lang):
    return lang if lang in SUPPORTED_LANGS else 'en'


def forecast_moving_average(values, horizon):
    """Mean of the trailing window (up to 7 days) projected across the horizon."""
    arr = np.asarray(values, dtype=np.float64)
    window = min(7, len(arr))
    avg = max(0.0, float(np.mean(arr[-window:])))
    return np.full(horizon, avg, dtype=np.float64)


def forecast_linear_trend(values, horizon):
    """Ordinary least-squares linear trend over time index, clamped at >= 0."""
    arr = np.asarray(values, dtype=np.float64)
    n = len(arr)
    if n < 2:
        return np.full(horizon, max(0.0, float(arr[-1])), dtype=np.float64)
    t = np.arange(n, dtype=np.float64)
    slope, intercept = np.polyfit(t, arr, 1)
    future_t = np.arange(n, n + horizon, dtype=np.float64)
    preds = slope * future_t + intercept
    return np.maximum(0.0, preds)


def forecast_exponential_smoothing(values, horizon, alpha=0.3):
    """Simple exponential smoothing (SES) with flat level projection."""
    arr = np.asarray(values, dtype=np.float64)
    level = float(arr[0])
    for val in arr[1:]:
        level = alpha * float(val) + (1.0 - alpha) * level
    level = max(0.0, level)
    return np.full(horizon, level, dtype=np.float64)


METHODS = {
    'moving_average': forecast_moving_average,
    'linear_trend': forecast_linear_trend,
    'exponential_smoothing': forecast_exponential_smoothing,
}


def run_forecast_series(dates, prices, horizon=FORECAST_HORIZON_DAYS, holdout=BACKTEST_HOLDOUT_DAYS):
    """
    Backtest all 3 numpy methods by holding out the last `holdout` days,
    pick the lowest MAE method, then refit on all `prices` for `horizon` days.
    """
    arr = np.asarray(prices, dtype=np.float64)
    n = len(arr)
    eff_holdout = holdout if n > holdout + 2 else max(1, n // 3)

    train = arr[:-eff_holdout]
    test = arr[-eff_holdout:]

    method_maes = {}
    for name, fn in METHODS.items():
        preds = fn(train, eff_holdout)
        mae = float(np.mean(np.abs(test - preds)))
        method_maes[name] = round(max(0.0, mae), 2)

    chosen_method = min(method_maes, key=lambda k: (method_maes[k], k))
    best_mae = method_maes[chosen_method]

    final_preds = METHODS[chosen_method](arr, horizon)
    last_date = dates[-1]
    forecast_points = [
        {
            'day': idx + 1,
            'date': str(last_date + timedelta(days=idx + 1)),
            'predicted_price': round(float(final_preds[idx]), 2),
        }
        for idx in range(horizon)
    ]

    return {
        'chosen_method': chosen_method,
        'backtest_mae': best_mae,
        'method_maes': method_maes,
        'holdout_days': eff_holdout,
        'forecast': forecast_points,
    }


def _fetch_history_series(cocoon_type, market_id=None):
    """Fetch ordered (date, price) points from stored CocoonPrice rows."""
    today = timezone.localdate()
    qs = CocoonPrice.objects.filter(
        cocoon_type=cocoon_type,
        market__is_active=True,
        date__lte=today,
    )
    if market_id is not None:
        qs = qs.filter(market_id=market_id)
        rows = list(qs.order_by('date').values('date', 'price_per_kg'))
        return [(r['date'], float(r['price_per_kg'])) for r in rows]

    daily = (
        qs.values('date')
        .annotate(avg_price=Avg('price_per_kg'))
        .order_by('date')
    )
    return [(r['date'], float(r['avg_price'])) for r in daily]


def _best_market_and_day(cocoon_type, farmer):
    """
    Optional Step 5 helper: combine per-market 7-day forecast with FarmerLocation
    travel cost to suggest best market & day. Returns None if no market has enough history.
    """
    min_days = int(getattr(settings, 'MIN_PRICE_HISTORY_DAYS', 14))
    farmer_loc = FarmerLocation.objects.filter(farmer=farmer).first() if farmer and farmer.is_authenticated else None
    has_farmer_coords = bool(
        farmer_loc
        and farmer_loc.latitude is not None
        and farmer_loc.longitude is not None
    )

    best_suggestion = None
    for market in Market.objects.filter(is_active=True).order_by('name'):
        series = _fetch_history_series(cocoon_type, market_id=market.pk)
        if len(series) < min_days:
            continue

        dates = [pt[0] for pt in series]
        prices = [pt[1] for pt in series]
        fc = run_forecast_series(dates, prices)

        dist_km = None
        travel_cost_per_kg = 0.0
        if (
            has_farmer_coords
            and market.latitude is not None
            and market.longitude is not None
        ):
            dist_km = round(
                haversine_km(
                    farmer_loc.latitude,
                    farmer_loc.longitude,
                    market.latitude,
                    market.longitude,
                ),
                2,
            )
            load_kg = max(1, int(farmer_loc.typical_load_kg or 50))
            travel_cost_per_kg = round(
                (2.0 * dist_km * float(farmer_loc.cost_per_km)) / load_kg,
                2,
            )

        for pt in fc['forecast']:
            net_price = (
                round(pt['predicted_price'] - travel_cost_per_kg, 2)
                if dist_km is not None else None
            )
            rank_score = net_price if net_price is not None else pt['predicted_price']
            if best_suggestion is None or rank_score > best_suggestion['_rank_score']:
                best_suggestion = {
                    '_rank_score': rank_score,
                    'market_id': market.pk,
                    'market_name': market.name,
                    'district': market.district,
                    'date': pt['date'],
                    'day': pt['day'],
                    'predicted_price': pt['predicted_price'],
                    'distance_km': dist_km,
                    'travel_cost_per_kg': travel_cost_per_kg if dist_km is not None else None,
                    'net_predicted_price': net_price,
                    'chosen_method': fc['chosen_method'],
                    'backtest_mae': fc['backtest_mae'],
                }

    if best_suggestion is not None:
        best_suggestion.pop('_rank_score', None)
    return best_suggestion


def compute_forecast(cocoon_type, market_id=None, lang='en', farmer=None):
    """
    Compute 7-day forecast for (market_id, cocoon_type), or status='not_enough_history'
    if fewer than settings.MIN_PRICE_HISTORY_DAYS points exist.
    """
    lang = _normalize_lang(lang)
    min_days = int(getattr(settings, 'MIN_PRICE_HISTORY_DAYS', 14))

    market_name = None
    if market_id is not None:
        market = Market.objects.filter(pk=market_id, is_active=True).first()
        market_name = market.name if market else None

    series = _fetch_history_series(cocoon_type, market_id=market_id)
    count = len(series)

    if count < min_days:
        msgs = {
            code: tpl.format(min_days=min_days, count=count)
            for code, tpl in _NOT_ENOUGH_MSG.items()
        }
        return {
            'status': 'not_enough_history',
            'market_id': market_id,
            'market_name': market_name,
            'cocoon_type': cocoon_type,
            'chosen_method': None,
            'backtest_mae': None,
            'method_maes': None,
            'history_points': count,
            'min_history_days': min_days,
            'history': [
                {'date': str(d), 'price': round(p, 2)}
                for d, p in series
            ],
            'forecast': [],
            'best_market_and_day': None,
            'message': msgs[lang],
            'message_en': msgs['en'],
            'message_kn': msgs['kn'],
            'message_hi': msgs['hi'],
        }

    dates = [pt[0] for pt in series]
    prices = [pt[1] for pt in series]
    fc = run_forecast_series(dates, prices)
    suggestion = _best_market_and_day(cocoon_type, farmer)

    return {
        'status': 'ok',
        'market_id': market_id,
        'market_name': market_name,
        'cocoon_type': cocoon_type,
        'chosen_method': fc['chosen_method'],
        'backtest_mae': fc['backtest_mae'],
        'method_maes': fc['method_maes'],
        'holdout_days': fc['holdout_days'],
        'history_points': count,
        'min_history_days': min_days,
        'history': [
            {'date': str(d), 'price': round(p, 2)}
            for d, p in series[-14:]
        ],
        'forecast': fc['forecast'],
        'best_market_and_day': suggestion,
        'disclaimer': _DISCLAIMER[lang],
    }
