"""Multi-provider LLM JSON client (Groq -> Gemini -> OpenAI -> Anthropic)."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.config import settings


def _extract_json(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I | re.M)
    try:
        return json.loads(cleaned)
    except Exception:
        m = re.search(r"\{.*\}", cleaned, flags=re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except Exception:
                return None
    return None


class LLMClient:
    def is_configured(self) -> bool:
        return any([settings.groq_api_key, settings.gemini_api_key, settings.openai_api_key, settings.anthropic_api_key])

    def provider_name(self) -> str:
        if settings.groq_api_key:
            return "groq"
        if settings.gemini_api_key:
            return "gemini"
        if settings.openai_api_key:
            return "openai"
        if settings.anthropic_api_key:
            return "anthropic"
        return "rule-based"

    async def complete_json(self, prompt: str) -> dict[str, Any] | None:
        if settings.groq_api_key:
            res = await self._call_openai_compat(
                "https://api.groq.com/openai/v1/chat/completions",
                settings.groq_api_key,
                "llama-3.3-70b-versatile",
                prompt,
            )
            if res:
                return res
        if settings.gemini_api_key:
            res = await self._call_gemini(prompt)
            if res:
                return res
        if settings.openai_api_key:
            res = await self._call_openai_compat(
                "https://api.openai.com/v1/chat/completions",
                settings.openai_api_key,
                "gpt-4o-mini",
                prompt,
            )
            if res:
                return res
        return None

    async def _call_openai_compat(self, url: str, key: str, model: str, prompt: str) -> dict[str, Any] | None:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.3,
                        "response_format": {"type": "json_object"},
                    },
                )
                if r.status_code != 200:
                    return None
                txt = r.json()["choices"][0]["message"]["content"]
                return _extract_json(txt)
        except Exception:
            return None

    async def _call_gemini(self, prompt: str) -> dict[str, Any] | None:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={settings.gemini_api_key}"
            async with httpx.AsyncClient(timeout=20.0) as client:
                r = await client.post(
                    url,
                    json={
                        "contents": [{"parts": [{"text": prompt}]}],
                        "generationConfig": {"responseMimeType": "application/json"},
                    },
                )
                if r.status_code != 200:
                    return None
                txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return _extract_json(txt)
        except Exception:
            return None


llm_client = LLMClient()
