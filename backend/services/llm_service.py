import json
import logging
import httpx
from typing import Dict, Any, Optional
from ..config import settings

logger = logging.getLogger("CodePilot.LLM")

# Codegen-length completions need much more than a quick chat reply — the old 10s read
# timeout meant real completions from any provider would always be cut short.
COMPLETION_TIMEOUT = httpx.Timeout(connect=5.0, read=120.0, write=15.0, pool=10.0)
OLLAMA_TIMEOUT = httpx.Timeout(connect=2.0, read=120.0, write=10.0, pool=10.0)


class LLMUnavailableError(Exception):
    """Raised whenever no LLM provider could answer (not configured, unreachable, or bad
    response). Callers must catch this explicitly and fall back to their own heuristic —
    the service never silently substitutes canned text for a real answer anymore."""


class LLMService:
    """
    Unified LLM Provider Service. OpenAI and Anthropic are auto-selected by whichever API
    key is configured (Anthropic preferred if both are set), Ollama is a free local option,
    and every agent keeps a deterministic heuristic as the final fallback when no provider
    is reachable at all.
    """

    def __init__(self):
        self.provider_override: Optional[str] = None

    def update_config(self, provider: str, api_key: str, model: str):
        """Used by POST /api/settings (SettingsModal in the UI)."""
        self.provider_override = provider or None
        if provider == "anthropic":
            if api_key:
                settings.ANTHROPIC_API_KEY = api_key
            if model:
                settings.ANTHROPIC_MODEL = model
        elif provider == "ollama":
            if model:
                settings.LLM_MODEL = model
        elif provider == "openai":
            if api_key:
                settings.OPENAI_API_KEY = api_key
            if model:
                settings.OPENAI_MODEL = model

    def current_provider(self) -> str:
        pref = self.provider_override or settings.LLM_PROVIDER
        if pref == "local":
            return "local"
        if pref == "anthropic" and settings.ANTHROPIC_API_KEY:
            return "anthropic"
        if pref == "openai" and settings.OPENAI_API_KEY:
            return "openai"
        if pref == "ollama":
            return "ollama"
        # "auto" (default), or an explicit choice whose key isn't actually set
        if settings.ANTHROPIC_API_KEY:
            return "anthropic"
        if settings.OPENAI_API_KEY:
            return "openai"
        return "local"

    @property
    def provider(self) -> str:
        return self.current_provider()

    def query(self, system_prompt: str, user_prompt: str, json_mode: bool = False) -> str:
        """Raises LLMUnavailableError if no provider answered — callers must catch this and
        run their own heuristic fallback deliberately, not by accident."""
        provider = self.current_provider()
        if provider == "anthropic":
            return self._query_anthropic(system_prompt, user_prompt, json_mode)
        if provider == "openai":
            return self._query_openai(system_prompt, user_prompt, json_mode)
        if provider == "ollama":
            return self._query_ollama(system_prompt, user_prompt, json_mode)
        raise LLMUnavailableError(
            "No LLM provider configured. Set OPENAI_API_KEY or ANTHROPIC_API_KEY, or run Ollama."
        )

    def query_json(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        raw = self.query(system_prompt, user_prompt, json_mode=True)
        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, TypeError) as e:
            raise LLMUnavailableError(f"LLM returned non-JSON response: {e}") from e
        if not isinstance(parsed, dict):
            raise LLMUnavailableError("LLM JSON response was not an object")
        return parsed

    def _query_openai(self, system_prompt: str, user_prompt: str, json_mode: bool) -> str:
        if not settings.OPENAI_API_KEY:
            raise LLMUnavailableError("OPENAI_API_KEY not configured")
        headers = {"Authorization": f"Bearer {settings.OPENAI_API_KEY}", "Content-Type": "application/json"}
        payload = {
            "model": settings.OPENAI_MODEL,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.2,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        try:
            with httpx.Client(timeout=COMPLETION_TIMEOUT) as client:
                resp = client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise LLMUnavailableError(f"OpenAI request failed: {e}") from e
        if resp.status_code != 200:
            raise LLMUnavailableError(f"OpenAI API returned {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        return data["choices"][0]["message"]["content"]

    def _query_anthropic(self, system_prompt: str, user_prompt: str, json_mode: bool) -> str:
        if not settings.ANTHROPIC_API_KEY:
            raise LLMUnavailableError("ANTHROPIC_API_KEY not configured")
        headers = {
            "x-api-key": settings.ANTHROPIC_API_KEY,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        full_system = system_prompt
        if json_mode:
            full_system += "\n\nRespond with ONLY a single valid JSON object — no markdown fences, no commentary."
        payload = {
            "model": settings.ANTHROPIC_MODEL,
            "max_tokens": 8192,
            "system": full_system,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        try:
            with httpx.Client(timeout=COMPLETION_TIMEOUT) as client:
                resp = client.post("https://api.anthropic.com/v1/messages", headers=headers, json=payload)
        except httpx.HTTPError as e:
            raise LLMUnavailableError(f"Anthropic request failed: {e}") from e
        if resp.status_code != 200:
            raise LLMUnavailableError(f"Anthropic API returned {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        text = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")
        if json_mode:
            text = _strip_markdown_fence(text)
        return text

    def _query_ollama(self, system_prompt: str, user_prompt: str, json_mode: bool) -> str:
        ollama_url = f"{settings.OLLAMA_HOST.rstrip('/')}/api/chat"
        payload = {
            "model": settings.LLM_MODEL or "deepseek-coder",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "stream": False,
        }
        if json_mode:
            payload["format"] = "json"
        try:
            with httpx.Client(timeout=OLLAMA_TIMEOUT) as client:
                resp = client.post(ollama_url, json=payload)
        except httpx.HTTPError as e:
            raise LLMUnavailableError(f"Ollama request failed: {e}") from e
        if resp.status_code != 200:
            raise LLMUnavailableError(f"Ollama returned {resp.status_code}")
        data = resp.json()
        return data.get("message", {}).get("content", "")


def _strip_markdown_fence(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
    return text.strip()


llm_service = LLMService()
