from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.parsers import MultiPartParser, FormParser
from .models import DiseaseReport
from .serializers import DiseaseReportSerializer
from .yolo_detector import detect_yolo

_MODEL_ERROR_MSGS = {
    'en': 'AI model could not be loaded on this computer',
    'kn': 'ಈ ಕಂಪ್ಯೂಟರ್‌ನಲ್ಲಿ AI ಮಾಡೆಲ್ ಅನ್ನು ಲೋಡ್ ಮಾಡಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ',
    'hi': 'इस कंप्यूटर पर AI मॉडल लोड नहीं किया जा सका',
}

# ── Treatment Guide ──────────────────────────────────────
TREATMENT_GUIDE = {
    'healthy': {
        'status':           '✅ Healthy',
        'message':          'Your silkworm is healthy!',
        'treatment':        'Continue regular care. Maintain temperature 24-28°C and humidity 70-85%. Feed fresh mulberry leaves 3-4 times daily. Keep rearing trays clean.',
        'immediate_action': 'immediate_healthy', 
        'severity':         'none',
    },
    'diseased': {
        'status':           '⚠️ Disease Detected',
        'message':          'Disease symptoms detected in your silkworm!',
        'treatment':        'Immediately isolate the affected silkworms. Disinfect rearing equipment with bleach solution. Check for specific symptoms and consult sericulture officer.',
        'immediate_action': 'immediate_diseased',
        'severity': 'high',
    },
}


def predict_disease(image_path):
    try:
        yolo_res = detect_yolo(image_path)
        label = yolo_res['label']
        conf = yolo_res['confidence']
        top_class = yolo_res['top_class']
        boxes = yolo_res['boxes']

        if label == 'not_silkworm':
            return {
                'disease':          'not_silkworm',
                'confidence':       0.0,
                'top_class':        None,
                'boxes':            0,
                'status':           '🔍 Not a Silkworm',
                'message':          'No silkworm detected in this image.',
                'treatment':        'Please upload a clear photo of a silkworm.',
                'immediate_action': '',
                'severity':         'none',
                'all_predictions': {
                    'diseased': 0.0,
                    'healthy':  0.0,
                }
            }

        guide = TREATMENT_GUIDE.get(label, TREATMENT_GUIDE['diseased'])
        return {
            'disease':          label,
            'confidence':       conf,
            'top_class':        top_class,
            'boxes':            boxes,
            'status':           guide['status'],
            'message':          guide['message'],
            'treatment':        guide['treatment'],
            'immediate_action': guide['immediate_action'],
            'severity':         guide['severity'],
            'all_predictions': {
                'diseased': conf if label == 'diseased' else 0.0,
                'healthy':  conf if label == 'healthy' else 0.0,
            }
        }

    except Exception as e:
        return {
            'disease':          'unknown',
            'confidence':       0.0,
            'status':           '❌ Error',
            'message':          _MODEL_ERROR_MSGS['en'],
            'treatment':        'Please try again later.',
            'immediate_action': '',
            'severity':         'unknown',
            'error':            str(e)
        }


class DiseaseDetectionView(APIView):
    permission_classes = (IsAuthenticated,)
    parser_classes     = (MultiPartParser, FormParser)

    def post(self, request):
        if 'image' not in request.FILES:
            return Response(
                {'error': 'Please upload an image'},
                status=status.HTTP_400_BAD_REQUEST
            )

        image_file = request.FILES['image']
        allowed    = ['image/jpeg', 'image/png', 'image/jpg']

        if image_file.content_type not in allowed:
            return Response(
                {'error': 'Only JPG and PNG images allowed'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Save image and create report
        report = DiseaseReport(
            farmer               = request.user,
            image                = image_file,
            predicted_disease    = 'healthy',
            confidence_score     = 0.0,
            treatment_suggestion = ''
        )
        report.save()

        # Run ML prediction
        result = predict_disease(report.image.path)

        if result.get('disease') == 'unknown':
            return Response({
                'error': 'model_unavailable',
                'message': _MODEL_ERROR_MSGS['en'],
                'message_en': _MODEL_ERROR_MSGS['en'],
                'message_kn': _MODEL_ERROR_MSGS['kn'],
                'message_hi': _MODEL_ERROR_MSGS['hi'],
            }, status=status.HTTP_503_SERVICE_UNAVAILABLE)

        # Update report with results
        report.predicted_disease    = result['disease']
        report.confidence_score     = result['confidence']
        report.treatment_suggestion = result['treatment']
        report.save()

        return Response({
            'message': 'Disease detection complete!',
            'result': {
                'disease':          result['disease'],
                'status':           result['status'],
                'confidence':       f"{result['confidence']}%",
                'treatment':        result['treatment'],
                'immediate_action': result.get('immediate_action', ''),
                'severity':         result['severity'],
                'image_url':        request.build_absolute_uri(report.image.url),
                'report_id':        report.id,
                'timestamp':        report.created_at,
                'all_predictions':  result.get('all_predictions', {}),
            }
        }, status=status.HTTP_200_OK)


class DiseaseHistoryView(generics.ListAPIView):
    permission_classes = (IsAuthenticated,)
    serializer_class   = DiseaseReportSerializer

    def get_queryset(self):
        return DiseaseReport.objects.filter(
            farmer=self.request.user
        ).order_by('-created_at')