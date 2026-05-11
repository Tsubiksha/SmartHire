"""
SmartHire - Accounts Admin Registration
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from accounts.models import CustomUser, StudentProfile, CompanyProfile


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['email', 'username', 'role', 'is_active', 'is_verified', 'date_joined']
    list_filter = ['role', 'is_active', 'is_verified']
    search_fields = ['email', 'username', 'first_name', 'last_name']
    ordering = ['-date_joined']
    fieldsets = UserAdmin.fieldsets + (
        ('SmartHire', {'fields': ('role', 'phone', 'profile_picture', 'is_verified')}),
    )


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'college', 'degree', 'graduation_year', 'resume_score', 'profile_completion']
    search_fields = ['user__email', 'college', 'skills']
    list_filter = ['graduation_year', 'is_open_to_work']


@admin.register(CompanyProfile)
class CompanyProfileAdmin(admin.ModelAdmin):
    list_display = ['company_name', 'user', 'industry', 'verification_status', 'is_featured']
    list_filter = ['verification_status', 'industry']
    search_fields = ['company_name', 'user__email']
    actions = ['verify_companies']

    def verify_companies(self, request, queryset):
        from django.utils import timezone
        queryset.update(verification_status='verified', verified_at=timezone.now())
        self.message_user(request, f'{queryset.count()} companies verified.')
    verify_companies.short_description = 'Verify selected companies'
