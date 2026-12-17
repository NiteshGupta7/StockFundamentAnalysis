from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SummarySection(BaseModel):
    rating: str = Field(..., description="Overall investment rating, for example Buy/Hold/Sell")
    value: str = Field(..., description="Intrinsic value assessment")
    risk: str = Field(..., description="Overall risk level")
    sentiment: str = Field(..., description="Market sentiment label")
    recommendation: str = Field(..., description="Short action recommendation")


class FinancialMetrics(BaseModel):
    overview: dict[str, Any] = Field(default_factory=dict)
    income_statement: dict[str, Any] = Field(default_factory=dict)
    balance_sheet: dict[str, Any] = Field(default_factory=dict)
    cash_flow_statement: dict[str, Any] = Field(default_factory=dict)
    key_ratios: dict[str, Any] = Field(default_factory=dict)


class ValuationSection(BaseModel):
    method: str = Field(default="DCF + peer multiples")
    intrinsic_value: float | None = Field(default=None)
    current_price: float | None = Field(default=None)
    valuation_gap_percent: float | None = Field(default=None)
    peer_multiples: dict[str, Any] = Field(default_factory=dict)
    notes: str = Field(default="")


class RiskSection(BaseModel):
    level: str = Field(default="Moderate")
    factors: list[str] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    notes: str = Field(default="")


class SentimentSection(BaseModel):
    label: str = Field(default="Neutral")
    score: float = Field(default=0.0)
    headline_summary: str = Field(default="")
    articles_considered: int = Field(default=0)


class StockAnalysisReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = Field(default="1.0")
    symbol: str
    company_name: str
    generated_at: str
    summary: SummarySection
    financials: FinancialMetrics
    valuation: ValuationSection
    risk: RiskSection
    sentiment: SentimentSection
    final_brief: str = Field(default="")
