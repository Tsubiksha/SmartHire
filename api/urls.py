"""
SmartHire - API URL Configuration
DRF Router + JWT endpoints
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView, TokenVerifyView
from api import views

router = DefaultRouter()
router.register(r'jobs', views.JobViewSet, basename='api-jobs')
router.register(r'applications', views.ApplicationViewSet, basename='api-applications')
router.register(r'notifications', views.NotificationViewSet, basename='api-notifications')

urlpatterns = [
    # DRF Router
    path('', include(router.urls)),

    # JWT Authentication
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),

    # Custom auth
    path('auth/register/', views.register_api, name='api_register'),
    path('auth/me/', views.me_api, name='api_me'),

    # Analytics
    path('analytics/', views.analytics_api, name='api_analytics'),

    # AI
    path('resume/analyze/', views.analyze_resume_api, name='api_resume_analyze'),
    path('skill-gap/', views.skill_gap_api, name='api_skill_gap'),

    # DRF browsable API auth
    path('auth/', include('rest_framework.urls')),
]
