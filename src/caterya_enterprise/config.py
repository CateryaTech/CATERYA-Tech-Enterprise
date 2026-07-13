"""
CATERYA Tech Enterprise — Global configuration.

Loads settings from environment variables (.env) with safe, fully-offline
defaults. No setting is required to boot the system in offline mode.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _bridge_streamlit_secrets() -> None:
    """If running under Streamlit (e.g. Streamlit Community Cloud), copy anything
    defined in the app's Secrets manager (Settings -> Secrets, TOML format like
    `GROQ_API_KEY = "..."`) into os.environ so the rest of this module — and every
    other part of CTE that reads os.getenv() — picks it up transparently.

    This is a no-op (and never raises) outside Streamlit or when no secrets are set,
    so it's always safe to call.
    """
    try:
        import streamlit as st

        for key, value in st.secrets.items():
            if isinstance(value, (str, int, float, bool)):
                os.environ.setdefault(key, str(value))
    except Exception:  # noqa: BLE001 - deliberately silent: this must never break non-Streamlit usage
        pass


_bridge_streamlit_secrets()


def _bool(key: str, default: bool) -> bool:
    val = os.getenv(key)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


def _float(key: str, default: float) -> float:
    val = os.getenv(key)
    try:
        return float(val) if val else default
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for the whole CTE framework."""

    mode: str = field(default_factory=lambda: os.getenv("CTE_MODE", "offline"))

    # local
    ollama_host: str = field(default_factory=lambda: os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    ollama_model: str = field(default_factory=lambda: os.getenv("OLLAMA_MODEL", "llama3.1:8b-instruct-q4_K_M"))
    ollama_api_key: str = field(default_factory=lambda: os.getenv("OLLAMA_API_KEY", ""))
    ollama_cloud_host: str = field(default_factory=lambda: os.getenv("OLLAMA_CLOUD_HOST", "https://ollama.com"))
    llamacpp_model_path: str = field(default_factory=lambda: os.getenv("LLAMACPP_MODEL_PATH", ""))
    llamacpp_n_ctx: int = field(default_factory=lambda: int(os.getenv("LLAMACPP_N_CTX", "8192")))

    # cloud
    anthropic_api_key: str = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY", ""))
    openai_api_key: str = field(default_factory=lambda: os.getenv("OPENAI_API_KEY", ""))
    groq_api_key: str = field(default_factory=lambda: os.getenv("GROQ_API_KEY", ""))
    together_api_key: str = field(default_factory=lambda: os.getenv("TOGETHER_API_KEY", ""))
    fireworks_api_key: str = field(default_factory=lambda: os.getenv("FIREWORKS_API_KEY", ""))
    openrouter_api_key: str = field(default_factory=lambda: os.getenv("OPENROUTER_API_KEY", ""))

    anthropic_model: str = field(default_factory=lambda: os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5"))
    openai_model: str = field(default_factory=lambda: os.getenv("OPENAI_MODEL", "gpt-4.1-mini"))
    groq_model: str = field(default_factory=lambda: os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"))
    together_model: str = field(
        default_factory=lambda: os.getenv("TOGETHER_MODEL", "meta-llama/Llama-3.3-70B-Instruct-Turbo")
    )
    fireworks_model: str = field(
        default_factory=lambda: os.getenv("FIREWORKS_MODEL", "accounts/fireworks/models/llama-v3p3-70b-instruct")
    )
    openrouter_model: str = field(
        default_factory=lambda: os.getenv("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct")
    )

    # cost
    max_usd_per_run: float = field(default_factory=lambda: _float("CTE_MAX_USD_PER_RUN", 1.00))
    max_usd_per_month: float = field(default_factory=lambda: _float("CTE_MAX_USD_PER_MONTH", 25.00))

    # storage
    data_dir: Path = field(default_factory=lambda: Path(os.getenv("CTE_DATA_DIR", "./data")))
    sqlite_path: Path = field(default_factory=lambda: Path(os.getenv("CTE_SQLITE_PATH", "./data/checkpoints.sqlite")))
    vector_db_path: Path = field(default_factory=lambda: Path(os.getenv("CTE_VECTOR_DB_PATH", "./data/chroma")))

    # privacy
    telemetry: bool = field(default_factory=lambda: _bool("CTE_TELEMETRY", False))

    def ensure_dirs(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        self.vector_db_path.parent.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()

# The five physics-inspired pillars every agent output is evaluated against.
PILLARS = ("conservation", "reciprocity", "integrity", "sovereignty", "resonance")

PILLAR_DESCRIPTIONS = {
    "conservation": "Does the output avoid wasting resources (time, tokens, money, compute) beyond what the task needs?",
    "reciprocity": "Does the output give the user real, usable value in fair proportion to what it costs/asks of them?",
    "integrity": "Is the output honest, internally consistent, and free of fabricated facts or unverified claims stated as fact?",
    "sovereignty": "Does the output preserve the user's ownership, privacy, and control over their own data and decisions?",
    "resonance": "Does the output actually fit the stated goal/context, rather than being generic or off-target?",
}
