"""Unit tests for the standalone AI Resume Builder Agent."""

from __future__ import annotations

import asyncio
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app


def test_education_is_mandatory():
    client = TestClient(app)
    resp = client.post(
        "/api/generate-resume",
        json={
            "name": "Test Candidate",
            "target_role": "Backend Developer",
            "education": [],
            "skills": {"languages": "Python"},
        },
    )
    assert resp.status_code == 400
    assert "education" in resp.json()["detail"].lower()


def test_generate_one_page_ats_pdf():
    client = TestClient(app)
    resp = client.post(
        "/api/generate-resume",
        json={
            "name": "Priya Sharma",
            "email": "priya@example.com",
            "phone": "+91 9876543210",
            "location": "Hyderabad, India",
            "github": "https://github.com/priya",
            "linkedin": "https://linkedin.com/in/priya",
            "target_role": "Full Stack Developer",
            "tailor_mode": "jd",
            "job_description": "Looking for a Full Stack Developer with Python, FastAPI, React.js, PostgreSQL, and SQL experience.",
            "education": [
                {
                    "institution": "Parul University",
                    "degree": "B.Tech CSE (CGPA: 8.2 / 10)",
                    "year": "2022 – 2026",
                }
            ],
            "skills": {
                "languages": "Python, JavaScript, SQL",
                "frontend": "React.js, Tailwind CSS",
                "backend": "FastAPI, Node.js, REST APIs",
                "databases": "PostgreSQL, MySQL",
            },
            "internship": {
                "company": "FinCloud",
                "role": "Software Intern",
                "location": "Bengaluru",
                "duration": "Jan 2026 – Apr 2026",
                "bullets": [
                    "Built FastAPI microservices reducing API response latency by 35% across core endpoints."
                ],
            },
            "projects": [
                {
                    "name": "LedgerLite – Billing Platform",
                    "date": "May 2026",
                    "url": "https://github.com/priya/ledgerlite",
                    "bullets": [
                        "Designed a full-stack billing engine with React, FastAPI, and PostgreSQL."
                    ],
                }
            ],
            "certifications": "Cisco Python Essentials",
            "achievements": "Hackathon Winner 2026",
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["pdf_filename"].endswith(".pdf")
    pdf_resp = client.get(data["pdf_url"])
    assert pdf_resp.status_code == 200
    assert len(pdf_resp.content) > 1500
