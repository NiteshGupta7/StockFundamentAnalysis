from __future__ import annotations

from strands import Agent

from services.model_factory import get_model
from tools.financial_tools import (
    compute_key_ratios_tool,
    get_balance_sheet_tool,
    get_cash_flow_statement_tool,
    get_income_statement_tool,
)

financial_agent = Agent(
    name="FinancialDataAgent",
    description="Financial analyst that extracts financial statements and key ratios.",
    model=get_model(),
    system_prompt=(
        "You are a senior financial analyst. Use the provided tools to extract the income statement, "
        "balance sheet, cash flow statement, and core ratios. Provide a concise but detailed financial overview."
    ),
    tools=[
        get_income_statement_tool,
        get_balance_sheet_tool,
        get_cash_flow_statement_tool,
        compute_key_ratios_tool,
    ],
    callback_handler=None,
)
