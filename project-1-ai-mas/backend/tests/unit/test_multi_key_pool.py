from __future__ import annotations

import httpx
import pytest

from app.core.config import Settings, get_settings
from app.core.security import redact_secrets
from app.llm.key_pool import ProviderKeyPool
from app.llm.providers.gemini import GeminiProvider
from app.llm.providers.openai_compat import GroqProvider
from app.llm.types import LLMRequest


def test_settings_collects_numbered_and_csv_keys_and_redacts(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("GEMINI_KEY_1", "fake-gem-k1-abcdef")
    monkeypatch.setenv("GEMINI_KEY_2", "fake-gem-k2-abcdef")
    monkeypatch.setenv("GEMINI_API_KEYS", "fake-gem-k2-abcdef,fake-gem-k3-abcdef")
    monkeypatch.setenv("GROQ_KEY_1", "fake-groq-k1-abcdef")
    monkeypatch.setenv("GROQ_KEY_2", "fake-groq-k2-abcdef")
    get_settings.cache_clear()

    settings = get_settings()
    gem_keys = settings.get_provider_keys("gemini")
    groq_keys = settings.get_provider_keys("groq")
    assert "fake-gem-k1-abcdef" in gem_keys
    assert "fake-gem-k2-abcdef" in gem_keys
    assert "fake-gem-k3-abcdef" in gem_keys
    assert gem_keys.count("fake-gem-k2-abcdef") == 1
    assert "fake-groq-k1-abcdef" in groq_keys
    assert "fake-groq-k2-abcdef" in groq_keys

    redacted = redact_secrets("Error using fake-gem-k2-abcdef and fake-groq-k1-abcdef")
    assert "fake-gem-k2-abcdef" not in redacted
    assert "fake-groq-k1-abcdef" not in redacted
    assert redacted.count("***REDACTED***") == 2
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_groq_provider_rotates_to_second_key_on_429(monkeypatch):
    get_settings.cache_clear()
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("GROQ_KEY_1", "fake-groq-rate-limited")
    monkeypatch.setenv("GROQ_KEY_2", "fake-groq-healthy")
    monkeypatch.setenv("GROQ_KEY_3", "")
    get_settings.cache_clear()

    seen_auths: list[str] = []

    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers=None, json=None):
            auth = (headers or {}).get("Authorization", "")
            seen_auths.append(auth)
            if "fake-groq-rate-limited" in auth:
                return httpx.Response(429, headers={"retry-after": "30"}, text="rate limit")
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": '{"ok": true}'}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
                },
            )

    monkeypatch.setattr(httpx, "AsyncClient", MockClient)
    pool = ProviderKeyPool("groq", default_cooldown_seconds=60.0)
    provider = GroqProvider(key_pool=pool)

    # Force only our two test keys via monkeypatching Settings.get_provider_keys
    monkeypatch.setattr(Settings, "get_provider_keys", lambda self, p: ["fake-groq-rate-limited", "fake-groq-healthy"])

    req = LLMRequest(
        task_id="t-mk-1",
        agent_name="Developer",
        purpose="test",
        messages=[{"role": "user", "content": "hi"}],
        model_alias="developer",
    )
    resp = await provider.generate(req, model="llama-3.3-70b-versatile", timeout_seconds=10)
    assert resp.content == '{"ok": true}'
    assert resp.total_tokens == 15
    assert len(seen_auths) == 2

    summary = pool.status_summary(["fake-groq-rate-limited", "fake-groq-healthy"])
    assert summary[0]["in_cooldown"] is True
    assert summary[0]["rate_limit_hits"] == 1
    assert summary[1]["requests"] == 1
    assert summary[1]["tokens"] == 15
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_gemini_provider_rotates_on_429(monkeypatch):
    class MockClient:
        def __init__(self, *args, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers=None, json=None):
            key = (headers or {}).get("x-goog-api-key", "")
            if key == "fake-gem-1":
                return httpx.Response(429, text="quota exceeded")
            return httpx.Response(
                200,
                json={
                    "candidates": [{"content": {"parts": [{"text": '{"ok": true}'}]}, "finishReason": "STOP"}],
                    "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 8, "totalTokenCount": 20},
                },
            )

    monkeypatch.setattr(httpx, "AsyncClient", MockClient)
    get_settings.cache_clear()
    monkeypatch.setattr(Settings, "get_provider_keys", lambda self, p: ["fake-gem-1", "fake-gem-2"])

    pool = ProviderKeyPool("gemini", default_cooldown_seconds=60.0)
    provider = GeminiProvider(key_pool=pool)
    req = LLMRequest(
        task_id="t-mk-2",
        agent_name="BA",
        purpose="test",
        messages=[{"role": "user", "content": "hi"}],
        model_alias="ba",
    )
    resp = await provider.generate(req, model="gemini-2.5-flash", timeout_seconds=10)
    assert resp.total_tokens == 20
    summary = pool.status_summary(["fake-gem-1", "fake-gem-2"])
    assert summary[0]["in_cooldown"] is True
    assert summary[1]["requests"] == 1
    get_settings.cache_clear()
