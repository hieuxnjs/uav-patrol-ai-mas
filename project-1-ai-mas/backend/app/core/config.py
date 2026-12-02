from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI MAS"
    app_env: str = "development"
    debug: bool = True

    @field_validator("debug", mode="before")
    @classmethod
    def _coerce_debug(cls, value: object) -> bool:
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ("1", "true", "yes", "on", "debug")

    secret_key: str = "dev-insecure-secret-key-change-in-production-32bytes"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 720
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str = "sqlite:///./ai_mas.db"
    workspaces_root: str = "./workspaces"

    max_changed_files_default: int = 5
    max_repair_attempts_default: int = 3

    # Provider credentials (server-side only; never serialized to API/logs)
    gemini_api_key: str = ""
    github_models_token: str = ""
    groq_api_key: str = ""
    openrouter_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    # Configurable free-tier model aliases
    gemini_free_model: str = "gemini-2.5-flash"
    github_models_model: str = "gpt-4o-mini"
    github_models_code_model: str = "gpt-4o-mini"
    groq_free_model: str = "llama-3.3-70b-versatile"
    groq_code_model: str = "llama-3.3-70b-versatile"
    openrouter_free_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    openrouter_code_free_model: str = "qwen/qwen-2.5-coder-32b-instruct:free"
    ollama_fallback_model: str = "qwen2.5-coder:7b"

    # Gateway policy & budget
    llm_default_timeout_seconds: int = 45
    llm_max_retries: int = 1
    llm_allow_paid_fallback: bool = False
    llm_allow_demo_mock: bool = False
    task_max_llm_calls: int = 12
    task_max_total_tokens: int = 18000
    daily_team_token_budget: int = 200000
    llm_max_concurrent_calls: int = 2

    # Sandbox configuration
    sandbox_mode: str = "docker"  # "docker" | "local" (local strictly for trusted dev/CI tests)
    sandbox_docker_image_java: str = "ai-mas-sandbox-java:latest"
    sandbox_docker_image_python: str = "ai-mas-sandbox-python:latest"
    sandbox_docker_image_node: str = "ai-mas-sandbox-node:latest"
    sandbox_docker_image_k6: str = "grafana/k6:latest"
    sandbox_maven_m2_cache: str = ""  # Optional host .m2 directory mounted :ro for offline Spring Boot builds
    sandbox_timeout_seconds: int = 120
    sandbox_memory_limit: str = "1g"
    sandbox_cpu_limit: float = 1.0
    sandbox_pids_limit: int = 128

    # FE / multi-file codegen output ceiling
    developer_fe_max_output_tokens: int = 2400

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def workspaces_path(self) -> Path:
        return Path(self.workspaces_root).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
