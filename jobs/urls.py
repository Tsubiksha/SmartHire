"""
SmartHire - Jobs URL Configuration
"""

from django.urls import path
from jobs import views

urlpatterns = [
    # Public job listing
    path('', views.job_list, name='job_list'),
    path('<uuid:job_id>/', views.job_detail, name='job_detail'),

    # Student actions
    path('<uuid:job_id>/apply/', views.apply_job, name='apply_job'),
    path('<uuid:job_id>/save/', views.toggle_save_job, name='toggle_save_job'),
    path('my-applications/', views.my_applications, name='my_applications'),
    path('saved/', views.saved_jobs, name='saved_jobs'),
    path('my-interviews/', views.my_interviews, name='my_interviews'),

    # Company — applicant management
    path('<uuid:job_id>/applicants/', views.job_applicants, name='job_applicants'),
    path('application/<uuid:app_id>/status/', views.update_application_status, name='update_application_status'),
    path('application/<uuid:app_id>/interview/', views.schedule_interview, name='schedule_interview'),

    # Company — job management
    path('create/', views.create_job, name='create_job'),
    path('manage/', views.manage_jobs, name='manage_jobs'),
    path('<uuid:job_id>/toggle-status/', views.toggle_job_status, name='toggle_job_status'),
    path('<uuid:job_id>/delete/', views.delete_job, name='delete_job'),
]
