"""SmartHire - Notifications URLs"""
from django.urls import path
from notifications import views

urlpatterns = [
    path('', views.notifications_list, name='notifications'),
    path('<uuid:notif_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('api/', views.notifications_api, name='notifications_api'),
]
