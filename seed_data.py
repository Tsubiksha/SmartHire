"""
SmartHire - Seed Demo Data Script
Creates demo admin, student, company accounts and sample jobs
Run: python manage.py shell < seed_data.py
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smarthire.settings')
django.setup()

from django.utils import timezone
from accounts.models import CustomUser, StudentProfile, CompanyProfile
from jobs.models import Job, JobCategory
from core.models import SiteSettings, Notification

print("🌱 Seeding SmartHire demo data...")

# Site Settings
settings, _ = SiteSettings.objects.get_or_create(pk=1)
settings.platform_name = "SmartHire"
settings.platform_tagline = "Intelligent Campus Recruitment Platform"
settings.allow_student_registration = True
settings.allow_company_registration = True
settings.email_notifications_enabled = True
settings.save()
print("✅ Site settings configured")

# Create Admin
if not CustomUser.objects.filter(email='admin@smarthire.com').exists():
    admin = CustomUser.objects.create_superuser(
        email='admin@smarthire.com', username='admin',
        password='Admin@123', first_name='Super', last_name='Admin'
    )
    admin.role = 'admin'
    admin.save()
    print("✅ Admin: admin@smarthire.com / Admin@123")

# Create Student
if not CustomUser.objects.filter(email='student@test.com').exists():
    student_user = CustomUser.objects.create_user(
        email='student@test.com', username='subiksha',
        password='Student@123', first_name='Subiksha', last_name='Kumar', role='student'
    )
    StudentProfile.objects.create(
        user=student_user,
        college='IIT Madras', degree='B.Tech', branch='Computer Science',
        graduation_year=2025, cgpa=8.7,
        skills='Python, Django, React, SQL, Machine Learning, Docker, Git, JavaScript',
        bio='Passionate CS student with interest in AI and web development.',
        linkedin_url='https://linkedin.com/in/subiksha',
        github_url='https://github.com/subiksha',
        resume_score=78, is_open_to_work=True,
        profile_completion=85
    )
    print("✅ Student: student@test.com / Student@123")

# Create Company
if not CustomUser.objects.filter(email='company@test.com').exists():
    company_user = CustomUser.objects.create_user(
        email='company@test.com', username='techcorp',
        password='Company@123', first_name='TechCorp', last_name='Recruiter', role='company'
    )
    CompanyProfile.objects.create(
        user=company_user,
        company_name='TechCorp Solutions',
        description='Leading technology company specializing in AI and cloud solutions.',
        industry='Technology', company_size='medium',
        website='https://techcorp.example.com',
        headquarters='Bangalore, India',
        verification_status='verified',
        verified_at=timezone.now()
    )
    print("✅ Company: company@test.com / Company@123")

# Create another verified company
if not CustomUser.objects.filter(email='infosys@test.com').exists():
    inf_user = CustomUser.objects.create_user(
        email='infosys@test.com', username='infosys_hr',
        password='Company@123', first_name='Infosys', last_name='HR', role='company'
    )
    CompanyProfile.objects.create(
        user=inf_user, company_name='Infosys Digital',
        description='Global leader in technology services and consulting.',
        industry='IT Services', company_size='enterprise',
        headquarters='Pune, India', verification_status='verified',
        verified_at=timezone.now()
    )
    print("✅ Company: infosys@test.com / Company@123")

# Job Categories
categories_data = [
    ('Software Engineering', 'code', '#6366f1'),
    ('Data Science & AI', 'chart-bar', '#8b5cf6'),
    ('Product Management', 'clipboard', '#ec4899'),
    ('DevOps & Cloud', 'cloud', '#06b6d4'),
    ('Design & UX', 'paint-brush', '#f59e0b'),
    ('Marketing', 'megaphone', '#10b981'),
]
categories = {}
for name, icon, color in categories_data:
    cat, _ = JobCategory.objects.get_or_create(name=name, defaults={'icon': icon, 'color': color})
    categories[name] = cat

# Sample Jobs
techcorp = CompanyProfile.objects.filter(company_name='TechCorp Solutions').first()
infosys = CompanyProfile.objects.filter(company_name='Infosys Digital').first()

jobs_data = [
    {
        'title': 'Python Django Backend Developer',
        'company': techcorp,
        'category': categories['Software Engineering'],
        'description': 'We are looking for a skilled Python Django developer to build scalable backend APIs and microservices for our AI platform.',
        'required_skills': 'Python, Django, REST API, PostgreSQL, Docker, Git',
        'nice_to_have_skills': 'Celery, Redis, Kubernetes, AWS',
        'job_type': 'full_time', 'experience_level': 'junior',
        'location': 'Bangalore, India', 'salary_min': 600000, 'salary_max': 1200000,
        'openings': 3, 'status': 'active', 'is_featured': True,
    },
    {
        'title': 'Machine Learning Engineer Intern',
        'company': techcorp,
        'category': categories['Data Science & AI'],
        'description': 'Join our AI team to build and deploy machine learning models for our recommendation and NLP systems.',
        'required_skills': 'Python, Machine Learning, TensorFlow, scikit-learn, SQL, pandas',
        'nice_to_have_skills': 'PyTorch, Hugging Face, MLflow',
        'job_type': 'internship', 'experience_level': 'fresher',
        'location': 'Hyderabad, India', 'salary_min': 25000, 'salary_max': 40000,
        'openings': 5, 'status': 'active', 'is_featured': True,
    },
    {
        'title': 'React.js Frontend Developer',
        'company': infosys,
        'category': categories['Software Engineering'],
        'description': 'Build modern, responsive web applications using React.js and Next.js for enterprise clients.',
        'required_skills': 'React, JavaScript, TypeScript, Tailwind CSS, REST API, Git',
        'nice_to_have_skills': 'Next.js, Redux, GraphQL, Testing',
        'job_type': 'full_time', 'experience_level': 'junior',
        'location': 'Pune, India', 'salary_min': 500000, 'salary_max': 1000000,
        'openings': 4, 'status': 'active',
    },
    {
        'title': 'Full Stack Developer (MERN)',
        'company': infosys,
        'category': categories['Software Engineering'],
        'description': 'Work on full-stack projects using MongoDB, Express, React, and Node.js for digital transformation.',
        'required_skills': 'React, Node.js, MongoDB, Express, JavaScript, Docker',
        'nice_to_have_skills': 'AWS, TypeScript, Redis',
        'job_type': 'full_time', 'experience_level': 'mid',
        'location': 'Remote', 'is_remote': True,
        'salary_min': 800000, 'salary_max': 1500000,
        'openings': 2, 'status': 'active',
    },
    {
        'title': 'Data Science Analyst',
        'company': techcorp,
        'category': categories['Data Science & AI'],
        'description': 'Analyze large datasets to extract insights and build predictive models for business decision-making.',
        'required_skills': 'Python, SQL, pandas, numpy, scikit-learn, Tableau, Statistics',
        'nice_to_have_skills': 'Spark, Hadoop, Power BI',
        'job_type': 'full_time', 'experience_level': 'fresher',
        'location': 'Chennai, India', 'salary_min': 500000, 'salary_max': 900000,
        'openings': 3, 'status': 'active',
    },
    {
        'title': 'DevOps Engineer',
        'company': infosys,
        'category': categories['DevOps & Cloud'],
        'description': 'Design and maintain CI/CD pipelines, manage cloud infrastructure on AWS/Azure, and ensure platform reliability.',
        'required_skills': 'Docker, Kubernetes, AWS, Terraform, Linux, Jenkins, Git',
        'nice_to_have_skills': 'Ansible, Prometheus, Grafana',
        'job_type': 'full_time', 'experience_level': 'mid',
        'location': 'Mumbai, India', 'salary_min': 900000, 'salary_max': 1800000,
        'openings': 2, 'status': 'active',
    },
]

for jd in jobs_data:
    if not Job.objects.filter(title=jd['title'], company=jd['company']).exists():
        Job.objects.create(**jd)
        print(f"✅ Job: {jd['title']}")

# Welcome notification for student
student_profile = StudentProfile.objects.filter(college='IIT Madras').first()
if student_profile:
    Notification.objects.get_or_create(
        recipient=student_profile.user,
        title='Welcome to SmartHire! 🎉',
        defaults={
            'type': 'system',
            'message': 'Complete your profile and upload your resume to get AI-powered job recommendations!',
            'action_url': '/profile/',
        }
    )

print("\n🚀 SmartHire seeded successfully!")
print("=" * 50)
print("Credentials:")
print("  Admin:   admin@smarthire.com / Admin@123")
print("  Student: student@test.com   / Student@123")
print("  Company: company@test.com   / Company@123")
print("=" * 50)
print("Run: python manage.py runserver")
