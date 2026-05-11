"""
SmartHire - DRF Serializers
JWT-protected API serializers for all models
"""

from rest_framework import serializers
from accounts.models import CustomUser, StudentProfile, CompanyProfile
from jobs.models import Job, Application, SavedJob, Interview, JobCategory
from core.models import Notification, ActivityLog


class UserSerializer(serializers.ModelSerializer):
    full_name = serializers.ReadOnlyField()

    class Meta:
        model = CustomUser
        fields = ['id', 'email', 'username', 'first_name', 'last_name',
                  'role', 'phone', 'is_verified', 'full_name', 'date_joined']
        read_only_fields = ['id', 'date_joined']


class StudentProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    skills_list = serializers.SerializerMethodField()

    class Meta:
        model = StudentProfile
        fields = '__all__'

    def get_skills_list(self, obj):
        return obj.get_skills_list()


class CompanyProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = CompanyProfile
        fields = '__all__'


class JobCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = JobCategory
        fields = '__all__'


class JobListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for job listings"""
    company_name = serializers.CharField(source='company.company_name', read_only=True)
    company_logo = serializers.ImageField(source='company.logo', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    required_skills_list = serializers.SerializerMethodField()
    salary_range = serializers.ReadOnlyField()

    class Meta:
        model = Job
        fields = [
            'id', 'title', 'company_name', 'company_logo', 'category_name',
            'job_type', 'experience_level', 'location', 'is_remote',
            'salary_range', 'required_skills_list', 'openings', 'deadline',
            'status', 'views_count', 'applications_count', 'created_at',
        ]

    def get_required_skills_list(self, obj):
        return obj.get_required_skills_list()


class JobDetailSerializer(serializers.ModelSerializer):
    """Full job serializer"""
    company = CompanyProfileSerializer(read_only=True)
    category = JobCategorySerializer(read_only=True)
    required_skills_list = serializers.SerializerMethodField()
    salary_range = serializers.ReadOnlyField()

    class Meta:
        model = Job
        fields = '__all__'

    def get_required_skills_list(self, obj):
        return obj.get_required_skills_list()


class ApplicationSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.user.full_name', read_only=True)
    student_email = serializers.CharField(source='student.user.email', read_only=True)
    job_title = serializers.CharField(source='job.title', read_only=True)
    company_name = serializers.CharField(source='job.company.company_name', read_only=True)

    class Meta:
        model = Application
        fields = '__all__'
        read_only_fields = ['id', 'applied_at', 'match_score']


class InterviewSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(
        source='application.student.user.full_name', read_only=True
    )
    job_title = serializers.CharField(source='application.job.title', read_only=True)

    class Meta:
        model = Interview
        fields = '__all__'


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = '__all__'


class RegisterSerializer(serializers.Serializer):
    """User registration serializer"""
    email = serializers.EmailField()
    username = serializers.CharField(max_length=150)
    password = serializers.CharField(min_length=8, write_only=True)
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100, required=False, default='')
    role = serializers.ChoiceField(choices=['student', 'company'])
    company_name = serializers.CharField(required=False, allow_blank=True)

    def validate_email(self, value):
        if CustomUser.objects.filter(email=value).exists():
            raise serializers.ValidationError("Email already registered.")
        return value

    def validate_username(self, value):
        if CustomUser.objects.filter(username=value).exists():
            raise serializers.ValidationError("Username already taken.")
        return value


class AnalyticsSerializer(serializers.Serializer):
    """Analytics summary serializer"""
    total_users = serializers.IntegerField()
    total_students = serializers.IntegerField()
    total_companies = serializers.IntegerField()
    total_jobs = serializers.IntegerField()
    active_jobs = serializers.IntegerField()
    total_applications = serializers.IntegerField()
    shortlisted_count = serializers.IntegerField()
    selected_count = serializers.IntegerField()
    rejected_count = serializers.IntegerField()
