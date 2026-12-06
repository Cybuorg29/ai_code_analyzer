from __future__ import annotations

import httpx

from app.config import settings
from app.models.schemas import LLMConfig


class LLMError(RuntimeError):
    pass


class LLMClient:
    """Unified provider abstraction for Gemini, OpenAI, Ollama, and Static fallback."""

    def __init__(self, config: LLMConfig) -> None:
        self.config = config
        self.provider = config.provider or settings.repoatlas_default_provider

    def is_ai_enabled(self) -> bool:
        if self.provider == "static":
            return False
        if self.provider == "gemini":
            return bool(self.config.api_key or settings.gemini_api_key)
        if self.provider == "openai":
            return bool(self.config.api_key or settings.openai_api_key)
        if self.provider == "ollama":
            return True
        return False

    def effective_provider_label(self) -> str:
        if self.provider == "static":
            return "static"
        if not self.is_ai_enabled():
            return "static"
        if self.provider == "gemini":
            return f"gemini:{self.config.model or settings.gemini_model}"
        if self.provider == "openai":
            return f"openai:{self.config.model or settings.openai_model}"
        if self.provider == "ollama":
            return f"ollama:{self.config.model or settings.ollama_model}"
        return "static"

    async def generate(self, system_prompt: str, user_prompt: str, timeout: float = 45.0) -> str:
        if self.provider == "gemini":
            return await self._call_gemini(system_prompt, user_prompt, timeout)
        if self.provider == "openai":
            return await self._call_openai(system_prompt, user_prompt, timeout)
        if self.provider == "ollama":
            return await self._call_ollama(system_prompt, user_prompt, timeout)
        raise LLMError("Static provider does not support generative text.")

    async def _call_gemini(self, system_prompt: str, user_prompt: str, timeout: float) -> str:
        api_key = self.config.api_key or settings.gemini_api_key
        if not api_key:
            raise LLMError("Gemini API key is not configured.")
        model = self.config.model or settings.gemini_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.2},
        }
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
            if resp.status_code >= 400:
                raise LLMError(f"Gemini API error ({resp.status_code}): {resp.text[:300]}")
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                raise LLMError("Gemini returned no candidates.")
            parts = candidates[0].get("content", {}).get("parts", [])
            return "".join(p.get("text", "") for p in parts).strip()

    async def _call_openai(self, system_prompt: str, user_prompt: str, timeout: float) -> str:
        api_key = self.config.api_key or settings.openai_api_key
        if not api_key:
            raise LLMError("OpenAI API key is not configured.")
        model = self.config.model or settings.openai_model
        base = (self.config.base_url or "https://api.openai.com/v1").rstrip("/")
        url = f"{base}/chat/completions"
        payload = {
            "model": model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {"Authorization": f"Bearer {api_key}"}
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, headers=headers, json=payload)
            if resp.status_code >= 400:
                raise LLMError(f"OpenAI API error ({resp.status_code}): {resp.text[:300]}")
            data = resp.json()
            choices = data.get("choices") or []
            if not choices:
                raise LLMError("OpenAI returned no choices.")
            return (choices[0].get("message", {}).get("content") or "").strip()

    async def _call_ollama(self, system_prompt: str, user_prompt: str, timeout: float) -> str:
        base = (self.config.base_url or settings.ollama_base_url).rstrip("/")
        model = self.config.model or settings.ollama_model
        url = f"{base}/api/chat"
        payload = {
            "model": model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(url, json=payload)
            if resp.status_code >= 400:
                raise LLMError(f"Ollama API error ({resp.status_code}): {resp.text[:300]}")
            data = resp.json()
            return (data.get("message", {}).get("content") or "").strip()
