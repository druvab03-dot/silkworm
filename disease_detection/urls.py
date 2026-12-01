from django.urls import path
from .views import DiseaseDetectionView, DiseaseHistoryView
from .v2_views import DetectV2View, RefineDiseaseView
from .outbreak_views import OutbreakSummaryView

urlpatterns = [
    path('detect/', DiseaseDetectionView.as_view(), name='detect'),
    path('history/', DiseaseHistoryView.as_view(), name='history'),
    path('detect-v2/', DetectV2View.as_view(), name='detect-v2'),  # Phase 1
    path('refine/', RefineDiseaseView.as_view(), name='refine'),    # Phase 2
    path('outbreak-summary/', OutbreakSummaryView.as_view(), name='outbreak-summary'),  # Phase 8
]