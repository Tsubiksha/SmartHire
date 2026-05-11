"""SmartHire - Jobs Admin"""
from django.contrib import admin
from jobs.models import Job, Application, SavedJob, Interview, JobCategory, JobRecommendation


@admin.register(JobCategory)
class JobCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'color']


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ['title', 'company', 'job_type', 'status', 'applications_count', 'created_at']
    list_filter = ['status', 'job_type', 'experience_level']
    search_fields = ['title', 'company__company_name', 'required_skills']
    ordering = ['-created_at']


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ['student', 'job', 'status', 'match_score', 'applied_at']
    list_filter = ['status']
    search_fields = ['student__user__email', 'job__title']


@admin.register(Interview)
class InterviewAdmin(admin.ModelAdmin):
    list_display = ['application', 'interview_type', 'scheduled_at', 'status']
    list_filter = ['status', 'interview_type']
