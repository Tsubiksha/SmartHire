"""
SmartHire - DRF API Views
JWT-protected REST API endpoints
"""

from rest_framework import viewsets, generics, permissions, filters, status
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny, IsAdminUser
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.contrib.auth import get_user_model
from django.db import transaction
from accounts.models import CustomUser, StudentProfile, CompanyProfile
from jobs.models import Job, Application, SavedJob, Interview, JobCategory
from core.models import Notification, ActivityLog
from api.serializers import (
    UserSerializer, StudentProfileSerializer, CompanyProfileSerializer,
    JobListSerializer, JobDetailSerializer, ApplicationSerializer,
    InterviewSerializer, NotificationSerializer, RegisterSerializer, AnalyticsSerializer
)

User = get_user_model()


class IsStudentOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and request.user.role == 'student'


class IsCompanyOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user.is_authenticated
        return request.user.is_authenticated and request.user.role == 'company'


# ---- Auth APIs ----

@api_view(['POST'])
@permission_classes([AllowAny])
def register_api(request):
    """API: Register new user (student or company)"""
    serializer = RegisterSerializer(data=request.data)
    if serializer.is_valid():
        data = serializer.validated_data
        try:
            with transaction.atomic():
                user = CustomUser.objects.create_user(
                    email=data['email'],
                    username=data['username'],
                    password=data['password'],
                    first_name=data['first_name'],
                    last_name=data.get('last_name', ''),
                    role=data['role'],
                )
                if data['role'] == 'student':
                    StudentProfile.objects.create(user=user)
                elif data['role'] == 'company':
                    CompanyProfile.objects.create(
                        user=user,
                        company_name=data.get('company_name', user.username)
                    )
            return Response(
                {'message': 'Registration successful', 'user_id': str(user.id)},
                status=status.HTTP_201_CREATED
            )
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me_api(request):
    """API: Get current user profile"""
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


# ---- Job APIs ----

class JobViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Job CRUD with filtering and search.
    - GET /api/jobs/ — list active jobs
    - GET /api/jobs/{id}/ — job detail
    - POST /api/jobs/ — create job (company only)
    - PATCH /api/jobs/{id}/ — update (company owner only)
    """
    queryset = Job.objects.filter(status='active').select_related('company', 'category')
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'required_skills', 'company__company_name', 'location']
    ordering_fields = ['created_at', 'salary_max', 'deadline']
    ordering = ['-created_at']

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return JobDetailSerializer
        return JobListSerializer

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [IsAuthenticated(), IsCompanyOrReadOnly()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        company = self.request.user.company_profile
        serializer.save(company=company)

    @action(detail=False, methods=['get'])
    def recommended(self, request):
        """GET /api/jobs/recommended/ — AI recommended jobs for student"""
        if not request.user.is_student:
            return Response({'error': 'Students only'}, status=403)
        from core.recommendation_engine import recommend_jobs
        student = request.user.student_profile
        jobs = Job.objects.filter(status='active')
        recs = recommend_jobs(student, jobs, top_n=10)
        result = []
        for rec in recs:
            job_data = JobListSerializer(rec['job']).data
            job_data['match_score'] = rec['match_score']
            job_data['matched_skills'] = rec['matched_skills']
            job_data['missing_skills'] = rec['missing_skills']
            result.append(job_data)
        return Response(result)


class ApplicationViewSet(viewsets.ModelViewSet):
    serializer_class = ApplicationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_student:
            return Application.objects.filter(student=user.student_profile)
        elif user.is_company:
            return Application.objects.filter(job__company=user.company_profile)
        return Application.objects.all()

    def perform_create(self, serializer):
        student = self.request.user.student_profile
        serializer.save(student=student)

    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """PATCH /api/applications/{id}/update_status/"""
        application = self.get_object()
        new_status = request.data.get('status')
        if new_status in dict(Application.STATUS_CHOICES):
            application.status = new_status
            application.save()
            return Response({'status': 'updated', 'new_status': new_status})
        return Response({'error': 'Invalid status'}, status=400)


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.request.user.notifications.all()

    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        notif = self.get_object()
        notif.is_read = True
        notif.save()
        return Response({'status': 'marked as read'})

    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        self.get_queryset().update(is_read=True)
        return Response({'status': 'all marked as read'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def analytics_api(request):
    """GET /api/analytics/ — Platform analytics (admin only)"""
    if not (request.user.is_admin or request.user.is_staff):
        return Response({'error': 'Admin only'}, status=403)

    from django.db.models import Count
    from django.db.models.functions import TruncMonth
    from django.utils import timezone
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
    }

    six_months_ago = timezone.now() - timedelta(days=180)
    monthly_apps = list(
        Application.objects.filter(applied_at__gte=six_months_ago)
        .annotate(month=TruncMonth('applied_at'))
        .values('month')
        .annotate(count=Count('id'))
        .order_by('month')
    )
    for item in monthly_apps:
        item['month'] = item['month'].strftime('%b %Y')

    return Response({
        'stats': stats,
        'monthly_applications': monthly_apps,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def analyze_resume_api(request):
    """POST /api/resume/analyze/ — Analyze uploaded resume"""
    if not request.user.is_student:
        return Response({'error': 'Students only'}, status=403)

    if 'resume' not in request.FILES:
        return Response({'error': 'No resume file provided'}, status=400)

    from core.resume_parser import analyze_resume
    resume_file = request.FILES['resume']
    result = analyze_resume(resume_file)

    if result['success']:
        student = request.user.student_profile
        student.resume_score = result['ats_score']
        if result['tech_skills']:
            student.skills = ', '.join(result['tech_skills'][:15])
        student.save()

    return Response(result)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def skill_gap_api(request):
    """GET /api/skill-gap/ — Skill gap analysis for student"""
    if not request.user.is_student:
        return Response({'error': 'Students only'}, status=403)

    from core.recommendation_engine import analyze_skill_gap
    student = request.user.student_profile
    jobs = Job.objects.filter(status='active')
    gap = analyze_skill_gap(student, jobs_queryset=jobs)
    return Response(gap)
