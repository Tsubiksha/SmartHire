"""
SmartHire - Core URL Configuration
"""

from django.urls import path
from core import views

urlpatterns = [
    path('', views.landing_page, name='landing'),
    path('chatbot/', views.chatbot_view, name='chatbot'),
    path('chatbot/api/', views.chatbot_api, name='chatbot_api'),
]
