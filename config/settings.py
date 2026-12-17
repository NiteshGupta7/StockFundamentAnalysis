from __future__ import annotations

import os
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

load_dotenv(find_dotenv(usecwd=True), override=False)

ROOT_DIR = Path(__file__).resolve().parents[1]


def get_env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name, default)
    return value.strip() if isinstance(value, str) and value.strip() else default


OPENAI_API_KEY = get_env("OPENAI_API_KEY")
OPENAI_MODEL = get_env("OPENAI_MODEL", "gpt-4.1-mini")
TAVILY_API_KEY = get_env("TAVILY_API_KEY")
NEWS_API_KEY = get_env("NEWS_API_KEY")
ALPHA_VANTAGE_API_KEY = get_env("ALPHA_VANTAGE_API_KEY")
LANGSMITH_TRACING = (get_env("LANGSMITH_TRACING", "true") or "false").lower() == "true"
LANGSMITH_ENDPOINT = get_env("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
LANGSMITH_API_KEY = get_env("LANGSMITH_API_KEY")
LANGSMITH_PROJECT = get_env("LANGSMITH_PROJECT", "Scaler_Project_1")
REDIS_URL = get_env("REDIS_URL", "redis://localhost:6379/0")

MODEL_PROVIDER = "openai"
