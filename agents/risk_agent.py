from __future__ import annotations

from strands import Agent

from services.model_factory import get_model
from tools.financial_tools import compute_key_ratios_tool, get_balance_sheet_tool
from tools.news_tools import search_recent_news
from tools.risk_tools import assess_risk

risk_agent = Agent(
    name="RiskAgent",
    description="Risk manager that checks balance sheet strength, ratios, and recent negativity. ",
    model=get_model(),
    system_prompt=(
        "You are a risk manager. Use debt, liquidity, valuation, and news-based risk indicators to evaluate downside risk and explain "
        "whether risk is contained, moderate, or elevated."
    ),
    tools=[get_balance_sheet_tool, compute_key_ratios_tool, search_recent_news, assess_risk],
    callback_handler=None,
)
