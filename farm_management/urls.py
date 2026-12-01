from django.urls import path
from .views import (
    RearingScheduleListCreateView,
    RearingScheduleDetailView,
    UpdateStageView,
    FarmDashboardView
)
from .guide_views import GuideView
from .advice_v2_views import HarvestAdviceV2View
from .rearing_guide_views import RearingGuideV2View

urlpatterns = [
    path('dashboard/', FarmDashboardView.as_view(), name='dashboard'),
    path('schedules/', RearingScheduleListCreateView.as_view(), name='schedules'),
    path('schedules/<int:pk>/', RearingScheduleDetailView.as_view(), name='schedule-detail'),
    path('schedules/<int:pk>/update-stage/', UpdateStageView.as_view(), name='update-stage'),
    path('guide/', GuideView.as_view(), name='rearing_guide'),
    path('harvest-advice-v2/', HarvestAdviceV2View.as_view(), name='harvest-advice-v2'),
    path('rearing-guide/', RearingGuideV2View.as_view(), name='rearing-guide-v2'),
]