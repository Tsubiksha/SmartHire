"""
SmartHire - Job Recommendation Engine
AI-powered job matching using TF-IDF + Cosine Similarity
"""

import json
import logging
import re

logger = logging.getLogger(__name__)


def normalize_skills(skills_text):
    """Normalize skills text for vectorization"""
    if isinstance(skills_text, list):
        return ' '.join(skills_text).lower()
    return skills_text.lower() if skills_text else ''


def get_skill_overlap(student_skills, job_skills):
    """Calculate exact skill overlap between student and job"""
    if not student_skills or not job_skills:
        return [], [], 0

    student_set = set(s.strip().lower() for s in student_skills)
    job_set = set(s.strip().lower() for s in job_skills)

    matched = []
    missing = []

    for skill in job_set:
        # Fuzzy match: check if skill appears in any student skill
        found = False
        for student_skill in student_set:
            if skill in student_skill or student_skill in skill:
                found = True
                break
        if found:
            matched.append(skill.title())
        else:
            missing.append(skill.title())

    score = int((len(matched) / len(job_set)) * 100) if job_set else 0
    return matched, missing, score


def calculate_tfidf_similarity(text1, text2):
    """Calculate TF-IDF cosine similarity between two skill texts"""
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        import numpy as np

        corpus = [text1, text2]
        vectorizer = TfidfVectorizer(
            analyzer='word',
            ngram_range=(1, 2),
            min_df=1,
            stop_words='english'
        )
        tfidf_matrix = vectorizer.fit_transform(corpus)
        similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])
        return float(similarity[0][0])
    except Exception as e:
        logger.warning(f"TF-IDF similarity failed: {e}")
        return 0.0


def calculate_match_score(student_profile, job):
    """
    Calculate comprehensive match score between student and job.
    Uses TF-IDF similarity + skill overlap + experience bonus.
    Returns score 0-100 and metadata.
    """
    student_skills = student_profile.get_skills_list() if hasattr(student_profile, 'get_skills_list') else []
    job_skills = job.get_required_skills_list()

    # Skill overlap (50% weight)
    matched_skills, missing_skills, overlap_score = get_skill_overlap(student_skills, job_skills)

    # TF-IDF similarity (30% weight)
    student_text = normalize_skills(student_skills) + ' ' + (
        student_profile.bio if hasattr(student_profile, 'bio') and student_profile.bio else ''
    )
    job_text = normalize_skills(job_skills) + ' ' + job.description[:500]
    tfidf_score = calculate_tfidf_similarity(student_text, job_text) * 100

    # Experience level bonus (20% weight)
    exp_bonus = 0
    if hasattr(student_profile, 'graduation_year') and student_profile.graduation_year:
        from django.utils import timezone
        current_year = timezone.now().year
        years_since_grad = current_year - student_profile.graduation_year
        exp_level = job.experience_level if hasattr(job, 'experience_level') else 'fresher'

        if exp_level == 'fresher' and years_since_grad <= 1:
            exp_bonus = 20
        elif exp_level == 'junior' and 1 <= years_since_grad <= 3:
            exp_bonus = 15
        elif exp_level == 'mid' and 3 <= years_since_grad <= 5:
            exp_bonus = 15
        elif years_since_grad == 0:  # Still studying
            exp_bonus = 10

    # Weighted final score
    final_score = (overlap_score * 0.5) + (tfidf_score * 0.3) + (exp_bonus * 1.0)
    final_score = min(100, max(0, final_score))

    return {
        'score': round(final_score, 1),
        'overlap_score': overlap_score,
        'tfidf_score': round(tfidf_score, 1),
        'exp_bonus': exp_bonus,
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
    }


def recommend_jobs(student_profile, jobs_queryset, top_n=10):
    """
    Generate personalized job recommendations for a student.
    Returns top N jobs sorted by match score.
    """
    recommendations = []

    for job in jobs_queryset:
        if not job.is_active:
            continue

        result = calculate_match_score(student_profile, job)
        score = result['score']

        if score > 5:  # Only recommend jobs with >5% match
            recommendations.append({
                'job': job,
                'match_score': score,
                'matched_skills': result['matched_skills'],
                'missing_skills': result['missing_skills'],
                'overlap_score': result['overlap_score'],
            })

    # Sort by match score descending
    recommendations.sort(key=lambda x: x['match_score'], reverse=True)
    return recommendations[:top_n]


def rank_applicants(job, applications_queryset):
    """
    Rank applicants for a job by AI match score.
    Returns ranked list of applications with scores.
    """
    ranked = []

    job_skills = job.get_required_skills_list()
    job_text = normalize_skills(job_skills) + ' ' + job.description[:300]

    for application in applications_queryset:
        student = application.student
        student_skills = student.get_skills_list()
        student_text = normalize_skills(student_skills)

        matched, missing, overlap = get_skill_overlap(student_skills, job_skills)
        tfidf_sim = calculate_tfidf_similarity(student_text, job_text) * 100

        # Resume score bonus
        resume_bonus = (student.resume_score or 0) * 0.1  # Up to 10 pts bonus

        final_score = (overlap * 0.5) + (tfidf_sim * 0.3) + (resume_bonus * 0.2)
        final_score = min(100, max(0, final_score))

        # Update application match score
        application.match_score = round(final_score)
        application.save(update_fields=['match_score'])

        ranked.append({
            'application': application,
            'student': student,
            'match_score': round(final_score, 1),
            'matched_skills': matched,
            'missing_skills': missing,
            'resume_score': student.resume_score,
        })

    ranked.sort(key=lambda x: x['match_score'], reverse=True)
    return ranked


def analyze_skill_gap(student_profile, target_job_title=None, jobs_queryset=None):
    """
    Analyze skill gap between student skills and market demand.
    Returns skills to learn with priority.
    """
    student_skills = set(s.lower() for s in student_profile.get_skills_list())

    # Collect all required skills from job market
    market_skills = {}
    if jobs_queryset:
        for job in jobs_queryset:
            for skill in job.get_required_skills_list():
                skill_lower = skill.lower()
                market_skills[skill_lower] = market_skills.get(skill_lower, 0) + 1

    # Sort skills by demand
    sorted_demand = sorted(market_skills.items(), key=lambda x: x[1], reverse=True)

    gap_skills = []
    already_have = []

    for skill, demand in sorted_demand[:30]:  # Top 30 demanded skills
        if any(skill in ss or ss in skill for ss in student_skills):
            already_have.append({'skill': skill.title(), 'demand': demand})
        else:
            gap_skills.append({'skill': skill.title(), 'demand': demand, 'priority': 'high' if demand > 3 else 'medium'})

    return {
        'gap_skills': gap_skills[:15],
        'already_have': already_have[:15],
        'total_market_skills': len(market_skills),
        'student_skill_count': len(student_skills),
        'gap_count': len(gap_skills),
    }
