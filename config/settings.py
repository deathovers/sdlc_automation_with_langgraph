"""Settings – single source of truth for all configuration."""
from __future__ import annotations

import os
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # ── LLM ────────────────────────────────────────────────────────────────
    llm_provider: str = Field("anthropic", description="anthropic | openai")
    anthropic_api_key: str = Field("", alias="ANTHROPIC_API_KEY")
    openai_api_key: str = Field("", alias="OPENAI_API_KEY")
    anthropic_model: str = Field("claude-sonnet-4-5", alias="ANTHROPIC_MODEL")
    openai_model: str = Field("gpt-4o", alias="OPENAI_MODEL")
    llm_temperature: float = Field(0.2, alias="LLM_TEMPERATURE")
    debate_temperature: float = Field(0.7, alias="DEBATE_TEMPERATURE")
    max_tokens: int = Field(8192, alias="MAX_TOKENS")

    # ── Code Execution ──────────────────────────────────────────────────────
    code_executor: str = Field("local", alias="CODE_EXECUTOR")
    e2b_api_key: str = Field("", alias="E2B_API_KEY")

    # ── Web Search ──────────────────────────────────────────────────────────
    search_provider: str = Field("none", alias="SEARCH_PROVIDER")
    serpapi_api_key: str = Field("", alias="SERPAPI_API_KEY")

    # ── Persistence ─────────────────────────────────────────────────────────
    database_url: str = Field("sqlite:///./agency.db", alias="DATABASE_URL")
    projects_base_dir: str = Field("./projects", alias="PROJECTS_BASE_DIR")

    # ── Agent behaviour ──────────────────────────────────────────────────────
    max_debate_rounds: int = Field(5, alias="MAX_DEBATE_ROUNDS")
    consensus_threshold: float = Field(0.85, alias="CONSENSUS_THRESHOLD")
    max_code_fix_attempts: int = Field(3, alias="MAX_CODE_FIX_ATTEMPTS")
    max_supervisor_steps: int = Field(50, alias="MAX_SUPERVISOR_STEPS")

    # ── Logging ──────────────────────────────────────────────────────────────
    log_level: str = Field("INFO", alias="LOG_LEVEL")

    model_config = {
        "env_file": ".env",
        "extra": "ignore",
        "populate_by_name": True,
    }

    # ── Computed helpers ─────────────────────────────────────────────────────
    @property
    def active_model(self) -> str:
        if self.llm_provider == "anthropic":
            return self.anthropic_model
        return self.openai_model

    @property
    def projects_path(self) -> Path:
        p = Path(self.projects_base_dir)
        p.mkdir(parents=True, exist_ok=True)
        return p


settings = Settings()
