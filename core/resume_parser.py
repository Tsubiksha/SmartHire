"""
SmartHire - AI Resume Parser
Extracts text, skills, and metadata from PDF/DOCX resumes
"""

import re
import io
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

# Common tech skills master list for extraction
TECH_SKILLS = [
    # Programming Languages
    'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'c', 'go', 'rust',
    'ruby', 'php', 'swift', 'kotlin', 'scala', 'r', 'matlab', 'perl', 'bash',
    # Web Frameworks
    'django', 'flask', 'fastapi', 'spring', 'express', 'nestjs', 'laravel',
    'rails', 'asp.net', 'struts', 'gin', 'fiber',
    # Frontend
    'react', 'vue', 'angular', 'next.js', 'nuxt.js', 'svelte', 'jquery',
    'bootstrap', 'tailwind', 'tailwindcss', 'sass', 'less', 'webpack', 'vite',
    # Databases
    'sql', 'mysql', 'postgresql', 'sqlite', 'mongodb', 'redis', 'cassandra',
    'elasticsearch', 'firebase', 'dynamodb', 'oracle', 'mssql', 'neo4j',
    # Cloud & DevOps
    'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'k8s', 'terraform', 'ansible',
    'jenkins', 'gitlab', 'github actions', 'circleci', 'travis ci', 'helm',
    # AI/ML
    'machine learning', 'deep learning', 'nlp', 'computer vision', 'tensorflow',
    'pytorch', 'keras', 'scikit-learn', 'pandas', 'numpy', 'scipy', 'opencv',
    'huggingface', 'transformers', 'langchain', 'openai', 'llm',
    # Tools & Version Control
    'git', 'github', 'gitlab', 'bitbucket', 'jira', 'confluence', 'slack',
    'figma', 'postman', 'swagger', 'graphql', 'rest api', 'grpc',
    # Mobile
    'android', 'ios', 'react native', 'flutter', 'xamarin', 'ionic',
    # Testing
    'jest', 'pytest', 'selenium', 'cypress', 'playwright', 'junit', 'mocha',
    # Other
    'linux', 'unix', 'agile', 'scrum', 'devops', 'microservices', 'kafka',
    'rabbitmq', 'nginx', 'apache', 'celery', 'websocket', 'oauth', 'jwt',
]

SOFT_SKILLS = [
    'leadership', 'communication', 'teamwork', 'problem solving', 'critical thinking',
    'project management', 'time management', 'adaptability', 'creativity',
    'analytical', 'collaboration', 'mentoring', 'presentation', 'negotiation',
]


def extract_text_from_pdf(file_path_or_file):
    """Extract text from PDF using pdfplumber (primary) or PyPDF2 (fallback)"""
    text = ""
    try:
        import pdfplumber
        if hasattr(file_path_or_file, 'read'):
            file_bytes = file_path_or_file.read()
            file_path_or_file.seek(0)
            with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        else:
            with pdfplumber.open(file_path_or_file) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
    except Exception as e:
        logger.warning(f"pdfplumber failed: {e}. Trying PyPDF2...")
        try:
            import PyPDF2
            if hasattr(file_path_or_file, 'read'):
                file_path_or_file.seek(0)
                reader = PyPDF2.PdfReader(file_path_or_file)
            else:
                with open(file_path_or_file, 'rb') as f:
                    reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                text += page.extract_text() or ""
        except Exception as e2:
            logger.error(f"PyPDF2 also failed: {e2}")
    return text


def extract_text_from_docx(file_path_or_file):
    """Extract text from DOCX files"""
    try:
        from docx import Document
        if hasattr(file_path_or_file, 'read'):
            file_bytes = file_path_or_file.read()
            file_path_or_file.seek(0)
            doc = Document(io.BytesIO(file_bytes))
        else:
            doc = Document(file_path_or_file)
        return "\n".join(para.text for para in doc.paragraphs if para.text.strip())
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return ""


def extract_text_from_resume(resume_file):
    """
    Main entry: extract text from PDF or DOCX resume file.
    Accepts Django FieldFile or path string.
    """
    try:
        if hasattr(resume_file, 'name'):
            ext = Path(resume_file.name).suffix.lower()
        else:
            ext = Path(str(resume_file)).suffix.lower()

        if ext == '.pdf':
            return extract_text_from_pdf(resume_file)
        elif ext in ['.docx', '.doc']:
            return extract_text_from_docx(resume_file)
        else:
            return ""
    except Exception as e:
        logger.error(f"Resume text extraction failed: {e}")
        return ""


def extract_skills(text):
    """Extract skills from resume text using keyword matching"""
    text_lower = text.lower()
    found_tech = []
    found_soft = []

    for skill in TECH_SKILLS:
        # Use word boundary matching
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            found_tech.append(skill.title() if len(skill) > 3 else skill.upper())

    for skill in SOFT_SKILLS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            found_soft.append(skill.title())

    return list(dict.fromkeys(found_tech)), list(dict.fromkeys(found_soft))  # dedupe


def extract_email(text):
    """Extract email from resume text"""
    pattern = r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}'
    match = re.search(pattern, text)
    return match.group(0) if match else ""


def extract_phone(text):
    """Extract phone number from resume text"""
    patterns = [
        r'[\+]?[1-9][0-9 .\-\(\)]{8,15}[0-9]',
        r'\b\d{10}\b',
        r'\b\d{3}[\-. ]\d{3}[\-. ]\d{4}\b',
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0).strip()
    return ""


def extract_github(text):
    """Extract GitHub URL"""
    pattern = r'github\.com/[a-zA-Z0-9\-\_]+'
    match = re.search(pattern, text, re.IGNORECASE)
    return f"https://{match.group(0)}" if match else ""


def extract_linkedin(text):
    """Extract LinkedIn URL"""
    pattern = r'linkedin\.com/in/[a-zA-Z0-9\-\_]+'
    match = re.search(pattern, text, re.IGNORECASE)
    return f"https://www.{match.group(0)}" if match else ""


def calculate_ats_score(text, extracted_skills):
    """
    Calculate ATS (Applicant Tracking System) compatibility score.
    Evaluates formatting, keyword density, sections presence.
    """
    score = 0
    max_score = 100
    breakdown = {}

    # 1. Skills presence (30 pts)
    skill_score = min(30, len(extracted_skills) * 2)
    breakdown['skills'] = skill_score
    score += skill_score

    # 2. Key sections detection (25 pts)
    sections = {
        'education': ['education', 'academic', 'qualification', 'degree'],
        'experience': ['experience', 'work history', 'employment', 'internship'],
        'skills': ['skills', 'technical skills', 'competencies', 'technologies'],
        'projects': ['projects', 'portfolio', 'work samples'],
        'contact': ['email', 'phone', 'linkedin', 'github', 'contact'],
    }
    section_score = 0
    text_lower = text.lower()
    for section, keywords in sections.items():
        if any(kw in text_lower for kw in keywords):
            section_score += 5
    breakdown['sections'] = min(25, section_score)
    score += breakdown['sections']

    # 3. Length check (15 pts)
    word_count = len(text.split())
    if 300 <= word_count <= 800:
        breakdown['length'] = 15
    elif 200 <= word_count < 300 or 800 < word_count <= 1200:
        breakdown['length'] = 10
    elif word_count >= 100:
        breakdown['length'] = 5
    else:
        breakdown['length'] = 0
    score += breakdown['length']

    # 4. Contact info (15 pts)
    contact_score = 0
    if extract_email(text):
        contact_score += 5
    if extract_phone(text):
        contact_score += 5
    if extract_linkedin(text) or extract_github(text):
        contact_score += 5
    breakdown['contact'] = contact_score
    score += contact_score

    # 5. Quantified achievements (15 pts)
    number_pattern = r'\b\d+[\%\+]?\s*(percent|%|users|projects|years?|months?|teams?|members?|clients?|revenue|growth|improvement)?\b'
    numbers_found = len(re.findall(number_pattern, text_lower))
    achievement_score = min(15, numbers_found * 3)
    breakdown['achievements'] = achievement_score
    score += achievement_score

    return min(100, score), breakdown


def analyze_resume(resume_file, job_skills=None):
    """
    Full resume analysis pipeline.
    Returns a comprehensive analysis dict.
    """
    # Extract text
    text = extract_text_from_resume(resume_file)

    if not text or len(text.strip()) < 50:
        return {
            'success': False,
            'error': 'Could not extract text from resume. Ensure it is a valid PDF/DOCX.',
            'text': '',
        }

    # Extract information
    tech_skills, soft_skills = extract_skills(text)
    all_skills = tech_skills + soft_skills
    email = extract_email(text)
    phone = extract_phone(text)
    github = extract_github(text)
    linkedin = extract_linkedin(text)

    # ATS score
    ats_score, ats_breakdown = calculate_ats_score(text, all_skills)

    # Job match analysis
    matched_skills = []
    missing_skills = []
    match_score = 0
    if job_skills:
        job_skills_lower = [s.strip().lower() for s in job_skills]
        resume_skills_lower = [s.lower() for s in all_skills]
        for skill in job_skills_lower:
            if any(skill in rs or rs in skill for rs in resume_skills_lower):
                matched_skills.append(skill.title())
            else:
                missing_skills.append(skill.title())
        match_score = int((len(matched_skills) / len(job_skills_lower)) * 100) if job_skills_lower else 0

    # Improvement suggestions
    suggestions = generate_improvement_suggestions(text, tech_skills, ats_breakdown)

    return {
        'success': True,
        'text': text,
        'word_count': len(text.split()),
        'tech_skills': tech_skills,
        'soft_skills': soft_skills,
        'all_skills': all_skills,
        'email': email,
        'phone': phone,
        'github': github,
        'linkedin': linkedin,
        'ats_score': ats_score,
        'ats_breakdown': ats_breakdown,
        'matched_skills': matched_skills,
        'missing_skills': missing_skills,
        'match_score': match_score,
        'suggestions': suggestions,
    }


def generate_improvement_suggestions(text, skills, ats_breakdown):
    """Generate smart improvement suggestions based on analysis"""
    suggestions = []
    text_lower = text.lower()

    if ats_breakdown.get('sections', 0) < 20:
        suggestions.append({
            'category': 'Structure',
            'icon': '📋',
            'priority': 'high',
            'suggestion': 'Add clear section headers: Education, Experience, Skills, Projects'
        })

    if 'github' not in text_lower and 'portfolio' not in text_lower:
        suggestions.append({
            'category': 'Links',
            'icon': '🔗',
            'priority': 'high',
            'suggestion': 'Add your GitHub profile and portfolio links to showcase your work'
        })

    if len(re.findall(r'\d+', text)) < 5:
        suggestions.append({
            'category': 'Achievements',
            'icon': '📊',
            'priority': 'high',
            'suggestion': 'Quantify your achievements with numbers (e.g., "Improved performance by 40%")'
        })

    if len(skills) < 5:
        suggestions.append({
            'category': 'Skills',
            'icon': '💡',
            'priority': 'medium',
            'suggestion': 'Add more technical skills relevant to your target roles'
        })

    if 'project' not in text_lower:
        suggestions.append({
            'category': 'Projects',
            'icon': '🚀',
            'priority': 'medium',
            'suggestion': 'Add a Projects section with 2-3 significant projects including tech stack used'
        })

    word_count = len(text.split())
    if word_count < 250:
        suggestions.append({
            'category': 'Content',
            'icon': '📝',
            'priority': 'medium',
            'suggestion': f'Your resume is too short ({word_count} words). Aim for 400-600 words.'
        })
    elif word_count > 1000:
        suggestions.append({
            'category': 'Conciseness',
            'icon': '✂️',
            'priority': 'low',
            'suggestion': f'Your resume is too long ({word_count} words). Keep it under 700 words.'
        })

    if 'summary' not in text_lower and 'objective' not in text_lower and 'profile' not in text_lower:
        suggestions.append({
            'category': 'Summary',
            'icon': '✍️',
            'priority': 'low',
            'suggestion': 'Add a professional summary (3-4 lines) highlighting your key strengths'
        })

    return suggestions
