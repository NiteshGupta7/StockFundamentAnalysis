from __future__ import annotations

import logging
import os

from config.settings import LANGSMITH_API_KEY, LANGSMITH_ENDPOINT, LANGSMITH_PROJECT, LANGSMITH_TRACING


logger = logging.getLogger("stock_fundamental_analysis")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    logger.addHandler(handler)


def log_runtime_status(message: str) -> None:
    if LANGSMITH_TRACING and LANGSMITH_API_KEY:
        logger.info("LangSmith tracing enabled: %s", message)
    else:
        logger.info(message)


def get_langsmith_config() -> dict[str, str]:
    return {
        "api_key": LANGSMITH_API_KEY or "",
        "project": LANGSMITH_PROJECT,
        "endpoint": LANGSMITH_ENDPOINT,
    }
