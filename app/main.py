"""FastAPI backend for the standalone AI Resume Builder Agent."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.config import settings
from app.db import ResumeDatabase
from app.link_analyzer import analyze_all_links
from app.llm_client import llm_client
from app.resume_engine import generate_resume_pdf

app = FastAPI(title="AI Resume Builder Agent", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db = ResumeDatabase()


class AnalyzeLinksRequest(BaseModel):
    github: str = ""
    linkedin: str = ""
    leetcode: str = ""
    portfolio: str = ""
    pasted_text: str = ""


class GenerateResumeRequest(BaseModel):
    name: str
    email: str = ""
    phone: str = ""
    location: str = ""
    github: str = ""
    linkedin: str = ""
    leetcode: str = ""
    portfolio: str = ""
    credly: str = ""
    target_role: str = "Software Developer"
    tailor_mode: str = "jd"  # "jd" | "general"
    job_description: str = ""
    objective: str = ""
    education: list[dict[str, str]]
    skills: dict[str, str] = {}
    internship: dict[str, Any] = {}
    projects: list[dict[str, Any]] = []
    certifications: str = ""
    achievements: str = ""


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "llm_configured": llm_client.is_configured(),
        "llm_provider": llm_client.provider_name(),
        "db_mode": "postgres" if db.use_postgres else "sqlite",
    }


@app.post("/api/analyze-links")
async def api_analyze_links(req: AnalyzeLinksRequest) -> dict[str, Any]:
    return await analyze_all_links(
        github=req.github,
        linkedin=req.linkedin,
        leetcode=req.leetcode,
        portfolio=req.portfolio,
        pasted_text=req.pasted_text,
    )


@app.post("/api/generate-resume")
async def api_generate_resume(req: GenerateResumeRequest) -> dict[str, Any]:
    payload = req.model_dump()
    try:
        res = await generate_resume_pdf(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    db.save_resume_record(
        candidate_name=req.name,
        target_role=req.target_role,
        pdf_filename=res["pdf_filename"],
        objective=res["objective"],
        payload=payload,
    )
    return res


@app.get("/api/resumes/{filename}")
def serve_resume(filename: str) -> FileResponse:
    safe_name = filename.replace("/", "").replace("\\", "")
    path = settings.resumes_dir / safe_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Resume PDF not found")
    return FileResponse(str(path), media_type="application/pdf", filename=safe_name)


@app.get("/api/history")
def list_history() -> dict[str, Any]:
    return {"items": db.list_history(limit=20)}


frontend_dist = settings.base_dir / "frontend" / "dist"
if frontend_dist.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
