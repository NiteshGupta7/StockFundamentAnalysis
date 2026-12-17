from __future__ import annotations

import asyncio
import json
from typing import Any

import httpx

from config.settings import NEWS_API_KEY, TAVILY_API_KEY


async def fetch_recent_news_async(symbol: str, limit: int = 5) -> dict[str, Any]:
    """Fetch recent news for a stock using Tavily or NewsAPI, with async HTTP calls."""
    symbol_clean = (symbol or "").strip()
    if not symbol_clean:
        return {"error": "A stock symbol or company name is required."}

    if TAVILY_API_KEY:
        payload = {
            "api_key": TAVILY_API_KEY,
            "query": f"{symbol_clean} stock news OR earnings OR outlook",
            "max_results": limit,
            "include_answer": True,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post("https://api.tavily.com/search", json=payload)
                response.raise_for_status()
                return response.json()
        except Exception as exc:
            return {"error": f"Tavily request failed: {exc}"}

    if NEWS_API_KEY:
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": f"{symbol_clean} AND (stock OR earnings OR company)",
            "language": "en",
            "sortBy": "publishedAt",
            "pageSize": limit,
            "apiKey": NEWS_API_KEY,
        }
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()
                data = response.json()
                return {
                    "results": [
                        {
                            "title": item.get("title"),
                            "url": item.get("url"),
                            "snippet": item.get("description"),
                            "content": item.get("content"),
                            "published_at": item.get("publishedAt"),
                        }
                        for item in data.get("articles", [])
                    ],
                    "answer": f"Retrieved {len(data.get('articles', []))} articles from NewsAPI",
                }
        except Exception as exc:
            return {"error": f"NewsAPI request failed: {exc}"}

    return {"error": "No news API key configured. Set TAVILY_API_KEY or NEWS_API_KEY."}


async def analyze_sentiment_async(symbol: str, limit: int = 5) -> dict[str, Any]:
    """Use async news retrieval to compute a simple sentiment score."""
    news = await fetch_recent_news_async(symbol, limit=limit)
    if isinstance(news, dict) and news.get("error"):
        return {"symbol": symbol, "sentiment": "neutral", "score": 0.0, "reason": news["error"]}

    items = news.get("results", [])
    if not items:
        return {"symbol": symbol, "sentiment": "neutral", "score": 0.0, "reason": "No news results found."}

    text = " ".join(
        (
            str(item.get("title", ""))
            + " "
            + str(item.get("content", ""))
            + " "
            + str(item.get("snippet", ""))
        )
        for item in items
    ).lower()

    positive_terms = [
        "beat",
        "growth",
        "surge",
        "strong",
        "profit",
        "upgrade",
        "outperform",
        "cash flow",
        "earnings rise",
        "expansion",
    ]
    negative_terms = [
        "miss",
        "drop",
        "decline",
        "risk",
        "weak",
        "downgrade",
        "loss",
        "lawsuit",
        "investigation",
        "selloff",
    ]

    positive_count = sum(text.count(term) for term in positive_terms)
    negative_count = sum(text.count(term) for term in negative_terms)
    score = (positive_count - negative_count) / max(1, positive_count + negative_count + 1)
    sentiment = "positive" if score > 0.05 else "negative" if score < -0.05 else "neutral"

    return {
        "symbol": symbol,
        "sentiment": sentiment,
        "score": round(score, 3),
        "signals": {
            "positive_terms": positive_count,
            "negative_terms": negative_count,
        },
        "articles_count": len(items),
    }
