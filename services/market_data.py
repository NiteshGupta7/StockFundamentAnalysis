from __future__ import annotations

import asyncio
import json
from typing import Any

import requests
import yfinance as yf

from config.settings import ALPHA_VANTAGE_API_KEY
from services.cache import cached


def normalize_symbol(symbol: str) -> str:
    cleaned = (symbol or "").strip()
    if not cleaned:
        raise ValueError("A stock symbol or company name is required.")

    candidate = cleaned.upper().replace(" ", "")
    if "." in candidate and candidate.split(".")[-1].isalpha():
        return candidate
    return candidate


@cached()
def resolve_ticker(symbol: str) -> str:
    cleaned = (symbol or "").strip()
    if not cleaned:
        raise ValueError("A valid stock symbol or company name is required.")

    if cleaned.isupper() and len(cleaned) <= 6:
        return cleaned.upper()

    try:
        search = yf.search(cleaned)
        if search and "quotes" in search:
            for item in search["quotes"]:
                if item.get("quoteType") in {"EQUITY", "ETF"}:
                    return item.get("symbol", cleaned.upper())
    except Exception:
        pass

    return cleaned.upper().replace(" ", "")


@cached()
def get_company_overview(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(resolve_ticker(symbol))
    info = ticker.info or {}
    return {
        "symbol": ticker.ticker,
        "company_name": info.get("shortName") or info.get("longName") or ticker.ticker,
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "currency": info.get("currency"),
        "market_cap": info.get("marketCap"),
        "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
        "pe_ratio": info.get("trailingPE"),
        "dividend_yield": info.get("dividendYield"),
    }


@cached()
def get_income_statement(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(resolve_ticker(symbol))
    df = ticker.financials
    if df is None or df.empty:
        return {"error": "No income statement data found."}

    data = df.head(5).transpose().reset_index()
    data = data.rename(columns={"index": "period"})
    return {"symbol": ticker.ticker, "rows": json.loads(data.to_json(orient="records", date_format="iso"))}


@cached()
def get_balance_sheet(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(resolve_ticker(symbol))
    df = ticker.balance_sheet
    if df is None or df.empty:
        return {"error": "No balance sheet data found."}

    data = df.head(5).transpose().reset_index()
    data = data.rename(columns={"index": "period"})
    return {"symbol": ticker.ticker, "rows": json.loads(data.to_json(orient="records", date_format="iso"))}


@cached()
def get_cash_flow_statement(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(resolve_ticker(symbol))
    df = ticker.cashflow
    if df is None or df.empty:
        return {"error": "No cash flow data found."}

    data = df.head(5).transpose().reset_index()
    data = data.rename(columns={"index": "period"})
    return {"symbol": ticker.ticker, "rows": json.loads(data.to_json(orient="records", date_format="iso"))}


@cached()
def compute_key_ratios(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(resolve_ticker(symbol))
    info = ticker.info or {}
    financials = ticker.financials
    balance = ticker.balance_sheet
    cashflow = ticker.cashflow

    market_cap = info.get("marketCap")
    trailing_pe = info.get("trailingPE")
    revenue = float(financials.loc["Total Revenue"].iloc[0]) if "Total Revenue" in financials.index else None
    net_income = float(financials.loc["Net Income"].iloc[0]) if "Net Income" in financials.index else None
    total_assets = float(balance.loc["Total Assets"].iloc[0]) if "Total Assets" in balance.index else None
    total_liabilities = float(balance.loc["Total Liabilities"].iloc[0]) if "Total Liabilities" in balance.index else None
    free_cash_flow = float(cashflow.loc["Free Cash Flow"].iloc[0]) if "Free Cash Flow" in cashflow.index else None

    debt_to_equity = None
    if total_assets and total_liabilities:
        debt_to_equity = total_liabilities / max(total_assets - total_liabilities, 1)

    return {
        "symbol": ticker.ticker,
        "market_cap": market_cap,
        "pe_ratio": trailing_pe,
        "revenue": revenue,
        "net_income": net_income,
        "free_cash_flow": free_cash_flow,
        "debt_to_equity": debt_to_equity,
        "gross_margin": info.get("grossMargins"),
        "operating_margin": info.get("operatingMargins"),
        "profit_margin": info.get("profitMargins"),
        "current_ratio": info.get("currentRatio"),
        "quick_ratio": info.get("quickRatio"),
        "return_on_equity": info.get("returnOnEquity"),
    }


@cached()
def fetch_alpha_vantage_data(function: str, symbol: str) -> dict[str, Any]:
    if not ALPHA_VANTAGE_API_KEY:
        return {"error": "ALPHA_VANTAGE_API_KEY is missing."}

    url = "https://www.alphavantage.co/query"
    params = {
        "function": function,
        "symbol": resolve_ticker(symbol),
        "apikey": ALPHA_VANTAGE_API_KEY,
    }

    try:
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        return {"error": f"Alpha Vantage request failed: {exc}"}


async def resolve_ticker_async(symbol: str) -> str:
    return await asyncio.to_thread(resolve_ticker, symbol)


async def get_company_overview_async(symbol: str) -> dict[str, Any]:
    return await asyncio.to_thread(get_company_overview, symbol)


async def gather_market_data_async(symbol: str) -> dict[str, Any]:
    symbol_clean = await resolve_ticker_async(symbol)
    tasks = [
        asyncio.to_thread(get_company_overview, symbol_clean),
        asyncio.to_thread(get_income_statement, symbol_clean),
        asyncio.to_thread(get_balance_sheet, symbol_clean),
        asyncio.to_thread(get_cash_flow_statement, symbol_clean),
        asyncio.to_thread(compute_key_ratios, symbol_clean),
    ]
    company_overview, income_statement, balance_sheet, cash_flow, ratios = await asyncio.gather(*tasks)
    return {
        "symbol": symbol_clean,
        "company_overview": company_overview,
        "income_statement": income_statement,
        "balance_sheet": balance_sheet,
        "cash_flow": cash_flow,
        "key_ratios": ratios,
    }
