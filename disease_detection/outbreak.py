"""
outbreak.py – Anonymised outbreak geotagging & aggregation (Phase 8).

Privacy rules:
  - Never returns farmer names, usernames, user IDs, or report IDs.
  - Never returns exact individual coordinates (area centroids rounded to 2 decimals ~1 km).
  - Hides any area with fewer than settings.OUTBREAK_MIN_COUNT (default 3) diseased detections.
"""
from datetime import timedelta
from django.conf import settings
from django.utils import timezone

from market_prices.geocode import geocode_place
from market_prices.models import FarmerLocation
from .models import DiseaseReport

SUPPORTED_LANGS = ('en', 'kn', 'hi')

_PRIVACY_NOTICE = {
    'en': 'Privacy protected: only village/taluk totals with at least {min_count} diseased reports in the last {days} days are shown. No farmer names or exact locations are shared.',
    'kn': 'ಗೌಪ್ಯತೆ ರಕ್ಷಿತ: ಕಳೆದ {days} ದಿನಗಳಲ್ಲಿ ಕನಿಷ್ಠ {min_count} ರೋಗ ವರದಿಗಳಿರುವ ಗ್ರಾಮ/ತಾಲೂಕು ಒಟ್ಟು ಸಂಖ್ಯೆಗಳನ್ನು ಮಾತ್ರ ತೋರಿಸಲಾಗಿದೆ. ಯಾವುದೇ ರೈತರ ಹೆಸರು ಅಥವಾ ನಿಖರ ಸ್ಥಳವನ್ನು ಹಂಚಿಕೊಳ್ಳಲಾಗುವುದಿಲ್ಲ.',
    'hi': 'गोपनीयता सुरक्षित: पिछले {days} दिनों में कम से कम {min_count} रोग रिपोर्ट वाले गाँव/तालुका के कुल आँकड़े ही दिखाए जाते हैं। किसी भी किसान का नाम या सटीक स्थान साझा नहीं किया जाता।',
}

_NO_DATA_MSG = {
    'en': 'No area meets the minimum reporting threshold yet.',
    'kn': 'ಕನಿಷ್ಠ ವರದಿ ಮಿತಿಯನ್ನು ತಲುಪಿದ ಪ್ರದೇಶಗಳು ಇನ್ನೂ ಇಲ್ಲ.',
    'hi': 'अभी तक कोई क्षेत्र न्यूनतम रिपोर्ट सीमा तक नहीं पहुँचा है।',
}


def _normalize_lang(lang):
    return lang if lang in SUPPORTED_LANGS else 'en'


def resolve_farmer_geotag(farmer, area_override=None):
    """
    Resolve (village_or_taluk, latitude, longitude) from FarmerLocation,
    FarmerProfile, or Nominatim geocoder (never raises).
    """
    if farmer is None or not getattr(farmer, 'is_authenticated', False):
        return None, None, None

    area = (area_override or '').strip() or None
    lat = None
    lng = None

    try:
        loc = FarmerLocation.objects.filter(farmer=farmer).first()
    except Exception:
        loc = None

    if loc is not None:
        if not area and loc.village:
            area = loc.village.strip() or None
        if loc.latitude is not None and loc.longitude is not None:
            if area_override is None or (loc.village and loc.village.strip().lower() == (area or '').lower()):
                lat = float(loc.latitude)
                lng = float(loc.longitude)

    if not area:
        prof_village = (getattr(farmer, 'village', '') or '').strip()
        prof_district = (getattr(farmer, 'district', '') or '').strip()
        area = prof_village or prof_district or None

    if area and (lat is None or lng is None):
        try:
            coords = geocode_place(area, timeout=2)
            if coords is not None:
                lat, lng = float(coords[0]), float(coords[1])
        except Exception:
            pass

    return area, lat, lng


def _geotag_on_pre_save(sender, instance, **kwargs):
    """Auto-populate nullable geo fields on new DiseaseReport creation if unset."""
    if instance.pk is not None:
        return
    if instance.village_or_taluk or instance.latitude is not None or instance.longitude is not None:
        return
    try:
        area, lat, lng = resolve_farmer_geotag(instance.farmer)
        if area:
            instance.village_or_taluk = area
        if lat is not None and lng is not None:
            instance.latitude = lat
            instance.longitude = lng
    except Exception:
        pass


def connect_signals():
    from django.db.models.signals import pre_save
    pre_save.connect(_geotag_on_pre_save, sender=DiseaseReport, dispatch_uid='disease_detection_outbreak_geotag')


def _classify_intensity(count, min_count):
    if count >= max(min_count + 7, 10):
        return 'high'
    if count >= max(min_count + 2, 5):
        return 'medium'
    return 'low'


def _farmer_areas(farmer):
    if farmer is None or not getattr(farmer, 'is_authenticated', False):
        return []
    candidates = []
    try:
        loc = FarmerLocation.objects.filter(farmer=farmer).first()
        if loc and loc.village:
            candidates.append(loc.village.strip().lower())
    except Exception:
        pass
    for attr in ('village', 'district'):
        val = (getattr(farmer, attr, '') or '').strip().lower()
        if val and val not in candidates:
            candidates.append(val)
    return candidates


def get_outbreak_summary(farmer=None, lang='en'):
    """
    Aggregate diseased detections over the last OUTBREAK_WINDOW_DAYS, grouped by
    village_or_taluk. Hides groups < OUTBREAK_MIN_COUNT and strips all PII/exact coords.
    """
    lang = _normalize_lang(lang)
    window_days = int(getattr(settings, 'OUTBREAK_WINDOW_DAYS', 30))
    min_count = int(getattr(settings, 'OUTBREAK_MIN_COUNT', 3))
    cutoff = timezone.now() - timedelta(days=window_days)

    reports = (
        DiseaseReport.objects
        .filter(created_at__gte=cutoff)
        .exclude(predicted_disease__in=['healthy', 'unknown'])
        .exclude(village_or_taluk__isnull=True)
        .exclude(village_or_taluk__exact='')
        .values('village_or_taluk', 'latitude', 'longitude')
    )

    groups = {}
    for row in reports:
        raw_area = (row['village_or_taluk'] or '').strip()
        if not raw_area:
            continue
        key = raw_area.lower()
        grp = groups.setdefault(key, {
            'area': raw_area,
            'count': 0,
            'lats': [],
            'lngs': [],
        })
        grp['count'] += 1
        if row['latitude'] is not None and row['longitude'] is not None:
            grp['lats'].append(float(row['latitude']))
            grp['lngs'].append(float(row['longitude']))

    areas = []
    for grp in groups.values():
        if grp['count'] < min_count:
            continue
        center = None
        if grp['lats'] and grp['lngs']:
            # Aggregated across >= min_count reports and rounded to ~1 km precision
            center = {
                'lat': round(sum(grp['lats']) / len(grp['lats']), 2),
                'lng': round(sum(grp['lngs']) / len(grp['lngs']), 2),
            }
        areas.append({
            'area': grp['area'],
            'count': grp['count'],
            'intensity': _classify_intensity(grp['count'], min_count),
            'area_center': center,
        })

    areas.sort(key=lambda a: (-a['count'], a['area'].lower()))

    farmer_terms = _farmer_areas(farmer)
    nearby_areas = []
    if farmer_terms:
        for a in areas:
            a_low = a['area'].lower()
            if any(term == a_low or term in a_low or a_low in term for term in farmer_terms):
                nearby_areas.append(a['area'])

    return {
        'lang': lang,
        'window_days': window_days,
        'min_count': min_count,
        'areas': areas,
        'nearby_alert': len(nearby_areas) > 0,
        'nearby_areas': nearby_areas,
        'privacy_notice': _PRIVACY_NOTICE[lang].format(min_count=min_count, days=window_days),
        'message': '' if areas else _NO_DATA_MSG[lang],
    }
