"""
SmartHire - Core Models
Platform Settings, Activity Logs, Audit Trail
"""

import uuid
from django.db import models


class SiteSettings(models.Model):
    """Platform-wide settings (singleton)"""
    platform_name = models.CharField(max_length=100, default='SmartHire')
    platform_tagline = models.CharField(max_length=255, default='Intelligent Campus Recruitment Platform')
    platform_logo = models.ImageField(upload_to='site/', blank=True, null=True)
    favicon = models.ImageField(upload_to='site/', blank=True, null=True)
    maintenance_mode = models.BooleanField(default=False)
    maintenance_message = models.TextField(blank=True)
    email_notifications_enabled = models.BooleanField(default=True)
    allow_student_registration = models.BooleanField(default=True)
    allow_company_registration = models.BooleanField(default=True)
    support_email = models.EmailField(default='support@smarthire.com')
    primary_color = models.CharField(max_length=20, default='#6366f1')
    dark_mode_default = models.BooleanField(default=False)
    default_profile_image = models.ImageField(upload_to='site/', blank=True, null=True)
    max_resume_size_mb = models.IntegerField(default=10)
    terms_url = models.URLField(blank=True)
    privacy_url = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Site Settings'
        verbose_name_plural = 'Site Settings'

    def __str__(self):
        return f"Settings: {self.platform_name}"

    @classmethod
    def get_settings(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ActivityLog(models.Model):
    """Audit trail for all important platform actions"""

    ACTION_CHOICES = [
        # Auth actions
        ('user_login', 'User Login'),
        ('user_logout', 'User Logout'),
        ('user_register', 'User Registration'),
        ('password_change', 'Password Change'),
        ('password_reset', 'Password Reset'),
        # Profile actions
        ('profile_update', 'Profile Update'),
        ('resume_upload', 'Resume Upload'),
        ('resume_analyzed', 'Resume Analyzed'),
        # Job actions
        ('job_created', 'Job Created'),
        ('job_updated', 'Job Updated'),
        ('job_deleted', 'Job Deleted'),
        ('job_applied', 'Job Applied'),
        ('job_saved', 'Job Saved'),
        ('job_unsaved', 'Job Unsaved'),
        # Application actions
        ('application_shortlisted', 'Application Shortlisted'),
        ('application_rejected', 'Application Rejected'),
        ('application_selected', 'Application Selected'),
        # Interview actions
        ('interview_scheduled', 'Interview Scheduled'),
        ('interview_accepted', 'Interview Accepted'),
        ('interview_rejected', 'Interview Rejected'),
        # Admin actions
        ('admin_user_deleted', 'Admin Deleted User'),
        ('admin_company_verified', 'Admin Verified Company'),
        ('admin_company_rejected', 'Admin Rejected Company'),
        ('settings_updated', 'Settings Updated'),
        # System
        ('api_access', 'API Access'),
        ('other', 'Other'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='activity_logs'
    )
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, default='other')
    description = models.TextField()
    metadata = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Activity Log'
        verbose_name_plural = 'Activity Logs'

    def __str__(self):
        return f"{self.user} - {self.action} - {self.created_at.strftime('%Y-%m-%d %H:%M')}"


class Notification(models.Model):
    """In-app notifications"""

    TYPE_CHOICES = [
        ('application_update', 'Application Update'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('job_recommendation', 'Job Recommendation'),
        ('resume_analyzed', 'Resume Analyzed'),
        ('company_verified', 'Company Verified'),
        ('new_applicant', 'New Applicant'),
        ('system', 'System Notification'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(
        'accounts.CustomUser', on_delete=models.CASCADE, related_name='notifications'
    )
    type = models.CharField(max_length=30, choices=TYPE_CHOICES, default='system')
    title = models.CharField(max_length=255)
    message = models.TextField()
    action_url = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(default=False)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"→ {self.recipient.username}: {self.title}"
