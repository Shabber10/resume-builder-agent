"""ATS 1-Page Resume Builder Engine with strict Education validation & link-grounded tailoring."""

from __future__ import annotations

import copy
import re
import time
from typing import Any

from jinja2 import Environment, FileSystemLoader

from app.config import settings
from app.llm_client import llm_client

_MONTH_MAP = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}


def _slug(text: str, max_len: int = 28) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", (text or "").strip()).strip("_")[:max_len] or "Resume"


def _project_sort_key(proj: dict[str, Any]) -> tuple[int, int]:
    date_str = (proj.get("date") or "").lower()
    matches = re.findall(r"([a-z]+)\s+(20\d{2})", date_str)
    if matches:
        mon_str, yr_str = matches[-1]
        return (int(yr_str), _MONTH_MAP.get(mon_str, 0))
    yr_match = re.findall(r"(20\d{2})", date_str)
    return (int(yr_match[-1]) if yr_match else 0, 0)


def _order_skill_rows(skills: dict[str, str], jd_text: str = "") -> list[tuple[str, str]]:
    labels = {
        "languages": "Programming Languages",
        "frontend": "Frontend",
        "backend": "Backend & APIs",
        "databases": "Databases",
        "ai_automation": "AI & Automation",
        "tools": "Tools & Platforms",
    }
    jd_low = (jd_text or "").lower()
    seen: set[str] = set()
    rows: list[tuple[str, str]] = []
    for k, label in labels.items():
        items = [s.strip() for s in str(skills.get(k) or "").split(",") if s.strip()]
        deduped = []
        for it in items:
            if it.lower() not in seen:
                seen.add(it.lower())
                deduped.append(it)
        if jd_low:
            deduped.sort(key=lambda s: 0 if any(tok in jd_low for tok in re.split(r"[\s/().]+", s.lower()) if len(tok) > 1) else 1)
        if deduped:
            rows.append((label, ", ".join(deduped)))
    return rows


def _extract_jd_matched_keywords(payload: dict[str, Any], jd_text: str) -> list[str]:
    if not jd_text.strip():
        return []
    jd_low = jd_text.lower()
    pool: list[str] = []
    for v in (payload.get("skills") or {}).values():
        pool.extend([s.strip() for s in str(v or "").split(",") if s.strip()])
    matched: list[str] = []
    for skill in pool:
        if any(tok in jd_low for tok in re.split(r"[\s/().]+", skill.lower()) if len(tok) > 1):
            if skill not in matched:
                matched.append(skill)
    return matched[:15]


def _build_default_objective(payload: dict[str, Any]) -> str:
    role = (payload.get("target_role") or "Software Developer").strip()
    edu = (payload.get("education") or [{}])[0]
    degree = edu.get("degree") or "Computer Science graduate"
    skills_dict = payload.get("skills") or {}
    top_skills = []
    for key in ("languages", "frontend", "backend", "ai_automation"):
        for s in str(skills_dict.get(key) or "").split(","):
            st = s.strip()
            if st and st not in top_skills:
                top_skills.append(st)
            if len(top_skills) >= 4:
                break
        if len(top_skills) >= 4:
            break
    skill_phrase = ", ".join(top_skills) if top_skills else "Python, JavaScript, and SQL"
    return (
        f"{degree} with practical experience in {skill_phrase} and building end-to-end software applications. "
        f"Seeking an entry-level {role} position to develop reliable, scalable solutions and contribute to engineering teams."
    )


async def render_resume_html(payload: dict[str, Any]) -> tuple[str, str, list[str]]:
    education = [e for e in (payload.get("education") or []) if (e.get("institution") or "").strip() and (e.get("degree") or "").strip()]
    if not education:
        raise ValueError("At least one Education entry (Institution & Degree) is mandatory.")

    tailor_mode = (payload.get("tailor_mode") or "jd").strip().lower()
    target_role = (payload.get("target_role") or "Software Developer").strip()
    jd = (payload.get("job_description") or "").strip()
    if tailor_mode == "jd" and not jd:
        raise ValueError("Please paste the Job Description (JD) to tailor your resume, or switch to 'General Resume (No JD)' mode.")

    objective = (payload.get("objective") or "").strip() or _build_default_objective(payload)
    jd_combo = f"{target_role} {jd}".lower()

    projects = [copy.deepcopy(p) for p in (payload.get("projects") or []) if (p.get("name") or "").strip()]
    if jd:
        def _proj_relevance(p: dict[str, Any]) -> tuple[int, tuple[int, int]]:
            p_txt = f"{p.get('name', '')} {p.get('stack', '')} {' '.join(p.get('bullets') or [])}".lower()
            tokens = [t for t in re.split(r"[^a-z0-9+#.]+", p_txt) if len(t) > 2]
            rel = sum(1 for t in set(tokens) if t in jd_combo)
            return (rel, _project_sort_key(p))
        projects.sort(key=_proj_relevance, reverse=True)
    else:
        projects.sort(key=_project_sort_key, reverse=True)
    projects = projects[:3]
    projects.sort(key=_project_sort_key, reverse=True)
    for p in projects:
        p["bullets"] = [b.strip() for b in (p.get("bullets") or []) if b.strip()][:3]

    intern = copy.deepcopy(payload.get("internship") or {})
    intern["bullets"] = [b.strip() for b in (intern.get("bullets") or []) if b.strip()][:3]

    # LLM tailoring for Career Objective (and JD-aligned phrasing using only verified facts)
    if not (payload.get("objective") or "").strip() and llm_client.is_configured():
        prompt = f"""Write a 2-3 line (35-55 word) ATS Career Objective with zero personal pronouns (no I, my, me).
Only mention skills and projects that appear in the verified candidate data below.
Target Role: {target_role}
Education: {education[0].get('degree')} at {education[0].get('institution')}
Verified Skills: {payload.get('skills')}
Projects: {[p.get('name') for p in projects]}
Job Description: {jd[:1500] if jd else 'General entry-level software role'}
Return JSON: {{"objective": "..."}}"""
        res = await llm_client.complete_json(prompt)
        if res and isinstance(res.get("objective"), str) and 150 <= len(res["objective"].strip()) <= 360:
            objective = res["objective"].strip()

    matched_keywords = _extract_jd_matched_keywords(payload, jd)

    gh = (payload.get("github") or "").strip()
    li = (payload.get("linkedin") or "").strip()
    gh_short = re.sub(r"^https?://(www\.)?", "", gh).rstrip("/") if gh else ""
    li_short = re.sub(r"^https?://(www\.)?", "", li).rstrip("/") if li else ""

    env = Environment(loader=FileSystemLoader(str(settings.templates_dir)))
    template = env.get_template("resume_ats.html")
    html = template.render(
        name=(payload.get("name") or "CANDIDATE NAME").strip().upper(),
        email=(payload.get("email") or "").strip(),
        phone=(payload.get("phone") or "").strip(),
        location=(payload.get("location") or "").strip(),
        github=gh,
        github_short=gh_short,
        linkedin=li,
        linkedin_short=li_short,
        portfolio=(payload.get("portfolio") or "").strip(),
        credly=(payload.get("credly") or "").strip(),
        objective=objective,
        education=education,
        skill_rows=_order_skill_rows(payload.get("skills") or {}, jd),
        internship=intern,
        projects=projects,
        certifications=(payload.get("certifications") or "").strip(),
        achievements=(payload.get("achievements") or "").strip(),
    )
    return html, objective, matched_keywords


async def generate_resume_pdf(payload: dict[str, Any]) -> dict[str, Any]:
    from playwright.async_api import async_playwright

    html, objective, matched_keywords = await render_resume_html(payload)
    name_slug = _slug(payload.get("name") or "Candidate", 20)
    role_slug = _slug(payload.get("target_role") or "Resume", 28)
    filename = f"{name_slug}_{role_slug}_{int(time.time())}.pdf"
    pdf_path = settings.resumes_dir / filename

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 710, "height": 1060})
        await page.set_content(html, wait_until="load")
        await page.emulate_media(media="print")
        # Guarantee strict 1-page A4 fit by progressively compacting spacing if height > 1030px
        await page.evaluate("""() => {
            const fit = () => document.body.scrollHeight <= 1035;
            if (!fit()) {
                document.body.style.fontSize = '9.2pt';
                document.body.style.lineHeight = '1.18';
                document.querySelectorAll('section').forEach(s => s.style.marginBottom = '4px');
            }
            if (!fit()) {
                document.body.style.fontSize = '8.7pt';
                document.body.style.lineHeight = '1.13';
                document.querySelectorAll('.item').forEach(s => s.style.marginBottom = '2.5px');
            }
        }""")
        await page.pdf(
            path=str(pdf_path),
            format="A4",
            print_background=True,
            margin={"top": "8.5mm", "right": "12mm", "bottom": "8.5mm", "left": "12mm"},
        )
        await browser.close()

    return {
        "pdf_filename": filename,
        "pdf_path": str(pdf_path),
        "pdf_url": f"/api/resumes/{filename}",
        "objective": objective,
        "matched_keywords": matched_keywords,
    }
