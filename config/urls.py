from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import render
from django.http import JsonResponse
from accounts.views import dashboard_view


def landing(request):
    return render(request, 'landing.html')


def health_check(request):
    return JsonResponse({'status': 'ok', 'app': 'BulkSMS Nigeria'})


urlpatterns = [
    path('', landing, name='landing'),
    path('health/', health_check, name='health_check'),
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),
    path('billing/', include('billing.urls')),
    path('messaging/', include('messaging.urls')),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('', include('allauth.urls')),
]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
