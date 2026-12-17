from __future__ import annotations

import asyncio
import json

import requests
from strands import tool

from config.settings import TAVILY_API_KEY, NEWS_API_KEY
from services.news_fetcher import analyze_sentiment_async, fetch_recent_news_async


@tool
def search_recent_news(symbol: str, limit: int = 5) -> str:
    """Search recent news for a stock using Tavily or NewsAPI."""
    if TAVILY_API_KEY:
        payload = {
            "api_key": TAVILY_API_KEY,
            "query": f"{symbol} stock news OR earnings OR outlook",
            "max_results": limit,
            "include_answer": True,
        }
        try:
            response = requests.post("https://api.tavily.com/search", json=payload, timeout=30)
            response.raise_for_status()
            return json.dumps(response.json(), default=str)
        except Exception as exc:
            return json.dumps({"error": f"Tavily request failed: {exc}"})

    if NEWS_API_KEY:
        try:
            results = asyncio.run(fetch_recent_news_async(symbol, limit=limit))
            return json.dumps(results, default=str)
        except Exception as exc:
            return json.dumps({"error": f"NewsAPI request failed: {exc}"})

    return json.dumps({"error": "TAVILY_API_KEY or NEWS_API_KEY is missing. Add one to .env."})


@tool
def analyze_sentiment(symbol: str, limit: int = 5) -> str:
    """Compute a basic sentiment score from recent news items about a stock."""
    try:
        result = asyncio.run(analyze_sentiment_async(symbol, limit=limit))
        return json.dumps(result, default=str)
    except Exception as exc:
        return json.dumps({"symbol": symbol, "sentiment": "neutral", "score": 0.0, "reason": str(exc)})
