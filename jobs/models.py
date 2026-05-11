"""
SmartHire - Jobs App Models
Job postings, applications, saved jobs, interviews
"""

import uuid
from django.db import models
from django.utils import timezone


class JobCategory(models.Model):
    """Job categories for filtering and analytics"""
    name = models.CharField(max_length=100, unique=True)
    icon = models.CharField(max_length=50, blank=True, default='briefcase')
    color = models.CharField(max_length=20, blank=True, default='#6366f1')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Job Categories'
        ordering = ['name']

    def __str__(self):
        return self.name


class Job(models.Model):
    """Job posting model"""

    JOB_TYPE_CHOICES = [
        ('full_time', 'Full Time'),
        ('part_time', 'Part Time'),
        ('internship', 'Internship'),
        ('contract', 'Contract'),
        ('remote', 'Remote'),
        ('hybrid', 'Hybrid'),
    ]

    EXPERIENCE_CHOICES = [
        ('fresher', 'Fresher (0-1 year)'),
        ('junior', 'Junior (1-3 years)'),
        ('mid', 'Mid-level (3-5 years)'),
        ('senior', 'Senior (5+ years)'),
    ]

    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('closed', 'Closed'),
        ('expired', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(
        'accounts.CompanyProfile', on_delete=models.CASCADE, related_name='jobs'
    )
    category = models.ForeignKey(
        JobCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name='jobs'
    )
    title = models.CharField(max_length=255)
    description = models.TextField()
    requirements = models.TextField(blank=True)
    responsibilities = models.TextField(blank=True)
    required_skills = models.TextField(help_text='Comma-separated skills')
    nice_to_have_skills = models.TextField(blank=True, help_text='Comma-separated nice-to-have skills')
    job_type = models.CharField(max_length=20, choices=JOB_TYPE_CHOICES, default='full_time')
    experience_level = models.CharField(max_length=20, choices=EXPERIENCE_CHOICES, default='fresher')
    location = models.CharField(max_length=255)
    is_remote = models.BooleanField(default=False)
    salary_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    salary_currency = models.CharField(max_length=10, default='INR')
    openings = models.IntegerField(default=1)
    deadline = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    views_count = models.IntegerField(default=0)
    applications_count = models.IntegerField(default=0)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Job'
        verbose_name_plural = 'Jobs'

    def __str__(self):
        return f"{self.title} @ {self.company.company_name}"

    def get_required_skills_list(self):
        return [s.strip() for s in self.required_skills.split(',') if s.strip()]

    def get_nice_to_have_skills_list(self):
        if self.nice_to_have_skills:
            return [s.strip() for s in self.nice_to_have_skills.split(',') if s.strip()]
        return []

    @property
    def is_active(self):
        if self.status != 'active':
            return False
        if self.deadline and self.deadline < timezone.now():
            return False
        return True

    @property
    def salary_range(self):
        if self.salary_min and self.salary_max:
            return f"₹{self.salary_min:,.0f} - ₹{self.salary_max:,.0f}"
        elif self.salary_min:
            return f"₹{self.salary_min:,.0f}+"
        return "Negotiable"


class Application(models.Model):
    """Job application model"""

    STATUS_CHOICES = [
        ('applied', 'Applied'),
        ('under_review', 'Under Review'),
        ('shortlisted', 'Shortlisted'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('selected', 'Selected'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        'accounts.StudentProfile', on_delete=models.CASCADE, related_name='applications'
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    cover_letter = models.TextField(blank=True)
    resume = models.FileField(upload_to='application_resumes/', blank=True, null=True)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='applied')
    match_score = models.IntegerField(default=0, help_text='AI-calculated match score (0-100)')
    resume_score = models.IntegerField(default=0)
    notes = models.TextField(blank=True, help_text='Recruiter notes')
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-applied_at']
        unique_together = ['student', 'job']
        verbose_name = 'Application'
        verbose_name_plural = 'Applications'

    def __str__(self):
        return f"{self.student.user.full_name} → {self.job.title}"


class SavedJob(models.Model):
    """Saved/wishlist jobs for students"""
    student = models.ForeignKey(
        'accounts.StudentProfile', on_delete=models.CASCADE, related_name='saved_jobs'
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='saved_by')
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['student', 'job']
        ordering = ['-saved_at']

    def __str__(self):
        return f"{self.student.user.username} saved {self.job.title}"


class Interview(models.Model):
    """Interview scheduling model"""

    TYPE_CHOICES = [
        ('phone', 'Phone Screen'),
        ('video', 'Video Interview'),
        ('in_person', 'In-Person'),
        ('technical', 'Technical Round'),
        ('hr', 'HR Round'),
        ('panel', 'Panel Interview'),
    ]

    STATUS_CHOICES = [
        ('scheduled', 'Scheduled'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected by Candidate'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
        ('rescheduled', 'Rescheduled'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name='interviews')
    interview_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='video')
    scheduled_at = models.DateTimeField()
    duration_minutes = models.IntegerField(default=60)
    meeting_link = models.URLField(blank=True)
    location = models.CharField(max_length=255, blank=True)
    interviewer_name = models.CharField(max_length=100, blank=True)
    interviewer_email = models.EmailField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='scheduled')
    notes = models.TextField(blank=True)
    feedback = models.TextField(blank=True)
    rating = models.IntegerField(null=True, blank=True, help_text='1-5 rating')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['scheduled_at']

    def __str__(self):
        return f"Interview: {self.application.student.user.full_name} for {self.application.job.title}"


class JobRecommendation(models.Model):
    """AI-generated job recommendations"""
    student = models.ForeignKey(
        'accounts.StudentProfile', on_delete=models.CASCADE, related_name='recommendations'
    )
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='recommended_to')
    match_score = models.FloatField(default=0)
    matched_skills = models.TextField(blank=True, help_text='JSON list of matched skills')
    missing_skills = models.TextField(blank=True, help_text='JSON list of missing skills')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['student', 'job']
        ordering = ['-match_score']

    def __str__(self):
        return f"{self.student.user.username} → {self.job.title} ({self.match_score:.0f}%)"
