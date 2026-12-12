# AI Resume Builder Agent

**Live App:** [https://resume-builder-agent-07x8.onrender.com](https://resume-builder-agent-07x8.onrender.com)

Standalone link-grounded **1-Page ATS Resume Builder Agent** built with FastAPI, React, Playwright Chromium, and Supabase Postgres.

## Features
- **Profile Link Auto-Analysis**: Paste **GitHub**, **LinkedIn**, **LeetCode**, and **Portfolio** URLs to automatically extract repositories (with `Month Year` dates), programming languages, and LeetCode solved-problem achievements.
- **Mandatory Education Validation**: Enforces at least one verified Education entry before PDF generation.
- **Smart Career Objective & JD Tailoring**: Auto-generates a crisp 2–3 line ATS Career Objective tailored to your Target Role and optional Job Description.
- **Strict 1-Page ATS PDF**: Renders clean single-page A4 resumes via Playwright Chromium with live inline preview and download.
