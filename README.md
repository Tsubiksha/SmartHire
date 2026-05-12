# SmartHire — AI-Powered Intelligent Campus Recruitment Platform

## Overview

SmartHire is an AI-powered campus recruitment platform developed using Django and modern web technologies. The platform connects students, companies, and administrators through a centralized recruitment ecosystem with smart job recommendations, resume analysis, analytics dashboards, and role-based access control.

Unlike traditional job portals, SmartHire focuses on:

* Intelligent skill-based job matching
* AI-powered resume analysis
* Resume ranking for recruiters
* Company verification workflow
* Real-time recruitment analytics
* Secure role-based access

The project is designed as a scalable enterprise-style recruitment platform suitable for campus hiring, internships, and placement drives.

---

# Project Objectives

Traditional job portals often:

* show random job listings
* lack personalization
* provide poor candidate filtering
* offer limited recruiter insights

SmartHire solves these problems by:

* matching students with relevant jobs based on skills
* analyzing resumes using AI/NLP
* ranking applicants automatically
* helping companies filter candidates efficiently
* providing analytics dashboards for all roles

---

# Key Features

## Authentication & Authorization

* Custom User Model
* Role-Based Access Control (RBAC)
* Student Login/Register
* Company Login/Register
* Admin Login
* JWT Authentication Ready
* Protected Routes & Middleware

## Student Features

* Student Dashboard
* Profile Management
* Resume Upload
* AI Resume Analysis
* Skill Management
* Smart Job Recommendations
* Apply for Jobs
* Track Applications
* Saved Jobs / Wishlist
* Interview Tracking
* Skill Gap Analysis

## Company Features

* Company Dashboard
* Company Verification Workflow
* Company Profile Management
* Job Posting
* Manage Jobs
* Applicant Management
* Resume Ranking
* Candidate Shortlisting
* Interview Scheduling
* Recruitment Analytics

## Admin Features

* Admin Dashboard
* User Management
* Company Verification
* Job Monitoring
* Application Monitoring
* Activity Logs
* Analytics Dashboard
* Platform Settings

## AI Features

* Resume Parsing
* Skill Extraction
* ATS Resume Score
* TF-IDF Job Matching
* Cosine Similarity Matching
* Smart Recommendations
* Resume Ranking
* Skill Gap Detection
* AI Resume Suggestions

## Analytics Features

* Total Users
* Total Jobs
* Total Applications
* Hiring Funnel
* Job Trends
* Application Analytics
* Skill Demand Analysis
* User Distribution Charts

---

# Tech Stack

## Backend

* Django
* Django REST Framework (DRF)
* Python
* SQLite / PostgreSQL

## Frontend

* HTML
* Tailwind CSS
* JavaScript
* Chart.js
* ApexCharts

## AI / NLP

* scikit-learn
* spaCy
* PyPDF2
* pdfplumber
* Regex
* TF-IDF
* Cosine Similarity

## Authentication

* Django Authentication
* JWT Authentication
* Role-Based Access Control

## Other Tools

* Git & GitHub
* VS Code
* Django Middleware
* Django ORM

---

# Roles in SmartHire

## 1. Student

Students can:

* Register/Login
* Upload Resume
* Manage Profile
* View Jobs
* Apply for Jobs
* Save Jobs
* Track Applications
* View Interview Schedule
* Receive Notifications

## 2. Company

Companies can:

* Register/Login
* Upload Verification Documents
* Create Company Profile
* Post Jobs
* Manage Jobs
* View Applicants
* Analyze Resumes
* Rank Candidates
* Shortlist/Reject Candidates
* Schedule Interviews

## 3. Admin

Admin can:

* Manage Users
* Verify Companies
* Monitor Jobs
* Monitor Applications
* View Analytics
* Manage Platform Settings
* View Activity Logs

---

# Company Verification Workflow

```text
Company Registration
        ↓
Company Profile Creation
        ↓
Upload Verification Documents
        ↓
Verification Status = Pending
        ↓
Admin Reviews Company
        ↓
Approved / Rejected
        ↓
Verified Companies Can Post Jobs
```

---

# Resume Analysis Workflow

```text
Upload Resume
      ↓
Extract Resume Text
      ↓
Detect Skills
      ↓
Generate ATS Score
      ↓
Identify Missing Skills
      ↓
Generate Suggestions
```

---

# Job Recommendation Workflow

```text
Student Skills
      ↓
Compare with Job Skills
      ↓
TF-IDF + Cosine Similarity
      ↓
Generate Match Score
      ↓
Recommend Best Jobs
```

---

# Resume Ranking Workflow

```text
Company Posts Job
        ↓
Students Apply
        ↓
System Compares Skills
        ↓
Generate Match Percentage
        ↓
Rank Applicants Automatically
```

---

# Complete System Workflow

```text
Student Registers/Login
        ↓
Uploads Resume
        ↓
AI Resume Analyzer Extracts Skills
        ↓
Recommendation Engine Suggests Jobs
        ↓
Student Applies for Job
        ↓
Company Receives Applicant
        ↓
Resume Ranking System Ranks Candidates
        ↓
Company Shortlists/Rejects Applicants
        ↓
Interview Scheduled
        ↓
Student Receives Notifications
```

---

# Project Architecture

```text
Frontend (HTML + Tailwind CSS)
            ↓
        Django Views
            ↓
      Business Logic
            ↓
        Django ORM
            ↓
    SQLite / PostgreSQL
```

---

# Database Architecture

## Main Tables

| Table Name     | Purpose                  |
| -------------- | ------------------------ |
| CustomUser     | Authentication & Roles   |
| StudentProfile | Student Information      |
| CompanyProfile | Company Information      |
| Skill          | Skill Master Table       |
| StudentSkill   | Student ↔ Skills Mapping |
| Job            | Job Postings             |
| JobSkill       | Job ↔ Skills Mapping     |
| Application    | Job Applications         |
| Resume         | Resume Storage           |
| Notification   | Notifications            |
| Interview      | Interview Scheduling     |
| ActivityLog    | User Activity Tracking   |

---

# Database Relationships

```text
CustomUser
 ├── StudentProfile
 └── CompanyProfile

CompanyProfile
 └── Job

StudentProfile
 └── Application

Job
 └── Application

Application
 └── Interview
```

---

# Main Modules

## Accounts Module

Handles:

* Authentication
* Registration
* Role Management
* Student Profiles
* Company Profiles
* Company Verification

## Jobs Module

Handles:

* Job Listings
* Job Posting
* Applications
* Saved Jobs
* Interviews
* Applicant Management

## Core Module

Handles:

* AI Recommendation Engine
* Resume Analysis
* Middleware
* Permissions
* Activity Logs
* Notifications

## API Module

Handles:

* REST APIs
* JWT Authentication
* API Endpoints
* Frontend Integration

---

# Security Features

* Role-Based Access Control
* Permission Middleware
* Protected Routes
* Company Verification
* Password Hashing
* CSRF Protection
* Secure Authentication

---

# Analytics Dashboard

## Admin Analytics

* Total Users
* Total Students
* Total Companies
* Total Jobs
* Total Applications
* User Growth
* Application Trends

## Company Analytics

* Active Jobs
* Total Applicants
* Hiring Funnel
* Candidate Pipeline
* Job Performance

## Student Analytics

* Profile Completion
* Resume Score
* Application Tracking
* Recommended Jobs

---

# API Endpoints

## Authentication APIs

```text
POST /api/auth/register/
POST /api/auth/login/
POST /api/auth/token/
```

## Job APIs

```text
GET /api/jobs/
POST /api/jobs/create/
GET /api/jobs/<id>/
```

## Application APIs

```text
POST /api/apply/
GET /api/applications/
```

## Analytics APIs

```text
GET /api/analytics/
```

---

# Installation & Setup

## Clone Repository

```bash
git clone https://github.com/your-username/SmartHire.git
cd SmartHire
```

## Create Virtual Environment

```bash
python -m venv venv
```

## Activate Virtual Environment

### Windows

```bash
venv\Scripts\activate
```

### Linux/Mac

```bash
source venv/bin/activate
```

## Install Requirements

```bash
pip install -r requirements.txt
```

## Run Migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

## Create Admin User

```bash
python manage.py createsuperuser
```

## Run Server

```bash
python manage.py runserver
```

---

# Default Admin Login (Development)

```text
Email: admin@smarthire.com
Password: Admin@123
```

---

# Future Improvements

* React Frontend
* AI Chatbot Assistant
* Real-Time Notifications
* Video Interviews
* Email Scheduling
* Mobile Application
* Elasticsearch Integration
* Docker Deployment
* Kubernetes Deployment
* Cloud Hosting

---

# Why This Project is Strong

This project demonstrates:

* Full Stack Development
* Django Architecture
* REST APIs
* AI/NLP Integration
* Authentication & Security
* Database Design
* Role-Based Access Control
* Analytics Dashboards
* Resume Analysis
* Recommendation Systems
* Middleware & Permissions
* Scalable Architecture

---

# Learning Outcomes

Through this project, concepts learned include:

* Django Framework
* Django REST Framework
* JWT Authentication
* Database Relationships
* AI Integration
* Recommendation Systems
* Resume Parsing
* RBAC Implementation
* Dashboard Design
* API Development
* Middleware & Security
* Git & GitHub Workflow

---

# Author

Subiksha T

B.Tech Artificial Intelligence & Data Science

Sri Krishna College of Technology (SKCT)

---

# License

This project is developed for educational, learning, and placement purposes.

---

# Project Status

SmartHire is currently under active development with ongoing enhancements in:

* AI Features
* UI/UX Improvements
* Analytics
* Recommendation Engine
* Resume Analysis
* Enterprise-Level Features
