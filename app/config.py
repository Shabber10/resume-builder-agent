"""Configuration for the standalone AI Resume Builder Agent."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


@dataclass
class Settings:
    base_dir: Path = BASE_DIR
    resumes_dir: Path = BASE_DIR / "resumes"
    templates_dir: Path = BASE_DIR / "app" / "templates"
    data_dir: Path = BASE_DIR / "data"
    database_url: str = os.getenv("DATABASE_URL", "")
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")
    anthropic_api_key: str = os.getenv("ANTHROPIC_API_KEY", "")
    github_pat: str = os.getenv("GITHUB_PAT", "")


settings = Settings()
settings.resumes_dir.mkdir(parents=True, exist_ok=True)
settings.data_dir.mkdir(parents=True, exist_ok=True)
