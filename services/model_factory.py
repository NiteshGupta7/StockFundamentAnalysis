from __future__ import annotations

import os

from strands.models.openai import OpenAIModel

from config.settings import OPENAI_API_KEY, OPENAI_MODEL


def get_model() -> OpenAIModel:
    if not OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY is required. Add it to your .env file.")

    return OpenAIModel(
        client_args={
            "api_key": OPENAI_API_KEY,
            "max_retries": 3,
        },
        model_id=OPENAI_MODEL or "gpt-4.1-mini",
        params={"temperature": 0.2},
    )
