"""
SmartHire - Jobs Views
Job listings, applications, saved jobs, interviews, rankings
"""

import json
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.http import JsonResponse
from django.utils import timezone
from jobs.models import Job, Application, SavedJob, Interview, JobCategory, JobRecommendation
from core.decorators import student_required, company_required, verified_company_required

logger = logging.getLogger(__name__)


@login_required
def job_list(request):
    """Public job listing with advanced search and filters"""
    jobs = Job.objects.filter(status='active').select_related('company', 'category')

    # Search
    q = request.GET.get('q', '')
    if q:
        jobs = jobs.filter(
            Q(title__icontains=q) |
            Q(company__company_name__icontains=q) |
            Q(required_skills__icontains=q) |
            Q(description__icontains=q)
        )

    # Filters
    job_type = request.GET.get('job_type', '')
    if job_type:
        jobs = jobs.filter(job_type=job_type)

    location = request.GET.get('location', '')
    if location:
        jobs = jobs.filter(location__icontains=location)

    category = request.GET.get('category', '')
    if category:
        jobs = jobs.filter(category__name__icontains=category)

    experience = request.GET.get('experience', '')
    if experience:
        jobs = jobs.filter(experience_level=experience)

    # Sort
    sort = request.GET.get('sort', '-created_at')
    if sort in ['-created_at', 'created_at', '-salary_max', 'deadline']:
        jobs = jobs.order_by(sort)

    # Paginate
    paginator = Paginator(jobs, 12)
    page = request.GET.get('page', 1)
    jobs_page = paginator.get_page(page)

    # Get saved job IDs for current student
    saved_job_ids = []
    applied_job_ids = []
    if request.user.is_authenticated and request.user.is_student:
        student = request.user.student_profile
        saved_job_ids = list(SavedJob.objects.filter(student=student).values_list('job_id', flat=True))
        applied_job_ids = list(Application.objects.filter(student=student).values_list('job_id', flat=True))

    categories = JobCategory.objects.all()

    context = {
        'jobs': jobs_page,
        'q': q,
        'job_type': job_type,
        'location': location,
        'category': category,
        'experience': experience,
        'sort': sort,
        'saved_job_ids': [str(j) for j in saved_job_ids],
        'applied_job_ids': [str(j) for j in applied_job_ids],
        'categories': categories,
        'total_jobs': jobs_page.paginator.count,
        'page_title': 'Browse Jobs',
    }
    return render(request, 'jobs/job_list.html', context)


@login_required
def job_detail(request, job_id):
    """Job detail page with apply/save functionality"""
    job = get_object_or_404(Job, id=job_id, status='active')

    # Increment view count
    Job.objects.filter(id=job_id).update(views_count=job.views_count + 1)

    has_applied = False
    has_saved = False
    match_info = {}

    if request.user.is_student:
        student = request.user.student_profile
        has_applied = Application.objects.filter(student=student, job=job).exists()
        has_saved = SavedJob.objects.filter(student=student, job=job).exists()

        # AI match score
        from core.recommendation_engine import calculate_match_score
        match_info = calculate_match_score(student, job)

    # Similar jobs
    similar_jobs = Job.objects.filter(
        status='active', category=job.category
    ).exclude(id=job.id)[:4]

    context = {
        'job': job,
        'has_applied': has_applied,
        'has_saved': has_saved,
        'match_info': match_info,
        'similar_jobs': similar_jobs,
        'page_title': f'{job.title} - {job.company.company_name}',
    }
    return render(request, 'jobs/job_detail.html', context)


@login_required
@student_required
def apply_job(request, job_id):
    """Apply for a job — BUG-FIXED version"""
    job = get_object_or_404(Job, id=job_id, status='active')

    # Safely get student profile; handle edge case where it doesn't exist
    try:
        student = request.user.student_profile
    except Exception:
        messages.error(request, 'Student profile not found. Please complete your profile first.')
        return redirect('student_profile')

    # Duplicate check — only for this exact student + job combination
    already_applied = Application.objects.filter(student=student, job=job).exists()
    if already_applied:
        messages.warning(request, 'You have already applied for this job.')
        return redirect('job_detail', job_id=job_id)

    if request.method == 'POST':
        cover_letter = request.POST.get('cover_letter', '')
        resume_file = request.FILES.get('resume', None)

        try:
            from core.recommendation_engine import calculate_match_score
            match_result = calculate_match_score(student, job)
            match_score = int(match_result.get('score', 0))
        except Exception:
            match_score = 0

        application = Application.objects.create(
            student=student,
            job=job,
            cover_letter=cover_letter,
            match_score=match_score,
            resume_score=student.resume_score or 0,
            status='applied',
        )

        if resume_file:
            application.resume = resume_file
            application.save(update_fields=['resume'])

        # Update job application count
        Job.objects.filter(id=job_id).update(applications_count=job.applications_count + 1)

        # Notify company
        try:
            from core.models import Notification
            Notification.objects.create(
                recipient=job.company.user,
                type='new_applicant',
                title='New Application Received',
                message=f'{request.user.full_name} applied for {job.title}',
                action_url=f'/jobs/{job_id}/applicants/',
                metadata={'application_id': str(application.id)}
            )
        except Exception:
            pass  # Don't fail application just because notification failed

        try:
            from accounts.views import log_activity
            log_activity(request.user, 'job_applied', f'Applied for: {job.title}', request)
        except Exception:
            pass

        messages.success(request, f'Application submitted for {job.title}!')
        return redirect('my_applications')

    # GET — show the apply form
    return render(request, 'jobs/apply.html', {'job': job, 'page_title': f'Apply for {job.title}'})


@login_required
@student_required
def my_applications(request):
    """Student: My applications with timeline"""
    student = request.user.student_profile
    applications = Application.objects.filter(student=student).select_related(
        'job', 'job__company', 'job__category'
    )

    status_filter = request.GET.get('status', '')
    if status_filter:
        applications = applications.filter(status=status_filter)

    paginator = Paginator(applications, 10)
    page = request.GET.get('page', 1)
    apps_page = paginator.get_page(page)

    context = {
        'applications': apps_page,
        'status_filter': status_filter,
        'status_choices': Application.STATUS_CHOICES,
        'page_title': 'My Applications',
    }
    return render(request, 'jobs/my_applications.html', context)


@login_required
@student_required
def saved_jobs(request):
    """Student: Saved/wishlist jobs"""
    student = request.user.student_profile
    saved = SavedJob.objects.filter(student=student).select_related('job', 'job__company')

    paginator = Paginator(saved, 12)
    page = request.GET.get('page', 1)
    saved_page = paginator.get_page(page)

    return render(request, 'jobs/saved_jobs.html', {
        'saved_jobs': saved_page,
        'page_title': 'Saved Jobs',
    })


@login_required
@student_required
def toggle_save_job(request, job_id):
    """AJAX: Save/unsave a job"""
    job = get_object_or_404(Job, id=job_id)
    student = request.user.student_profile

    saved, created = SavedJob.objects.get_or_create(student=student, job=job)
    if not created:
        saved.delete()
        action = 'removed'
    else:
        action = 'saved'

    from accounts.views import log_activity
    log_activity(request.user, f'job_{action}', f'Job {action}: {job.title}', request)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'action': action})
    messages.success(request, f'Job {"saved to" if action == "saved" else "removed from"} wishlist!')
    return redirect('job_detail', job_id=job_id)


@login_required
@company_required
def create_job(request):
    """Company: Create new job posting"""
    try:
        company = request.user.company_profile
    except Exception:
        messages.error(request, 'Company profile not found. Please complete your company profile first.')
        return redirect('company_profile')

    # Verification check — only verified companies can post jobs
    if not company.is_verified:
        if company.verification_status == 'rejected':
            messages.error(
                request,
                'Your company verification was rejected. '
                'Please upload valid documents on your Company Profile page and resubmit.'
            )
        else:
            messages.warning(
                request,
                'Your company is pending verification by admin. '
                'You will be able to post jobs once your account is approved.'
            )
        return redirect('company_dashboard')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        location = request.POST.get('location', '').strip()
        required_skills = request.POST.get('required_skills', '').strip()

        if not title:
            messages.error(request, 'Job title is required.')
        elif not description:
            messages.error(request, 'Job description is required.')
        elif not location:
            messages.error(request, 'Location is required.')
        else:
            try:
                # Parse deadline — HTML <input type="date"> sends YYYY-MM-DD format
                deadline_str = request.POST.get('deadline', '').strip()
                deadline = None
                if deadline_str:
                    from datetime import datetime
                    try:
                        parsed_date = datetime.strptime(deadline_str, '%Y-%m-%d').date()
                        deadline = timezone.make_aware(datetime.combine(parsed_date, datetime.min.time()))
                    except ValueError:
                        try:
                            deadline = timezone.make_aware(datetime.strptime(deadline_str, '%Y-%m-%dT%H:%M'))
                        except ValueError:
                            deadline = None

                # Get or create category
                category_name = request.POST.get('category', '').strip()
                category = None
                if category_name:
                    category, _ = JobCategory.objects.get_or_create(name=category_name)

                # Parse salary fields safely
                try:
                    salary_min = int(request.POST.get('salary_min', '') or 0) or None
                except (ValueError, TypeError):
                    salary_min = None
                try:
                    salary_max = int(request.POST.get('salary_max', '') or 0) or None
                except (ValueError, TypeError):
                    salary_max = None
                try:
                    openings = max(1, int(request.POST.get('openings', 1) or 1))
                except (ValueError, TypeError):
                    openings = 1

                # Read status from form (active or draft)
                status = request.POST.get('status', 'active')
                if status not in ['active', 'draft', 'paused', 'closed']:
                    status = 'active'

                job = Job.objects.create(
                    company=company,
                    category=category,
                    title=title,
                    description=description,
                    requirements=request.POST.get('requirements', ''),
                    responsibilities=request.POST.get('responsibilities', ''),
                    required_skills=required_skills,
                    nice_to_have_skills=request.POST.get('nice_to_have_skills', ''),
                    job_type=request.POST.get('job_type', 'full_time'),
                    experience_level=request.POST.get('experience_level', 'fresher'),
                    location=location,
                    is_remote='is_remote' in request.POST,
                    salary_min=salary_min,
                    salary_max=salary_max,
                    openings=openings,
                    deadline=deadline,
                    status=status,
                )

                try:
                    from accounts.views import log_activity
                    log_activity(request.user, 'job_created', f'Job created: {job.title}', request)
                except Exception:
                    pass

                messages.success(request, f'Job "{job.title}" posted successfully!')
                return redirect('manage_jobs')

            except Exception as e:
                logger.error(f"Job creation error: {e}", exc_info=True)
                messages.error(request, f'Failed to create job: {str(e)}')

    categories = JobCategory.objects.all()
    return render(request, 'jobs/create_job.html', {
        'categories': categories,
        'form_data': request.POST if request.method == 'POST' else {},
        'page_title': 'Post New Job',
    })


@login_required
@company_required
def manage_jobs(request):
    """Company: Manage all posted jobs"""
    company = request.user.company_profile
    jobs = Job.objects.filter(company=company).order_by('-created_at')

    status_filter = request.GET.get('status', '')
    if status_filter:
        jobs = jobs.filter(status=status_filter)

    paginator = Paginator(jobs, 10)
    page = request.GET.get('page', 1)
    jobs_page = paginator.get_page(page)

    return render(request, 'jobs/manage_jobs.html', {
        'jobs': jobs_page,
        'status_filter': status_filter,
        'page_title': 'Manage Jobs',
    })


@login_required
@company_required
def job_applicants(request, job_id):
    """Company: View and rank applicants for a job"""
    job = get_object_or_404(Job, id=job_id, company=request.user.company_profile)
    applications = Application.objects.filter(job=job).select_related(
        'student', 'student__user'
    )

    # Sort by match score
    applications = applications.order_by('-match_score')

    # Filter by status
    status_filter = request.GET.get('status', '')
    if status_filter:
        applications = applications.filter(status=status_filter)

    # AI Ranking
    from core.recommendation_engine import rank_applicants
    ranked = rank_applicants(job, applications)

    # Stats
    stats = {
        'total': applications.count(),
        'shortlisted': applications.filter(status='shortlisted').count(),
        'selected': applications.filter(status='selected').count(),
        'rejected': applications.filter(status='rejected').count(),
    }

    context = {
        'job': job,
        'ranked_applicants': ranked,
        'stats': stats,
        'status_filter': status_filter,
        'status_choices': Application.STATUS_CHOICES,
        'page_title': f'Applicants - {job.title}',
    }
    return render(request, 'jobs/applicants.html', context)


@login_required
@company_required
def update_application_status(request, app_id):
    """Company: Update application status (shortlist, select, reject)"""
    application = get_object_or_404(
        Application,
        id=app_id,
        job__company=request.user.company_profile
    )
    new_status = request.POST.get('status', '')

    if new_status in dict(Application.STATUS_CHOICES):
        application.status = new_status
        application.reviewed_at = timezone.now()
        application.notes = request.POST.get('notes', application.notes)
        application.save()

        # Send notification to student
        from core.models import Notification
        status_messages = {
            'shortlisted': ('🎉 You\'ve been Shortlisted!', 'Congratulations! You have been shortlisted for'),
            'selected': ('🏆 You\'re Selected!', 'Excellent news! You have been selected for'),
            'rejected': ('Application Update', 'Thank you for your interest. Unfortunately,'),
            'under_review': ('Application Under Review', 'Your application is being reviewed for'),
        }
        if new_status in status_messages:
            title, prefix = status_messages[new_status]
            Notification.objects.create(
                recipient=application.student.user,
                type='application_update',
                title=title,
                message=f'{prefix} {application.job.title} at {application.job.company.company_name}.',
                action_url='/my-applications/',
                metadata={'application_id': str(application.id), 'status': new_status}
            )

        from accounts.views import log_activity
        log_activity(
            request.user,
            f'application_{new_status}' if new_status in ['shortlisted', 'rejected', 'selected'] else 'other',
            f'{new_status.title()}: {application.student.user.full_name} for {application.job.title}',
            request
        )
        messages.success(request, f'Application status updated to {new_status.title()}!')

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'success', 'new_status': new_status})
    return redirect('job_applicants', job_id=application.job.id)


@login_required
@company_required
def schedule_interview(request, app_id):
    """Company: Schedule interview for an applicant"""
    application = get_object_or_404(
        Application,
        id=app_id,
        job__company=request.user.company_profile
    )

    if request.method == 'POST':
        from datetime import datetime
        scheduled_str = request.POST.get('scheduled_at', '')
        try:
            scheduled_at = timezone.make_aware(datetime.strptime(scheduled_str, '%Y-%m-%dT%H:%M'))
        except Exception:
            messages.error(request, 'Invalid date/time format.')
            return redirect('job_applicants', job_id=application.job.id)

        interview = Interview.objects.create(
            application=application,
            interview_type=request.POST.get('interview_type', 'video'),
            scheduled_at=scheduled_at,
            duration_minutes=int(request.POST.get('duration_minutes', 60)),
            meeting_link=request.POST.get('meeting_link', ''),
            location=request.POST.get('location', ''),
            interviewer_name=request.POST.get('interviewer_name', ''),
            interviewer_email=request.POST.get('interviewer_email', ''),
            notes=request.POST.get('notes', ''),
        )

        # Update application status
        application.status = 'interview_scheduled'
        application.save()

        # Notify student
        from core.models import Notification
        Notification.objects.create(
            recipient=application.student.user,
            type='interview_scheduled',
            title='🗓️ Interview Scheduled!',
            message=f'An interview has been scheduled for {application.job.title} on {scheduled_at.strftime("%d %b %Y at %I:%M %p")}.',
            action_url='/my-applications/',
            metadata={
                'interview_id': str(interview.id),
                'meeting_link': interview.meeting_link,
            }
        )

        from accounts.views import log_activity
        log_activity(request.user, 'interview_scheduled', f'Interview scheduled for {application.student.user.full_name}', request)
        messages.success(request, f'✅ Interview scheduled for {application.student.user.full_name}!')
        return redirect('job_applicants', job_id=application.job.id)

    return render(request, 'jobs/schedule_interview.html', {
        'application': application,
        'page_title': 'Schedule Interview',
    })


@login_required
@student_required
def my_interviews(request):
    """Student: View scheduled interviews"""
    student = request.user.student_profile
    interviews = Interview.objects.filter(
        application__student=student
    ).select_related(
        'application__job', 'application__job__company'
    ).order_by('scheduled_at')

    upcoming = interviews.filter(
        scheduled_at__gte=timezone.now(),
        status__in=['scheduled', 'accepted']
    )
    past = interviews.filter(scheduled_at__lt=timezone.now())

    return render(request, 'jobs/my_interviews.html', {
        'upcoming_interviews': upcoming,
        'past_interviews': past,
        'page_title': 'My Interviews',
    })


@login_required
@company_required
def toggle_job_status(request, job_id):
    """Company: Activate or pause own job"""
    job = get_object_or_404(Job, id=job_id, company=request.user.company_profile)
    if request.method == 'POST':
        new_status = request.POST.get('status', '')
        if new_status in ['active', 'paused', 'closed', 'draft']:
            job.status = new_status
            job.save(update_fields=['status'])
            from accounts.views import log_activity
            log_activity(request.user, 'job_updated', f'Job status changed to {new_status}: {job.title}', request)
            messages.success(request, f'Job "{job.title}" is now {new_status}.')
    return redirect('manage_jobs')


@login_required
@company_required
def delete_job(request, job_id):
    """Company: Delete own job"""
    job = get_object_or_404(Job, id=job_id, company=request.user.company_profile)
    if request.method == 'POST':
        title = job.title
        job.delete()
        from accounts.views import log_activity
        log_activity(request.user, 'job_deleted', f'Job deleted: {title}', request)
        messages.success(request, f'Job "{title}" deleted.')
    return redirect('manage_jobs')

