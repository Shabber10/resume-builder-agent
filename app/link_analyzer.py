"""Profile link analyzer for GitHub, GitHub Profile README, Portfolio, LeetCode, and LinkedIn."""

from __future__ import annotations

import asyncio
import re
from datetime import datetime
from typing import Any
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup

from app.config import settings
from app.llm_client import llm_client

SKILL_BUCKETS: dict[str, list[str]] = {
    "languages": ["Python", "JavaScript", "TypeScript", "Java", "C++", "C", "Go", "Rust", "SQL", "HTML5", "CSS3", "Kotlin"],
    "frontend": ["React.js", "React", "Next.js", "Vue.js", "Angular", "Vite", "Tailwind CSS", "Bootstrap", "React Native"],
    "backend": ["Flask", "FastAPI", "Django", "Node.js", "Express.js", "Spring Boot", "REST APIs", "GraphQL"],
    "databases": ["PostgreSQL", "MySQL", "SQLite", "MongoDB", "Redis", "Supabase", "SQLAlchemy"],
    "ai_automation": ["Generative AI", "LLMs", "Gemini API", "OpenAI API", "LangChain", "RAG", "Pytest", "Appium", "Selenium", "Playwright"],
    "tools": ["Git", "GitHub", "Docker", "Kubernetes", "AWS", "Postman", "VS Code", "Render", "Netlify", "Vercel"],
}


def _extract_skills_from_text(text: str) -> dict[str, str]:
    low = (text or "").lower()
    out: dict[str, str] = {}
    for bucket, candidates in SKILL_BUCKETS.items():
        found: list[str] = []
        for skill in candidates:
            pat = rf"(?<![a-z0-9]){re.escape(skill.lower())}(?![a-z0-9])"
            if re.search(pat, low):
                norm = "React.js" if skill == "React" else skill
                if norm not in found:
                    found.append(norm)
        if found:
            out[bucket] = ", ".join(found)
    return out


def _merge_skill_dicts(*dicts: dict[str, str]) -> dict[str, str]:
    merged: dict[str, list[str]] = {k: [] for k in SKILL_BUCKETS}
    for d in dicts:
        for k in SKILL_BUCKETS:
            for item in str(d.get(k) or "").split(","):
                s = item.strip()
                if s and s.lower() not in {x.lower() for x in merged[k]}:
                    merged[k].append(s)
    return {k: ", ".join(v) for k, v in merged.items() if v}


def _fmt_month_year(iso_str: str | None) -> str:
    if not iso_str:
        return ""
    try:
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return dt.strftime("%b %Y")
    except Exception:
        return ""


def _extract_username(url_or_handle: str, domain_hint: str) -> str:
    raw = (url_or_handle or "").strip()
    if not raw:
        return ""
    if "://" in raw or domain_hint in raw.lower():
        parsed = urlparse(raw if "://" in raw else f"https://{raw}")
        parts = [p for p in parsed.path.split("/") if p]
        if not parts:
            return ""
        if domain_hint == "leetcode.com" and parts[0].lower() in ("u", "profile") and len(parts) >= 2:
            return parts[1]
        return parts[0]
    return raw.lstrip("@").split("?")[0].split("/")[0]


async def analyze_github(url_or_user: str) -> dict[str, Any]:
    username = _extract_username(url_or_user, "github.com")
    if not username:
        return {"ok": False, "projects": [], "languages": [], "raw_text": ""}

    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ResumeBuilderAgent/1.0"}
    if settings.github_pat:
        headers["Authorization"] = f"Bearer {settings.github_pat}"

    async with httpx.AsyncClient(headers=headers, timeout=12.0, follow_redirects=True) as client:
        u_resp, readme_main, readme_master = await asyncio.gather(
            client.get(f"https://api.github.com/users/{username}"),
            client.get(f"https://raw.githubusercontent.com/{username}/{username}/main/README.md"),
            client.get(f"https://raw.githubusercontent.com/{username}/{username}/master/README.md"),
            return_exceptions=True,
        )
        readme_text = ""
        for rm in (readme_main, readme_master):
            if not isinstance(rm, Exception) and rm.status_code == 200:
                readme_text = rm.text[:6000]
                break

        if isinstance(u_resp, Exception) or (u_resp.status_code == 403 and not settings.github_pat):
            html_u = await client.get(
                f"https://github.com/{username}?tab=repositories",
                headers={"Accept": "text/html,application/xhtml+xml", "User-Agent": "Mozilla/5.0"},
            )
            if html_u.status_code != 200:
                return {"ok": False, "error": f"GitHub '{username}' unavailable.", "projects": [], "languages": [], "raw_text": readme_text}
            soup = BeautifulSoup(html_u.text, "html.parser")
            name_el = soup.select_one("span.p-name")
            loc_el = soup.select_one("li[itemprop='homeLocation'] span.p-label")
            url_el = soup.select_one("li[itemprop='url'] a")
            projects: list[dict[str, Any]] = []
            langs: list[str] = []
            corpus = [readme_text]
            for li in soup.select("#user-repositories-list li")[:15]:
                if "fork" in (li.get_text(" ", strip=True).lower()[:80]):
                    continue
                a = li.select_one("h3 a")
                if not a:
                    continue
                r_name = a.get_text(strip=True)
                if r_name.lower() == username.lower():
                    continue
                desc_el = li.select_one("p[itemprop='description']")
                desc = desc_el.get_text(strip=True) if desc_el else ""
                lang_el = li.select_one("span[itemprop='programmingLanguage']")
                lang = lang_el.get_text(strip=True) if lang_el else ""
                if lang and lang not in langs:
                    langs.append(lang)
                corpus.append(f"{r_name} {lang} {desc}")
                time_el = li.select_one("relative-time")
                dt_label = _fmt_month_year(time_el.get("datetime")) if time_el else "2026"
                projects.append({
                    "id": r_name.lower().replace("-", "_").replace(" ", "_")[:24],
                    "name": r_name.replace("-", " ").replace("_", " ").title(),
                    "date": dt_label or "2026",
                    "stack": lang or "Software Engineering",
                    "url": f"https://github.com/{username}/{r_name}",
                    "demo": "",
                    "bullets": [desc or f"Engineered {r_name} software application."],
                })
                if len(projects) >= 5:
                    break
            return {
                "ok": True,
                "name": (name_el.get_text(strip=True) if name_el else "") or username,
                "location": loc_el.get_text(strip=True) if loc_el else "",
                "github": f"https://github.com/{username}",
                "github_short": f"github.com/{username}",
                "portfolio": url_el.get("href", "") if url_el else "",
                "languages": langs,
                "projects": projects,
                "raw_text": "\n".join(corpus),
            }

        if u_resp.status_code != 200:
            return {"ok": False, "error": f"GitHub user '{username}' not found ({u_resp.status_code}).", "projects": [], "languages": [], "raw_text": readme_text}

        u = u_resp.json()
        r_resp = await client.get(f"https://api.github.com/users/{username}/repos?sort=pushed&per_page=15")
        repos = r_resp.json() if r_resp.status_code == 200 else []

    projects = []
    langs = []
    corpus = [readme_text, u.get("bio") or ""]
    for repo in repos:
        if repo.get("fork") or (repo.get("name") or "").lower() == username.lower():
            continue
        lang = repo.get("language")
        if lang and lang not in langs:
            langs.append(lang)
        c_date = _fmt_month_year(repo.get("created_at"))
        p_date = _fmt_month_year(repo.get("pushed_at"))
        date_label = c_date if c_date == p_date or not p_date else f"{c_date} – {p_date}"
        desc = (repo.get("description") or f"Developed {repo['name']} software project.").strip()
        topics = " ".join(repo.get("topics") or [])
        corpus.append(f"{repo['name']} {lang or ''} {topics} {desc}")
        projects.append({
            "id": repo["name"].lower().replace("-", "_").replace(" ", "_")[:24],
            "name": repo["name"].replace("-", " ").replace("_", " ").title(),
            "date": date_label or "2026",
            "stack": lang or "Software Engineering",
            "url": repo.get("html_url", ""),
            "demo": repo.get("homepage") or "",
            "bullets": [desc],
        })
        if len(projects) >= 5:
            break

    return {
        "ok": True,
        "name": u.get("name") or username,
        "location": u.get("location") or "",
        "github": u.get("html_url") or f"https://github.com/{username}",
        "github_short": f"github.com/{username}",
        "portfolio": u.get("blog") or "",
        "languages": langs,
        "projects": projects,
        "raw_text": "\n".join(corpus),
    }


async def analyze_portfolio(url: str) -> dict[str, Any]:
    clean = (url or "").strip()
    if not clean:
        return {"ok": False, "raw_text": ""}
    if "://" not in clean:
        clean = f"https://{clean}"
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            resp = await client.get(clean, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code != 200:
                return {"ok": False, "raw_text": ""}
            soup = BeautifulSoup(resp.text, "html.parser")
            text = " ".join(soup.get_text(" ").split())[:6000]
            email_m = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
            phone_m = re.search(r"(?:\+91[\s-]?)?[6-9]\d{9}\b", text)
            return {
                "ok": True,
                "email": email_m.group(0) if email_m else "",
                "phone": phone_m.group(0) if phone_m else "",
                "raw_text": text,
            }
    except Exception:
        return {"ok": False, "raw_text": ""}


async def analyze_leetcode(url_or_user: str) -> dict[str, Any]:
    username = _extract_username(url_or_user, "leetcode.com")
    if not username:
        return {"ok": False}

    query = """
    query getUserProfile($username: String!) {
      matchedUser(username: $username) {
        username
        profile { realName ranking }
        languageProblemCount { languageName problemsSolved }
        submitStats { acSubmissionNum { difficulty count } }
      }
    }
    """
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://leetcode.com/graphql",
                json={"query": query, "variables": {"username": username}},
                headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"},
            )
            if resp.status_code != 200:
                return {"ok": False, "error": f"LeetCode unavailable ({resp.status_code})"}
            user = (resp.json().get("data") or {}).get("matchedUser")
            if not user:
                return {"ok": False, "error": f"LeetCode user '{username}' not found."}
            ac = {x["difficulty"]: x["count"] for x in (user.get("submitStats") or {}).get("acSubmissionNum", [])}
            langs = [
                x["languageName"]
                for x in sorted(user.get("languageProblemCount") or [], key=lambda d: d.get("problemsSolved", 0), reverse=True)
                if x.get("problemsSolved", 0) > 0
            ][:6]
            total_solved = ac.get("All", 0)
            ranking = (user.get("profile") or {}).get("ranking")
            achievement_hint = f"Solved {total_solved}+ DSA problems on LeetCode" + (f" (Global Rank {ranking:,})" if ranking else "")
            return {
                "ok": True,
                "username": username,
                "real_name": (user.get("profile") or {}).get("realName") or "",
                "total_solved": total_solved,
                "ranking": ranking,
                "languages": langs,
                "achievement_hint": achievement_hint,
            }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


async def analyze_linkedin(url: str) -> dict[str, Any]:
    clean = (url or "").strip()
    if not clean:
        return {"ok": False}
    short = re.sub(r"^https?://(www\.)?", "", clean).rstrip("/")
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
            resp = await client.get(clean, headers={"User-Agent": "Mozilla/5.0"})
            if resp.status_code == 200 and "authwall" not in str(resp.url).lower():
                soup = BeautifulSoup(resp.text, "html.parser")
                title = soup.title.get_text(strip=True) if soup.title else ""
                desc_meta = soup.find("meta", attrs={"name": "description"})
                headline = desc_meta["content"] if desc_meta and desc_meta.get("content") else ""
                return {"ok": True, "linkedin": clean, "linkedin_short": short, "title": title, "headline": headline}
    except Exception:
        pass
    return {
        "ok": False,
        "linkedin": clean,
        "linkedin_short": short,
        "note": "LinkedIn blocks automated scraping — paste your LinkedIn About/Experience text below to auto-extract it, or enter manually.",
    }


async def analyze_all_links(
    github: str = "",
    linkedin: str = "",
    leetcode: str = "",
    portfolio: str = "",
    pasted_text: str = "",
) -> dict[str, Any]:
    gh_res, lc_res, li_res, pf_res = await asyncio.gather(
        analyze_github(github),
        analyze_leetcode(leetcode),
        analyze_linkedin(linkedin),
        analyze_portfolio(portfolio),
    )
    resolved_portfolio = portfolio or gh_res.get("portfolio") or ""
    if not pf_res.get("ok") and resolved_portfolio and resolved_portfolio != portfolio:
        pf_res = await analyze_portfolio(resolved_portfolio)

    combined_text = "\n".join([
        gh_res.get("raw_text") or "",
        pf_res.get("raw_text") or "",
        li_res.get("headline") or "",
        pasted_text or "",
    ])
    extracted_skills = _extract_skills_from_text(combined_text)
    gh_langs = {"languages": ", ".join((gh_res.get("languages") or []) + (lc_res.get("languages") or []))}
    skills = _merge_skill_dicts(gh_langs, extracted_skills)

    # Optional LLM extraction if user pasted LinkedIn / resume text
    pasted_extracted: dict[str, Any] = {}
    if (pasted_text or "").strip() and llm_client.is_configured():
        prompt = f"""Extract structured resume fields ONLY from this text (do not invent anything).
Text:
{pasted_text[:4500]}

Return JSON with optional keys:
{{"name":"","email":"","phone":"","location":"","education":[{{"institution":"","degree":"","year":""}}],"internship":{{"company":"","role":"","location":"","duration":"","bullets":[""]}},"certifications":"","achievements":""}}"""
        res = await llm_client.complete_json(prompt)
        if isinstance(res, dict):
            pasted_extracted = res

    return {
        "name": pasted_extracted.get("name") or gh_res.get("name") or lc_res.get("real_name") or "",
        "email": pasted_extracted.get("email") or pf_res.get("email") or "",
        "phone": pasted_extracted.get("phone") or pf_res.get("phone") or "",
        "location": pasted_extracted.get("location") or gh_res.get("location") or "",
        "github": gh_res.get("github") or github,
        "github_short": gh_res.get("github_short") or "",
        "linkedin": li_res.get("linkedin") or linkedin,
        "linkedin_short": li_res.get("linkedin_short") or "",
        "portfolio": resolved_portfolio,
        "skills": skills,
        "languages": skills.get("languages", ""),
        "projects": gh_res.get("projects") or [],
        "education": pasted_extracted.get("education") or [],
        "internship": pasted_extracted.get("internship") or {},
        "certifications": pasted_extracted.get("certifications") or "",
        "achievements": pasted_extracted.get("achievements") or lc_res.get("achievement_hint") or "",
        "leetcode": lc_res,
        "portfolio_ok": bool(pf_res.get("ok")),
        "github_ok": bool(gh_res.get("ok")),
        "linkedin_status": li_res,
    }
