"""
SmartHire URL Configuration - Master URL Router
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.shortcuts import redirect

urlpatterns = [
    path('admin/', admin.site.urls),

    # Core pages
    path('', include('core.urls')),

    # Accounts (auth)
    path('', include('accounts.urls')),

    # Jobs
    path('jobs/', include('jobs.urls')),

    # Notifications
    path('notifications/', include('notifications.urls')),

    # DRF API
    path('api/', include('api.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
