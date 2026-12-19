"""Central application settings loaded from environment variables."""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv


load_dotenv()


def _require(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"Required environment variable '{name}' is not set.")
    return value


def _int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    return int(raw)


class Settings:
    """Application configuration. Secrets are never logged."""

    def __init__(self) -> None:
        self.app_env = os.getenv("APP_ENV", "development").strip().lower()
        self.is_production = self.app_env in {"production", "prod"}

        self.dev_user_id = os.getenv("DEV_USER_ID", "dev-user-001").strip()

        self.mongodb_uri = os.getenv("MONGODB_URI", "").strip()
        self.mongodb_database = os.getenv("MONGODB_DATABASE", "").strip()
        self.mongodb_username = os.getenv("MONGODB_USERNAME", "").strip()
        self.mongodb_password = os.getenv("MONGODB_PASSWORD", "").strip()

        self.mongodb_connect_timeout_ms = _int("MONGODB_CONNECT_TIMEOUT_MS", 10000)
        self.mongodb_server_selection_timeout_ms = _int(
            "MONGODB_SERVER_SELECTION_TIMEOUT_MS",
            10000,
        )

        self.chat_history_max_turns = _int("CHAT_HISTORY_MAX_TURNS", 5)
        self.chat_context_token_budget = _int("CHAT_CONTEXT_TOKEN_BUDGET", 2000)
        self.chat_retrieval_k = _int("CHAT_RETRIEVAL_K", 4)

        # Chat / rewrite / quiz generation (langchain-groq reads GROQ_API_KEY)
        self.groq_chat_model = os.getenv(
            "GROQ_CHAT_MODEL",
            "openai/gpt-oss-20b",
        ).strip()
        self.groq_rewrite_model = os.getenv(
            "GROQ_REWRITE_MODEL",
            self.groq_chat_model,
        ).strip()

    def require_mongodb(self) -> None:
        if not self.mongodb_uri:
            raise ValueError("MONGODB_URI is not set.")
        if not self.mongodb_database:
            raise ValueError("MONGODB_DATABASE is not set.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
