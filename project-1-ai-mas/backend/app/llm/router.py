from __future__ import annotations

from dataclasses import dataclass

from app.core.config import get_settings


@dataclass(frozen=True)
class ModelTarget:
    provider: str
    model: str
    is_free: bool = True


class ModelRouter:
    """Maps logical agent aliases to configured free-tier provider/model pairs (Appendix C)."""

    def resolve(self, alias: str) -> list[ModelTarget]:
        settings = get_settings()
        normalized = alias.lower().strip()

        alias_map: dict[str, list[ModelTarget]] = {
            "ba": [
                ModelTarget("gemini", settings.gemini_free_model, True),
                ModelTarget("openrouter", settings.openrouter_free_model, True),
                ModelTarget("groq", settings.groq_free_model, True),
                ModelTarget("ollama", settings.ollama_fallback_model, True),
            ],
            "ba_summarizer": [
                ModelTarget("gemini", settings.gemini_free_model, True),
                ModelTarget("openrouter", settings.openrouter_free_model, True),
                ModelTarget("groq", settings.groq_free_model, True),
                ModelTarget("ollama", settings.ollama_fallback_model, True),
            ],
            "architect": [
                ModelTarget("github", settings.github_models_model, True),
                ModelTarget("gemini", settings.gemini_free_model, True),
                ModelTarget("groq", settings.groq_free_model, True),
                ModelTarget("openrouter", settings.openrouter_free_model, True),
                ModelTarget("ollama", settings.ollama_fallback_model, True),
            ],
            "architect_planner": [
                ModelTarget("github", settings.github_models_model, True),
                ModelTarget("gemini", settings.gemini_free_model, True),
                ModelTarget("groq", settings.groq_free_model, True),
                ModelTarget("openrouter", settings.openrouter_free_model, True),
                ModelTarget("ollama", settings.ollama_fallback_model, True),
            ],
            "developer": [
                ModelTarget("github", settings.github_models_code_model, True),
                ModelTarget("groq", settings.groq_code_model, True),
                ModelTarget("openrouter", settings.openrouter_code_free_model, True),
                ModelTarget("gemini", settings.gemini_free_model, True),
                ModelTarget("ollama", settings.ollama_fallback_model, True),
            ],
            "code_generator": [
                ModelTarget("github", settings.github_models_code_model, True),
                ModelTarget("groq", settings.groq_code_model, True),
                ModelTarget("openrouter", settings.openrouter_code_free_model, True),
                ModelTarget("gemini", settings.gemini_free_model, True),
                ModelTarget("ollama", settings.ollama_fallback_model, True),
            ],
            "qa": [
                ModelTarget("groq", settings.groq_free_model, True),
                ModelTarget("gemini", settings.gemini_free_model, True),
                ModelTarget("openrouter", settings.openrouter_free_model, True),
                ModelTarget("ollama", settings.ollama_fallback_model, True),
            ],
            "qa_classifier": [
                ModelTarget("groq", settings.groq_free_model, True),
                ModelTarget("gemini", settings.gemini_free_model, True),
                ModelTarget("openrouter", settings.openrouter_free_model, True),
                ModelTarget("ollama", settings.ollama_fallback_model, True),
            ],
        }

        targets = alias_map.get(normalized, alias_map["ba"])
        if not settings.llm_allow_paid_fallback:
            targets = [t for t in targets if t.is_free]
        return targets
