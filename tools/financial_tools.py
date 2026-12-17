from __future__ import annotations

import json

from strands import tool

from services.market_data import (
    compute_key_ratios,
    get_balance_sheet,
    get_cash_flow_statement,
    get_income_statement,
    resolve_ticker,
)


@tool
def get_income_statement_tool(symbol: str) -> str:
    """Return a normalized income statement for a stock symbol or company name."""
    return json.dumps(get_income_statement(symbol), default=str)


@tool
def get_balance_sheet_tool(symbol: str) -> str:
    """Return a normalized balance sheet for a stock symbol or company name."""
    return json.dumps(get_balance_sheet(symbol), default=str)


@tool
def get_cash_flow_statement_tool(symbol: str) -> str:
    """Return a normalized cash-flow statement for a stock symbol or company name."""
    return json.dumps(get_cash_flow_statement(symbol), default=str)


@tool
def compute_key_ratios_tool(symbol: str) -> str:
    """Compute core valuation and financial health ratios for a stock."""
    return json.dumps(compute_key_ratios(symbol), default=str)


@tool
def resolve_stock_symbol(symbol: str) -> str:
    """Normalize a stock symbol or company name into a ticker symbol."""
    return resolve_ticker(symbol)
