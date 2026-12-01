"""
v2_views.py – DetectV2View: api/disease/detect-v2/
             RefineDiseaseView: api/disease/refine/
Does NOT touch DiseaseDetectionView or predict_disease.
"""
import os
import json
import tempfile
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework import status as drf_status
from .models import DiseaseReport
from . import pipeline
from . import fusion
from . import outbreak


class DetectV2View(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        image = request.FILES.get('image')
        if not image:
            return Response({'error': 'No image provided'}, status=drf_status.HTTP_400_BAD_REQUEST)

        lang = request.data.get('lang', 'en')
        symptoms_raw = request.data.get('symptoms', [])
        if isinstance(symptoms_raw, str):
            try:
                symptoms = json.loads(symptoms_raw)
            except Exception:
                symptoms = [s.strip() for s in symptoms_raw.split(',') if s.strip()]
        elif isinstance(symptoms_raw, list):
            symptoms = symptoms_raw
        else:
            symptoms = []

        suffix = os.path.splitext(image.name)[1] or '.jpg'
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            for chunk in image.chunks():
                tmp.write(chunk)
            tmp_path = tmp.name

        try:
            result = pipeline.run(tmp_path, lang=lang, symptoms=symptoms)
        finally:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass

        payload = result['payload']

        if result['status'] == 'error':
            return Response(payload, status=drf_status.HTTP_503_SERVICE_UNAVAILABLE)

        if result['status'] in ('retake', 'not_silkworm'):
            return Response(payload, status=drf_status.HTTP_200_OK)

        report_id = None
        area_name = None
        try:
            image.seek(0)
            pred_disease = 'healthy' if payload.get('disease') == 'healthy' else (payload.get('possible_disease') or {}).get('id', 'diseased')
            area_override = request.data.get('village_or_taluk')
            area_name, lat, lng = outbreak.resolve_farmer_geotag(request.user, area_override=area_override)
            report = DiseaseReport.objects.create(
                farmer=request.user,
                image=image,
                predicted_disease=pred_disease,
                confidence_score=payload.get('confidence', 0.0),
                treatment_suggestion=payload.get('treatment', ''),
                village_or_taluk=area_name,
                latitude=lat,
                longitude=lng,
            )
            report_id = report.pk
            area_name = report.village_or_taluk
        except Exception:
            pass

        payload['report_id'] = report_id
        if area_name:
            payload['village_or_taluk'] = area_name
        return Response(payload, status=drf_status.HTTP_200_OK)


class RefineDiseaseView(APIView):
    """
    POST api/disease/refine/
    Input: { report_id, symptoms: [...], lang: 'en'|'kn'|'hi' }
    Only the report owner may refine it.
    """
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def post(self, request):
        report_id = request.data.get('report_id')
        if not report_id:
            return Response({'error': 'report_id is required'}, status=drf_status.HTTP_400_BAD_REQUEST)

        try:
            report = DiseaseReport.objects.get(pk=report_id)
        except DiseaseReport.DoesNotExist:
            return Response({'error': 'Report not found'}, status=drf_status.HTTP_404_NOT_FOUND)

        if report.farmer != request.user:
            return Response({'error': 'Not authorized to refine this report'}, status=drf_status.HTTP_403_FORBIDDEN)

        symptoms_raw = request.data.get('symptoms', [])
        if isinstance(symptoms_raw, str):
            try:
                symptoms = json.loads(symptoms_raw)
            except Exception:
                symptoms = [s.strip() for s in symptoms_raw.split(',') if s.strip()]
        elif isinstance(symptoms_raw, list):
            symptoms = symptoms_raw
        else:
            symptoms = []

        lang = request.data.get('lang', 'en')
        diseased_prob = float(report.confidence_score or 80.0)

        fusion_result = fusion.compute_fusion(diseased_prob=diseased_prob, symptoms=symptoms, lang=lang)

        # Update report with refined disease
        try:
            top_id = fusion_result['possible_disease']['id']
            report.predicted_disease = top_id
            if fusion_result.get('precautions'):
                report.treatment_suggestion = '; '.join(fusion_result['precautions'])
            report.save(update_fields=['predicted_disease', 'treatment_suggestion'])
        except Exception:
            pass

        return Response({
            'report_id': report.pk,
            'status': 'ok',
            'possible_disease': fusion_result['possible_disease'],
            'score': fusion_result['score'],
            'alternatives': fusion_result['alternatives'],
            'precautions': fusion_result['precautions'],
            'general_precautions': fusion_result['general_precautions'],
            'disclaimer': fusion_result['disclaimer'],
            'has_symptoms': fusion_result['has_symptoms']
        }, status=drf_status.HTTP_200_OK)
