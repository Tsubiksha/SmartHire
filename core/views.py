"""
SmartHire - Core Views
Landing page, analytics, chatbot, settings
"""

from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST


def landing_page(request):
    """Public landing page"""
    if request.user.is_authenticated:
        return redirect('dashboard')

    from jobs.models import Job
    from accounts.models import CompanyProfile
    featured_jobs = Job.objects.filter(status='active', is_featured=True)[:6]
    if featured_jobs.count() < 3:
        featured_jobs = Job.objects.filter(status='active')[:6]

    stats = {
        'jobs': Job.objects.filter(status='active').count(),
        'companies': CompanyProfile.objects.filter(verification_status='verified').count(),
    }

    return render(request, 'core/landing.html', {
        'featured_jobs': featured_jobs,
        'stats': stats,
    })


@login_required
def chatbot_view(request):
    """AI Chatbot assistant"""
    return render(request, 'core/chatbot.html', {'page_title': 'AI Assistant'})


@login_required
@require_POST
def chatbot_api(request):
    """Chatbot API endpoint"""
    import json
    data = json.loads(request.body)
    message = data.get('message', '').lower().strip()

    from jobs.models import Job
    from core.recommendation_engine import recommend_jobs

    response = ''
    suggestions = []

    if any(kw in message for kw in ['suggest job', 'recommend job', 'find job', 'job for me']):
        if request.user.is_student:
            student = request.user.student_profile
            jobs = Job.objects.filter(status='active')
            recs = recommend_jobs(student, jobs, top_n=3)
            if recs:
                job_list_text = '\n'.join([
                    f"• {r['job'].title} at {r['job'].company.company_name} ({r['match_score']:.0f}% match)"
                    for r in recs
                ])
                response = f"Based on your skills, here are your top job matches:\n\n{job_list_text}\n\nVisit the Jobs page to see all recommendations!"
                suggestions = ['View all jobs', 'Update my skills', 'Check resume score']
            else:
                response = "I couldn't find strong matches yet. Try updating your skills profile for better recommendations!"
        else:
            response = "Job recommendations are available for students. Please log in as a student."

    elif any(kw in message for kw in ['improve resume', 'resume tips', 'resume feedback']):
        if request.user.is_student:
            student = request.user.student_profile
            if student.resume_score:
                response = (
                    f"Your current resume ATS score is {student.resume_score}%.\n\n"
                    "Tips to improve:\n"
                    "- Add quantified achievements\n"
                    "- Include GitHub and LinkedIn links\n"
                    "- Add clear sections: Experience, Education, Skills, Projects\n"
                    "- Keep resume 400-700 words"
                )
            else:
                response = "Upload your resume first to get personalized improvement suggestions!"
            suggestions = ['Upload resume', 'View resume analysis', 'Check skill gap']
        else:
            response = "Resume tips are available for students."

    elif any(kw in message for kw in ['skill gap', 'what to learn', 'missing skills']):
        if request.user.is_student:
            student = request.user.student_profile
            from core.recommendation_engine import analyze_skill_gap
            jobs = Job.objects.filter(status='active')
            gap = analyze_skill_gap(student, jobs_queryset=jobs)
            if gap['gap_skills']:
                top_gaps = gap['gap_skills'][:5]
                skill_list = '\n'.join([f"- {s['skill']} (demand: {s['demand']} jobs)" for s in top_gaps])
                response = f"Based on the current job market, you should learn:\n\n{skill_list}"
            else:
                response = "Update your skills profile to get personalized gap analysis!"
            suggestions = ['View full skill gap', 'Browse jobs', 'Update profile']
        else:
            response = "Skill gap analysis is available for students."

    elif any(kw in message for kw in ['top skill', 'trending skill', 'in demand']):
        response = (
            "Currently in-demand tech skills:\n\n"
            "Programming: Python, JavaScript, TypeScript, Go\n"
            "Web: React, Django, FastAPI, Node.js\n"
            "Cloud: AWS, Docker, Kubernetes\n"
            "AI/ML: TensorFlow, PyTorch, LLMs\n"
            "Data: SQL, PostgreSQL, MongoDB\n"
            "DevOps: CI/CD, GitHub Actions, Terraform"
        )
        suggestions = ['View recommended jobs', 'Update my skills', 'Check skill gap']

    elif any(kw in message for kw in ['hello', 'hi', 'hey', 'help']):
        response = (
            "Hello! I'm SmartHire AI Assistant. I can help you with:\n\n"
            "- Job recommendations\n"
            "- Resume improvement tips\n"
            "- Skill gap analysis\n"
            "- Career guidance\n\n"
            "What would you like to know?"
        )
        suggestions = ['Suggest jobs for me', 'Improve my resume', 'Show skill gap']

    else:
        response = (
            "I can help you with:\n"
            "- Job recommendations\n"
            "- Resume improvement tips\n"
            "- Skill gap analysis\n"
            "- In-demand skills\n\n"
            "Try asking: 'Suggest jobs for me'"
        )
        suggestions = ['Suggest jobs for me', 'Resume tips', 'Top skills in demand']

    return JsonResponse({
        'response': response,
        'suggestions': suggestions,
    })
