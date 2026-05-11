"""
SmartHire - Accounts URL Configuration
"""

from django.urls import path
from accounts import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # Role dashboards
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('company/dashboard/', views.company_dashboard, name='company_dashboard'),
    path('admin-panel/dashboard/', views.admin_dashboard, name='admin_dashboard'),

    # Student Profile
    path('profile/', views.student_profile, name='student_profile'),
    path('profile/upload-resume/', views.upload_resume, name='upload_resume'),
    path('profile/resume-analysis/', views.resume_analysis, name='resume_analysis'),

    # Company Profile
    path('company/profile/', views.company_profile_view, name='company_profile'),
    path('company/upload-documents/', views.upload_verification_docs, name='upload_verification_docs'),

    # Settings
    path('settings/', views.settings_view, name='settings'),

    # Admin
    path('activity-logs/', views.activity_logs, name='activity_logs'),
    path('admin-panel/users/', views.user_management, name='user_management'),
    path('admin-panel/users/<uuid:user_id>/toggle/', views.toggle_user_status, name='toggle_user_status'),
    path('admin-panel/verify-company/<int:company_id>/', views.verify_company, name='verify_company'),
    path('admin-panel/companies/', views.company_verification_list, name='company_verification_list'),
]
