from __future__ import annotations

import json

from strands import tool

from services.market_data import compute_key_ratios
from tools.news_tools import search_recent_news


@tool
def assess_risk(symbol: str) -> str:
    """Run a qualitative risk assessment using financial ratios and recent news signals."""
    ratios = json.loads(compute_key_ratios(symbol))
    news = json.loads(search_recent_news(symbol, limit=5))

    risk_factors = []
    if ratios.get("debt_to_equity") and ratios["debt_to_equity"] > 1.5:
        risk_factors.append("High leverage relative to equity")
    if ratios.get("current_ratio") and ratios["current_ratio"] < 1.0:
        risk_factors.append("Weak short-term liquidity")
    if ratios.get("pe_ratio") and ratios["pe_ratio"] > 35:
        risk_factors.append("Premium valuation may limit upside")

    negative_news = 0
    for item in news.get("results", []):
        text = (item.get("title", "") + " " + item.get("content", "") + " " + item.get("snippet", "")).lower()
        if any(term in text for term in ["downgrade", "decline", "risk", "loss", "lawsuit", "selloff", "miss"]):
            negative_news += 1

    if negative_news:
        risk_factors.append(f"{negative_news} recent articles highlight negative themes")

    level = "Low" if not risk_factors else "Moderate" if len(risk_factors) <= 2 else "High"

    return json.dumps({
        "symbol": symbol,
        "overall_risk_level": level,
        "risk_factors": risk_factors or ["No major risk indicators detected"],
        "ratios": ratios,
    }, default=str)
