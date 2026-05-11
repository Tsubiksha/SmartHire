"""
SmartHire - Accounts Views
Authentication, Registration, Profile Management, Admin Panel
"""

import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db import transaction
from django.http import HttpResponseForbidden
from django.core.paginator import Paginator
from accounts.models import CustomUser, StudentProfile, CompanyProfile
from core.models import ActivityLog
from core.decorators import student_required, company_required

logger = logging.getLogger(__name__)


# ─── Helpers ────────────────────────────────────────────────────────────────

def log_activity(user, action, description, request=None, metadata=None):
    """Helper to create activity log entries"""
    try:
        ActivityLog.objects.create(
            user=user,
            action=action,
            description=description,
            ip_address=get_client_ip(request) if request else None,
            user_agent=request.META.get('HTTP_USER_AGENT', '')[:500] if request else '',
            metadata=metadata or {}
        )
    except Exception as e:
        logger.error(f"Activity log error: {e}")


def get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0]
    return request.META.get('REMOTE_ADDR')


def _admin_required(request):
    """Return True if user is admin/staff, else redirect with error."""
    if request.user.is_admin or request.user.is_staff:
        return True
    messages.error(request, 'Access denied. Admin only.')
    return False


# ─── Authentication ──────────────────────────────────────────────────────────

def login_view(request):
    """Login with email/password and role-based redirect"""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()
        password = request.POST.get('password', '')

        # CustomUser.USERNAME_FIELD = 'email', so authenticate() must
        # receive the email in the 'username' kwarg for ModelBackend to work.
        user = authenticate(request, username=email, password=password)

        if user is not None:
            if not user.is_active:
                messages.error(request, 'Your account has been deactivated. Contact support.')
                return render(request, 'accounts/login.html')
            login(request, user)
            log_activity(user, 'user_login', f'{user.email} logged in', request)
            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            next_url = request.GET.get('next', '')
            if next_url:
                return redirect(next_url)
            return redirect('dashboard')
        else:
            messages.error(request, 'Invalid email or password. Please try again.')

    return render(request, 'accounts/login.html')



def register_view(request):
    """Registration for Student and Company roles"""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        role = request.POST.get('role', 'student')
        email = request.POST.get('email', '').strip().lower()
        username = request.POST.get('username', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')

        if role not in ('student', 'company'):
            messages.error(request, 'Invalid role selected.')
            return render(request, 'accounts/register.html')

        if password != password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'accounts/register.html')

        if len(password) < 8:
            messages.error(request, 'Password must be at least 8 characters.')
            return render(request, 'accounts/register.html')

        if CustomUser.objects.filter(email__iexact=email).exists():
            messages.error(request, 'An account with this email already exists.')
            return render(request, 'accounts/register.html')

        if CustomUser.objects.filter(username__iexact=username).exists():
            messages.error(request, 'Username is already taken.')
            return render(request, 'accounts/register.html')

        try:
            with transaction.atomic():
                user = CustomUser.objects.create_user(
                    email=email,
                    username=username,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                    role=role,
                )
                if role == 'student':
                    StudentProfile.objects.create(user=user)
                elif role == 'company':
                    company_name = request.POST.get('company_name', '').strip() or username
                    CompanyProfile.objects.create(user=user, company_name=company_name)

                log_activity(user, 'user_register', f'New {role} account: {email}', request)

            login(request, user)
            messages.success(request, f'Welcome to SmartHire, {first_name or username}! 🎉')
            return redirect('dashboard')

        except Exception as e:
            logger.error(f"Registration error: {e}")
            messages.error(request, 'Registration failed. Please try again.')

    return render(request, 'accounts/register.html')


def logout_view(request):
    """Logout"""
    if request.user.is_authenticated:
        log_activity(request.user, 'user_logout', f'{request.user.email} logged out', request)
        logout(request)
    messages.info(request, 'You have been logged out. See you soon! 👋')
    return redirect('login')


# ─── Dashboards ──────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    """Central dashboard redirect based on role"""
    user = request.user
    if user.is_student:
        return redirect('student_dashboard')
    elif user.is_company:
        return redirect('company_dashboard')
    elif user.is_admin or user.is_staff:
        return redirect('admin_dashboard')
    return redirect('login')


@login_required
@student_required
def student_dashboard(request):
    """Comprehensive student dashboard"""
    from jobs.models import Job, Application, SavedJob
    from core.recommendation_engine import recommend_jobs, analyze_skill_gap

    student = request.user.student_profile
    student.profile_completion = student.calculate_profile_completion()
    student.save(update_fields=['profile_completion'])

    applications = Application.objects.filter(student=student).select_related('job', 'job__company')
    saved = SavedJob.objects.filter(student=student).select_related('job', 'job__company')[:5]

    stats = {
        'total_applications': applications.count(),
        'shortlisted': applications.filter(status='shortlisted').count(),
        'selected': applications.filter(status='selected').count(),
        'rejected': applications.filter(status='rejected').count(),
        'under_review': applications.filter(status='under_review').count(),
        'saved_jobs': SavedJob.objects.filter(student=student).count(),
    }

    recent_applications = applications.order_by('-applied_at')[:5]
    active_jobs = Job.objects.filter(status='active').select_related('company', 'category')

    try:
        recommendations = recommend_jobs(student, active_jobs, top_n=6)
        skill_gap = analyze_skill_gap(student, jobs_queryset=active_jobs)
    except Exception as e:
        logger.error(f"AI recommendation error: {e}")
        recommendations = []
        skill_gap = {}

    notifications = request.user.notifications.filter(is_read=False)[:5]

    context = {
        'student': student,
        'stats': stats,
        'recent_applications': recent_applications,
        'recommendations': recommendations,
        'saved_jobs': saved,
        'skill_gap': skill_gap,
        'notifications': notifications,
        'page_title': 'Student Dashboard',
    }
    return render(request, 'dashboards/student_dashboard.html', context)


@login_required
@company_required
def company_dashboard(request):
    """Company recruiter dashboard — ONLY this company's data"""
    from jobs.models import Job, Application

    company = request.user.company_profile

    # Strictly filtered to this company only
    jobs = Job.objects.filter(company=company)
    all_applications = Application.objects.filter(job__company=company)

    stats = {
        'total_jobs': jobs.count(),
        'active_jobs': jobs.filter(status='active').count(),
        'total_applications': all_applications.count(),
        'shortlisted': all_applications.filter(status='shortlisted').count(),
        'selected': all_applications.filter(status='selected').count(),
        'under_review': all_applications.filter(status='under_review').count(),
        'rejected': all_applications.filter(status='rejected').count(),
    }

    recent_applications = all_applications.select_related(
        'student', 'student__user', 'job'
    ).order_by('-applied_at')[:10]

    top_jobs = jobs.order_by('-applications_count')[:5]

    funnel_data = {
        'Applied': stats['total_applications'],
        'Under Review': stats['under_review'],
        'Shortlisted': stats['shortlisted'],
        'Selected': stats['selected'],
    }

    context = {
        'company': company,
        'stats': stats,
        'recent_applications': recent_applications,
        'top_jobs': top_jobs,
        'funnel_data': funnel_data,
        'page_title': 'Company Dashboard',
    }
    return render(request, 'dashboards/company_dashboard.html', context)


@login_required
def admin_dashboard(request):
    """Admin analytics dashboard"""
    if not _admin_required(request):
        return redirect('dashboard')

    from jobs.models import Job, Application
    from django.db.models import Count
    from django.db.models.functions import TruncMonth
    from datetime import timedelta

    stats = {
        'total_users': CustomUser.objects.count(),
        'total_students': CustomUser.objects.filter(role='student').count(),
        'total_companies': CustomUser.objects.filter(role='company').count(),
        'total_jobs': Job.objects.count(),
        'active_jobs': Job.objects.filter(status='active').count(),
        'total_applications': Application.objects.count(),
        'shortlisted_count': Application.objects.filter(status='shortlisted').count(),
        'selected_count': Application.objects.filter(status='selected').count(),
        'rejected_count': Application.objects.filter(status='rejected').count(),
        'pending_verifications': CompanyProfile.objects.filter(verification_status='pending').count(),
        'verified_companies': CompanyProfile.objects.filter(verification_status='verified').count(),
    }

    six_months_ago = timezone.now() - timedelta(days=180)

    monthly_apps = list(Application.objects.filter(
        applied_at__gte=six_months_ago
    ).annotate(month=TruncMonth('applied_at')).values('month').annotate(count=Count('id')).order_by('month'))

    monthly_users = list(CustomUser.objects.filter(
        date_joined__gte=six_months_ago
    ).annotate(month=TruncMonth('date_joined')).values('month').annotate(count=Count('id')).order_by('month'))

    top_companies = CompanyProfile.objects.annotate(
        app_count=Count('jobs__applications')
    ).order_by('-app_count')[:5]

    recent_activities = ActivityLog.objects.select_related('user').order_by('-created_at')[:15]

    pending_companies = CompanyProfile.objects.filter(
        verification_status='pending'
    ).select_related('user')[:10]

    role_distribution = {
        'Students': stats['total_students'],
        'Companies': stats['total_companies'],
        'Admins': CustomUser.objects.filter(role='admin').count(),
    }

    context = {
        'stats': stats,
        'monthly_apps': monthly_apps,
        'monthly_users': monthly_users,
        'top_companies': top_companies,
        'recent_activities': recent_activities,
        'pending_companies': pending_companies,
        'role_distribution': role_distribution,
        'page_title': 'Admin Dashboard',
    }
    return render(request, 'dashboards/admin_dashboard.html', context)


# ─── Student Profile ──────────────────────────────────────────────────────────

@login_required
@student_required
def student_profile(request):
    """Student profile view/edit"""
    student = request.user.student_profile

    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.phone = request.POST.get('phone', user.phone)
        if 'profile_picture' in request.FILES:
            user.profile_picture = request.FILES['profile_picture']
        user.save()

        student.bio = request.POST.get('bio', student.bio)
        student.college = request.POST.get('college', student.college)
        student.degree = request.POST.get('degree', student.degree)
        student.branch = request.POST.get('branch', student.branch)
        student.cgpa = request.POST.get('cgpa') or student.cgpa
        student.graduation_year = request.POST.get('graduation_year') or student.graduation_year
        student.skills = request.POST.get('skills', student.skills)
        student.linkedin_url = request.POST.get('linkedin_url', student.linkedin_url)
        student.github_url = request.POST.get('github_url', student.github_url)
        student.portfolio_url = request.POST.get('portfolio_url', student.portfolio_url)
        student.is_open_to_work = 'is_open_to_work' in request.POST
        student.profile_completion = student.calculate_profile_completion()
        student.save()

        log_activity(request.user, 'profile_update', 'Student profile updated', request)
        messages.success(request, 'Profile updated successfully! ✅')
        return redirect('student_profile')

    student.profile_completion = student.calculate_profile_completion()
    return render(request, 'accounts/student_profile.html', {'student': student, 'page_title': 'My Profile'})


@login_required
@student_required
def upload_resume(request):
    """Upload and analyze resume with AI"""
    from core.resume_parser import analyze_resume

    if request.method == 'POST' and 'resume' in request.FILES:
        resume_file = request.FILES['resume']
        student = request.user.student_profile

        import os
        ext = os.path.splitext(resume_file.name)[1].lower()
        if ext not in ['.pdf', '.docx', '.doc']:
            messages.error(request, 'Only PDF and DOCX files are supported.')
            return redirect('student_profile')

        student.resume = resume_file
        student.save(update_fields=['resume'])

        try:
            student.resume.seek(0)
            analysis = analyze_resume(student.resume)

            if analysis.get('success'):
                student.resume_score = analysis['ats_score']
                student.resume_text = analysis.get('text', '')[:10000]
                student.resume_analyzed_at = timezone.now()
                if not student.skills and analysis.get('tech_skills'):
                    student.skills = ', '.join(analysis['tech_skills'][:15])
                student.save()

                request.session['resume_analysis'] = {
                    'ats_score': analysis['ats_score'],
                    'tech_skills': analysis.get('tech_skills', []),
                    'soft_skills': analysis.get('soft_skills', []),
                    'suggestions': analysis.get('suggestions', []),
                    'ats_breakdown': analysis.get('ats_breakdown', {}),
                    'word_count': analysis.get('word_count', 0),
                }

                log_activity(request.user, 'resume_upload', f'Resume analyzed. Score: {analysis["ats_score"]}', request)
                messages.success(request, f'Resume analyzed! ATS Score: {analysis["ats_score"]}% 🎯')
            else:
                messages.warning(request, 'Resume saved but analysis failed.')

        except Exception as e:
            logger.error(f"Resume analysis error: {e}")
            messages.warning(request, 'Resume uploaded. AI analysis temporarily unavailable.')

        return redirect('resume_analysis')

    return redirect('student_profile')


@login_required
@student_required
def resume_analysis(request):
    """Resume analysis results page"""
    student = request.user.student_profile
    analysis = request.session.get('resume_analysis', {})
    return render(request, 'accounts/resume_analysis.html', {
        'student': student,
        'analysis': analysis,
        'page_title': 'Resume Analysis',
    })


# ─── Company Profile ──────────────────────────────────────────────────────────

@login_required
@company_required
def company_profile_view(request):
    """Company: edit own profile"""
    company = request.user.company_profile

    if request.method == 'POST':
        company.company_name = request.POST.get('company_name', company.company_name)
        company.description = request.POST.get('description', company.description)
        company.website = request.POST.get('website', company.website)
        company.industry = request.POST.get('industry', company.industry)
        company.company_size = request.POST.get('company_size', company.company_size)
        company.headquarters = request.POST.get('headquarters', company.headquarters)
        company.linkedin_url = request.POST.get('linkedin_url', company.linkedin_url)
        company.twitter_url = request.POST.get('twitter_url', company.twitter_url)
        if 'logo' in request.FILES:
            company.logo = request.FILES['logo']
        company.save()

        log_activity(request.user, 'profile_update', 'Company profile updated', request)
        messages.success(request, 'Company profile updated! ✅')
        return redirect('company_profile')

    return render(request, 'accounts/company_profile.html', {
        'company': company,
        'page_title': 'Company Profile',
        'size_choices': CompanyProfile.COMPANY_SIZE_CHOICES,
    })


@login_required
@company_required
def upload_verification_docs(request):
    """Company: upload verification document"""
    company = request.user.company_profile

    if request.method == 'POST' and 'verification_document' in request.FILES:
        company.verification_document = request.FILES['verification_document']
        # Only reset to pending if currently rejected — allow resubmission
        if company.verification_status == 'rejected':
            company.verification_status = 'pending'
        elif company.verification_status != 'verified':
            company.verification_status = 'pending'
        company.save()
        messages.success(request, 'Verification document uploaded. Admin will review it shortly.')
        return redirect('company_profile')

    messages.error(request, 'No document uploaded.')
    return redirect('company_profile')


# ─── Settings ────────────────────────────────────────────────────────────────

@login_required
def settings_view(request):
    """Platform settings (admin) or user settings"""
    from core.models import SiteSettings

    if request.user.is_admin or request.user.is_staff:
        settings_obj = SiteSettings.get_settings()

        if request.method == 'POST':
            settings_obj.platform_name = request.POST.get('platform_name', settings_obj.platform_name)
            settings_obj.platform_tagline = request.POST.get('platform_tagline', settings_obj.platform_tagline)
            settings_obj.maintenance_mode = 'maintenance_mode' in request.POST
            settings_obj.email_notifications_enabled = 'email_notifications_enabled' in request.POST
            settings_obj.allow_student_registration = 'allow_student_registration' in request.POST
            settings_obj.allow_company_registration = 'allow_company_registration' in request.POST
            settings_obj.support_email = request.POST.get('support_email', settings_obj.support_email)
            settings_obj.dark_mode_default = 'dark_mode_default' in request.POST
            if 'platform_logo' in request.FILES:
                settings_obj.platform_logo = request.FILES['platform_logo']
            settings_obj.save()
            log_activity(request.user, 'settings_updated', 'Platform settings updated', request)
            messages.success(request, 'Settings saved! ✅')
            return redirect('settings')

        return render(request, 'core/settings.html', {
            'settings': settings_obj,
            'page_title': 'Platform Settings',
        })

    # Regular user — password change
    if request.method == 'POST' and 'change_password' in request.POST:
        user = request.user
        old_password = request.POST.get('old_password', '')
        new_password = request.POST.get('new_password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if not user.check_password(old_password):
            messages.error(request, 'Current password is incorrect.')
        elif new_password != confirm_password:
            messages.error(request, 'New passwords do not match.')
        elif len(new_password) < 8:
            messages.error(request, 'Password must be at least 8 characters.')
        else:
            user.set_password(new_password)
            user.save()
            update_session_auth_hash(request, user)
            log_activity(user, 'password_change', 'Password changed', request)
            messages.success(request, 'Password changed successfully! 🔒')

    return render(request, 'core/user_settings.html', {'page_title': 'Settings'})


# ─── Admin Views ──────────────────────────────────────────────────────────────

@login_required
def activity_logs(request):
    """Admin: Activity logs"""
    if not _admin_required(request):
        return redirect('dashboard')

    logs = ActivityLog.objects.select_related('user').order_by('-created_at')

    q = request.GET.get('q', '')
    date_filter = request.GET.get('date', '')

    if q:
        from django.db.models import Q
        logs = logs.filter(
            Q(description__icontains=q) | Q(user__email__icontains=q) | Q(action__icontains=q)
        )
    if date_filter:
        logs = logs.filter(created_at__date=date_filter)

    paginator = Paginator(logs, 25)
    logs_page = paginator.get_page(request.GET.get('page', 1))

    return render(request, 'accounts/activity_logs.html', {
        'logs': logs_page,
        'q': q,
        'date_filter': date_filter,
        'page_title': 'Activity Logs',
    })


@login_required
def user_management(request):
    """Admin: User management"""
    if not _admin_required(request):
        return redirect('dashboard')

    users = CustomUser.objects.all().order_by('-date_joined')

    q = request.GET.get('q', '')
    role_filter = request.GET.get('role', '')

    if q:
        from django.db.models import Q
        users = users.filter(Q(email__icontains=q) | Q(username__icontains=q) |
                             Q(first_name__icontains=q) | Q(last_name__icontains=q))
    if role_filter:
        users = users.filter(role=role_filter)

    paginator = Paginator(users, 20)
    users_page = paginator.get_page(request.GET.get('page', 1))

    return render(request, 'accounts/user_management.html', {
        'users': users_page,
        'q': q,
        'role_filter': role_filter,
        'total_users': CustomUser.objects.count(),
        'page_title': 'User Management',
    })


@login_required
def toggle_user_status(request, user_id):
    """Admin: Activate/suspend a user"""
    if not _admin_required(request):
        return redirect('dashboard')

    if request.method == 'POST':
        target_user = get_object_or_404(CustomUser, id=user_id)
        if target_user == request.user:
            messages.error(request, "You cannot deactivate your own account.")
        else:
            target_user.is_active = not target_user.is_active
            target_user.save(update_fields=['is_active'])
            action = 'activated' if target_user.is_active else 'suspended'
            log_activity(request.user, 'other', f'User {action}: {target_user.email}', request)
            messages.success(request, f'User {target_user.email} has been {action}.')

    return redirect('user_management')


@login_required
def verify_company(request, company_id):
    """Admin: Approve or reject a company verification"""
    if not _admin_required(request):
        return redirect('dashboard')

    company = get_object_or_404(CompanyProfile, id=company_id)

    if request.method == 'POST':
        action = request.POST.get('action', '')
        notes = request.POST.get('notes', '')

        if action == 'approve':
            company.verification_status = 'verified'
            company.verified_at = timezone.now()
            company.verified_by = request.user
            company.save()
            # Notify company
            from core.models import Notification
            Notification.objects.create(
                recipient=company.user,
                type='company_verified',
                title='✅ Company Verified!',
                message='Your company has been verified. You can now post jobs and access recruitment features.',
                action_url='/company/dashboard/',
            )
            log_activity(request.user, 'admin_company_verified', f'Verified: {company.company_name}', request)
            messages.success(request, f'✅ {company.company_name} approved!')

        elif action == 'reject':
            company.verification_status = 'rejected'
            company.save()
            from core.models import Notification
            Notification.objects.create(
                recipient=company.user,
                type='company_verified',
                title='❌ Verification Rejected',
                message=f'Your verification was rejected. {notes or "Please upload valid documents and resubmit."}',
                action_url='/company/profile/',
            )
            log_activity(request.user, 'admin_company_rejected', f'Rejected: {company.company_name}', request)
            messages.warning(request, f'❌ {company.company_name} rejected.')

    return redirect('company_verification_list')


@login_required
def company_verification_list(request):
    """Admin: List all companies with verification status"""
    if not _admin_required(request):
        return redirect('dashboard')

    status_filter = request.GET.get('status', 'pending')
    companies = CompanyProfile.objects.select_related('user').order_by('-created_at')

    if status_filter:
        companies = companies.filter(verification_status=status_filter)

    paginator = Paginator(companies, 20)
    companies_page = paginator.get_page(request.GET.get('page', 1))

    return render(request, 'accounts/company_verification_list.html', {
        'companies': companies_page,
        'status_filter': status_filter,
        'page_title': 'Company Verification',
        'counts': {
            'pending': CompanyProfile.objects.filter(verification_status='pending').count(),
            'verified': CompanyProfile.objects.filter(verification_status='verified').count(),
            'rejected': CompanyProfile.objects.filter(verification_status='rejected').count(),
        }
    })
