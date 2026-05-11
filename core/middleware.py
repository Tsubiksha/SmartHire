"""
SmartHire - Core Middleware
ActivityLog, RolePermission, and Maintenance middleware
"""

import logging
from django.shortcuts import redirect, render
from django.contrib import messages
from core.models import ActivityLog, SiteSettings

logger = logging.getLogger(__name__)


class ActivityLogMiddleware:
    """
    Middleware to track user activity and create audit trails
    for important actions (login, logout, profile changes, etc.)
    """

    TRACKED_PATHS = {
        '/login/': 'user_login',
        '/logout/': 'user_logout',
        '/register/': 'user_register',
    }

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # Only log POST requests for tracked paths
        if request.method == 'POST' and response.status_code in [200, 302]:
            path = request.path
            action = self.TRACKED_PATHS.get(path)
            if action and request.user.is_authenticated:
                try:
                    ActivityLog.objects.create(
                        user=request.user,
                        action=action,
                        description=f"User performed: {action.replace('_', ' ').title()}",
                        ip_address=self.get_client_ip(request),
                        user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                        metadata={'path': path, 'method': request.method}
                    )
                except Exception as e:
                    logger.error(f"ActivityLog error: {e}")

        return response

    def get_client_ip(self, request):
        x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded:
            return x_forwarded.split(',')[0]
        return request.META.get('REMOTE_ADDR')


class RolePermissionMiddleware:
    """
    Middleware that enforces role-based access control on protected routes.
    Works alongside view-level decorators for defense-in-depth.
    """

    ADMIN_ONLY_PREFIXES = ['/admin-panel/', '/activity-logs/', '/company-verify/']
    COMPANY_ONLY_PREFIXES = ['/applicants/', '/jobs/create/', '/jobs/edit/']
    STUDENT_ONLY_PREFIXES = ['/my-applications/', '/my-resume/', '/saved-jobs/']
    PUBLIC_PATHS = [
        '/', '/login/', '/register/', '/about/', '/contact/',
        '/static/', '/media/', '/api/', '/admin/'
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        path = request.path

        # Skip public paths
        if any(path.startswith(p) for p in self.PUBLIC_PATHS):
            return self.get_response(request)

        if not request.user.is_authenticated:
            return self.get_response(request)

        user = request.user

        # Enforce admin-only routes
        if any(path.startswith(p) for p in self.ADMIN_ONLY_PREFIXES):
            if not user.is_admin and not user.is_staff:
                messages.error(request, 'Access denied. Admin privileges required.')
                return redirect('dashboard')

        return self.get_response(request)
