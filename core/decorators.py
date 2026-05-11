"""
SmartHire - Role-Based Decorators
Reusable decorators for RBAC enforcement on views
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required


def role_required(*roles):
    """
    Decorator to enforce role-based access on views.

    Usage:
        @role_required('admin')
        @role_required('company', 'admin')
        @role_required('student')
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def wrapper(request, *args, **kwargs):
            if request.user.role not in roles:
                messages.error(
                    request,
                    f"Access denied. This page requires: {', '.join(r.title() for r in roles)} role."
                )
                return redirect('dashboard')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def student_required(view_func):
    """Shortcut: Student-only pages"""
    return role_required('student')(view_func)


def company_required(view_func):
    """Shortcut: Company-only pages"""
    return role_required('company')(view_func)


def admin_required(view_func):
    """Shortcut: Admin-only pages"""
    return role_required('admin')(view_func)


def verified_company_required(view_func):
    """Company pages — verification is informational only, not blocking.
    Companies can post and manage jobs regardless of verification status."""
    return role_required('company')(view_func)
