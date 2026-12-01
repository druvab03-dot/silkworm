"""
rearing_guide_views.py – Phase 9 rearing roadmap & daily/upcoming task reminders.
GET api/farm/rearing-guide/?stage=egg&batch_start_date=YYYY-MM-DD&lang=en|kn|hi
Additive only; does not modify RearingSchedule or existing endpoints.
"""
import json
from datetime import date, timedelta
from pathlib import Path

from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

ROADMAP_FILE = Path(__file__).resolve().parent / 'data' / 'rearing_roadmap.json'
_ROADMAP_CACHE = None

SUPPORTED_LANGS = ('en', 'kn', 'hi')
STAGE_ALIASES = {
    'instar1': 'instar_1',
    'instar2': 'instar_2',
    'instar3': 'instar_3',
    'instar4': 'instar_4',
    'instar5': 'instar_5',
}


def load_roadmap_data():
    global _ROADMAP_CACHE
    if _ROADMAP_CACHE is None:
        with open(ROADMAP_FILE, 'r', encoding='utf-8') as f:
            _ROADMAP_CACHE = json.load(f)
    return _ROADMAP_CACHE


def _normalize_lang(lang):
    return lang if lang in SUPPORTED_LANGS else 'en'


def _normalize_stage(stage):
    if not stage:
        return 'egg'
    s = stage.strip().lower()
    return STAGE_ALIASES.get(s, s)


def _loc(obj, lang):
    if isinstance(obj, dict):
        return obj.get(lang, obj.get('en', ''))
    return obj


def _serialize_stage(stage, lang, today_stage_id=None):
    feeding = stage.get('feeding', {})
    return {
        'id': stage['id'],
        'name': _loc(stage['name'], lang),
        'typical_duration_days': stage['typical_duration_days'],
        'temperature_range': stage['temperature_range'],
        'humidity_range': stage['humidity_range'],
        'feeding': {
            'feeds_per_day': feeding.get('feeds_per_day', 0),
            'leaf_guidance': _loc(feeding.get('leaf_guidance', {}), lang),
        },
        'moulting_care': _loc(stage['moulting_care'], lang),
        'spraying_disinfection_schedule': _loc(stage['spraying_disinfection_schedule'], lang),
        'bed_cleaning_schedule': _loc(stage['bed_cleaning_schedule'], lang),
        'dos': _loc(stage['dos'], lang),
        'donts': _loc(stage['donts'], lang),
        'common_risks': _loc(stage['common_risks'], lang),
        'disease_check_timing': _loc(stage['disease_check_timing'], lang),
        'next_stage': stage.get('next_stage'),
        'is_today': (stage['id'] == today_stage_id),
        'source': stage.get('source', ''),
        'verified': bool(stage.get('verified', False)),
    }


class RearingGuideV2View(APIView):
    """GET api/farm/rearing-guide/?stage=egg&batch_start_date=YYYY-MM-DD&lang=en|kn|hi"""
    permission_classes = (AllowAny,)

    def get(self, request):
        data = load_roadmap_data()
        lang = _normalize_lang(request.query_params.get('lang', 'en'))
        stages = data.get('stages', [])
        stage_ids = [s['id'] for s in stages]

        req_stage = _normalize_stage(request.query_params.get('stage', 'egg'))
        if req_stage not in stage_ids:
            return Response(
                {'error': f'Invalid stage. Choose from: {stage_ids}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        start_date_raw = request.query_params.get('batch_start_date')
        today = timezone.localdate()
        current_day = 1
        today_stage_id = req_stage

        if start_date_raw:
            try:
                start_dt = date.fromisoformat(start_date_raw)
            except ValueError:
                return Response(
                    {'error': 'batch_start_date must be YYYY-MM-DD.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            current_day = max(1, (today - start_dt).days + 1)

            # Determine Today stage by accumulating typical_duration_days from start_date
            elapsed = 0
            today_stage_id = stages[-1]['id']
            for s in stages:
                elapsed += int(s['typical_duration_days'])
                if current_day <= elapsed:
                    today_stage_id = s['id']
                    break

        start_idx = stage_ids.index(req_stage)
        roadmap = [_serialize_stage(s, lang, today_stage_id=today_stage_id) for s in stages[start_idx:]]

        today_stage_obj = next((s for s in stages if s['id'] == today_stage_id), stages[0])
        today_ser = _serialize_stage(today_stage_obj, lang, today_stage_id=today_stage_id)

        daily_tasks = {
            'stage_id': today_ser['id'],
            'stage_name': today_ser['name'],
            'feeds_per_day': today_ser['feeding']['feeds_per_day'],
            'leaf_guidance': today_ser['feeding']['leaf_guidance'],
            'bed_cleaning': today_ser['bed_cleaning_schedule'],
            'disease_check': today_ser['disease_check_timing'],
            'spraying_disinfection': today_ser['spraying_disinfection_schedule'],
        }

        today_idx = stage_ids.index(today_stage_id)
        upcoming_tasks = []
        day_cursor = current_day
        for s in stages[today_idx + 1:]:
            upcoming_tasks.append({
                'stage_id': s['id'],
                'stage_name': _loc(s['name'], lang),
                'estimated_day': day_cursor + int(today_stage_obj['typical_duration_days']) if s == stages[today_idx + 1] else day_cursor,
                'moulting_care': _loc(s['moulting_care'], lang),
                'bed_cleaning': _loc(s['bed_cleaning_schedule'], lang),
            })
            day_cursor += int(s['typical_duration_days'])

        return Response({
            'lang': lang,
            'selected_stage': req_stage,
            'batch_start_date': start_date_raw or None,
            'current_day': current_day,
            'today_stage': today_stage_id,
            'daily_tasks': daily_tasks,
            'upcoming_tasks': upcoming_tasks,
            'roadmap': roadmap,
            'source': data.get('source', ''),
            'verified': bool(data.get('verified', False)),
            'disclaimer': _loc(data.get('disclaimer', {}), lang),
        }, status=status.HTTP_200_OK)
