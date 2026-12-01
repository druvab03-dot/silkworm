from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/accounts/', include('accounts.urls')),
    path('api/disease/', include('disease_detection.urls')),
    path('api/farm/', include('farm_management.urls')),
    path('api/treatment/', include('treatment.urls')),
    path('api/market/', include('market_prices.urls')),
    path('api/chat/', include('chatbot.urls')),
    path('api/chatbot/', include('chatbot.v2_urls')),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)