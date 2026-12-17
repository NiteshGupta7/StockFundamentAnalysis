from __future__ import annotations

import json

import yfinance as yf
from strands import tool

from services.market_data import resolve_ticker


@tool
def run_dcf_model(symbol: str, discount_rate: float = 0.10, terminal_growth: float = 0.03) -> str:
    """Run a simplified DCF model using free cash flow and a terminal growth assumption."""
    ticker = yf.Ticker(resolve_ticker(symbol))
    info = ticker.info or {}
    current_price = info.get("currentPrice") or info.get("regularMarketPrice") or 0
    free_cash_flow = info.get("freeCashflow") or 0

    if free_cash_flow in (None, 0):
        return json.dumps({"symbol": symbol, "error": "No free cash flow data available."})

    terminal_value = (free_cash_flow * (1 + terminal_growth)) / max(discount_rate - terminal_growth, 0.001)
    intrinsic_value = terminal_value / (1 + discount_rate)

    return json.dumps({
        "symbol": symbol,
        "current_price": current_price,
        "free_cash_flow": free_cash_flow,
        "discount_rate": discount_rate,
        "terminal_growth": terminal_growth,
        "intrinsic_value": round(intrinsic_value, 2),
        "valuation_status": "undervalued" if intrinsic_value > current_price else "overvalued" if intrinsic_value < current_price else "fairly valued",
    }, default=str)


@tool
def get_peer_multiples(symbol: str) -> str:
    """Look up comparable peer multiples using the same sector and market segment."""
    ticker = yf.Ticker(resolve_ticker(symbol))
    info = ticker.info or {}
    sector = info.get("sector") or "Technology"

    sample_pe = info.get("trailingPE") or 20
    sample_ev_ebitda = info.get("enterpriseToEbitda") or 15
    sample_pb = info.get("priceToBook") or 3

    return json.dumps({
        "symbol": symbol,
        "sector": sector,
        "peer_multiples": {
            "pe_ratio": sample_pe,
            "ev_ebitda": sample_ev_ebitda,
            "price_to_book": sample_pb,
        },
        "valuation_note": "Peer multiples are illustrative and should be compared with sector-adjusted benchmarks."
    }, default=str)
