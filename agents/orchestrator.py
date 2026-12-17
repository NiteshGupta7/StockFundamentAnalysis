from __future__ import annotations

import asyncio
import html
from datetime import datetime, timezone

from strands import Agent

from agents.financial_data_agent import financial_agent
from agents.news_sentiment_agent import news_sentiment_agent
from agents.report_writer_agent import report_writer_agent
from agents.risk_agent import risk_agent
from agents.valuation_agent import valuation_agent
from schemas.report import (
    FinancialMetrics,
    RiskSection,
    SentimentSection,
    StockAnalysisReport,
    SummarySection,
    ValuationSection,
)
from services.market_data import (
    compute_key_ratios,
    get_balance_sheet,
    get_cash_flow_statement,
    get_company_overview,
    get_income_statement,
    resolve_ticker,
)
from services.model_factory import get_model

orchestrator_agent = Agent(
    name="OrchestratorAgent",
    description="Coordinates specialist agents and synthesizes an investment brief.",
    model=get_model(),
    system_prompt=(
        "You are the orchestrator and final investment brief writer. Delegate to specialist agents, then combine their outputs into a structured summary: "
        "rating, value, risk, and sentiment. Be concise but actionable."
    ),
    callback_handler=None,
)


async def _run_agent_in_thread(agent, prompt: str):
    return await asyncio.to_thread(agent, prompt)


def _infer_rating(text: str) -> str:
    lower = text.lower()
    if "sell" in lower:
        return "Sell"
    if "hold" in lower:
        return "Hold"
    return "Buy"


def _infer_value(text: str) -> str:
    lower = text.lower()
    if "overvalued" in lower:
        return "Overvalued"
    if "fairly valued" in lower or "fair value" in lower:
        return "Fairly valued"
    return "Undervalued"


def _infer_risk(text: str) -> str:
    lower = text.lower()
    if "high" in lower or "elevated" in lower:
        return "High"
    if "low" in lower:
        return "Low"
    return "Moderate"


def _infer_sentiment(text: str) -> str:
    lower = text.lower()
    if "bearish" in lower or "negative" in lower:
        return "Bearish"
    if "bullish" in lower or "positive" in lower:
        return "Bullish"
    return "Neutral"


async def generate_report_payload_async(stock_name: str) -> StockAnalysisReport:
    symbol = resolve_ticker(stock_name)
    company = get_company_overview(symbol)
    key_ratios = compute_key_ratios(symbol)
    financial_context = {
        "overview": company,
        "income_statement": get_income_statement(symbol),
        "balance_sheet": get_balance_sheet(symbol),
        "cash_flow_statement": get_cash_flow_statement(symbol),
        "key_ratios": key_ratios,
    }

    financial_task = _run_agent_in_thread(
        financial_agent,
        f"Analyze {symbol} as a stock. Provide the income statement, balance sheet, cash flow statement, and key ratios in a clear summary.",
    )
    news_task = _run_agent_in_thread(
        news_sentiment_agent,
        f"Search recent news for {symbol} and determine sentiment around the stock.",
    )
    risk_task = _run_agent_in_thread(
        risk_agent,
        f"Assess risk for {symbol} using balance sheet quality, key ratios, and recent market developments.",
    )
    valuation_task = _run_agent_in_thread(
        valuation_agent,
        f"Estimate value for {symbol} using a DCF model and peer multiples.",
    )

    financial_context_agent, news_context, risk_context, valuation_context = await asyncio.gather(
        financial_task,
        news_task,
        risk_task,
        valuation_task,
    )

    report_input = (
        f"Company Overview: {company}\n\n"
        f"Financial Analysis:\n{financial_context_agent}\n\n"
        f"News and Sentiment:\n{news_context}\n\n"
        f"Risk Assessment:\n{risk_context}\n\n"
        f"Valuation:\n{valuation_context}\n\n"
        "Please write a polished, detailed investment report with headings, summary, valuation, risks, sentiment, and final recommendation."
    )

    report = await _run_agent_in_thread(report_writer_agent, report_input)
    brief = await _run_agent_in_thread(
        orchestrator_agent,
        f"Based on the final report below, provide a concise investment brief with rating, value, risk, sentiment, and final action recommendation.\n\n{report}",
    )

    brief_text = str(brief)
    risk_level = _infer_risk(brief_text)
    sentiment_label = _infer_sentiment(brief_text)
    rating = _infer_rating(brief_text)
    value_label = _infer_value(brief_text)

    payload = StockAnalysisReport(
        symbol=symbol.upper(),
        company_name=company.get("company_name") or symbol.upper(),
        generated_at=datetime.now(timezone.utc).isoformat(),
        summary=SummarySection(
            rating=rating,
            value=value_label,
            risk=risk_level,
            sentiment=sentiment_label,
            recommendation=brief_text,
        ),
        financials=FinancialMetrics(**financial_context),
        valuation=ValuationSection(
            method="DCF + peer multiples",
            notes=str(valuation_context),
        ),
        risk=RiskSection(
            level=risk_level,
            factors=["Debt profile", "Liquidity coverage", "Market volatility"] if risk_level != "Low" else ["No major risk triggers identified"],
            metrics=key_ratios,
            notes=str(risk_context),
        ),
        sentiment=SentimentSection(
            label=sentiment_label,
            score=0.67 if sentiment_label == "Bullish" else -0.67 if sentiment_label == "Bearish" else 0.0,
            headline_summary=str(news_context),
            articles_considered=5,
        ),
        final_brief=brief_text,
    )
    return payload


async def run_analysis_async(stock_name: str) -> str:
    report = await generate_report_payload_async(stock_name)
    return report.final_brief


def run_analysis(stock_name: str) -> str:
    return asyncio.run(run_analysis_async(stock_name))


async def generate_report_json_async(stock_name: str) -> str:
    report = await generate_report_payload_async(stock_name)
    return report.model_dump_json(indent=2)


def render_report_to_html(report: StockAnalysisReport) -> str:
    summary = report.summary
    financials = report.financials
    valuation = report.valuation
    risk = report.risk
    sentiment = report.sentiment

    def row(label: str, value: object) -> str:
        return f"<tr><th>{html.escape(str(label))}</th><td>{html.escape(str(value))}</td></tr>"

    overview = financials.overview or {}
    readable_brief = html.escape(report.final_brief).replace("\n", "<br>")

    html_report = f"""
    <!DOCTYPE html>
    <html lang=\"en\">
    <head>
      <meta charset=\"UTF-8\" />
      <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
      <title>{html.escape(report.symbol)} Fundamental Analysis Report</title>
      <style>
        body {{ font-family: Arial, sans-serif; margin: 40px; background: #f5f7fb; color: #1f2937; }}
        .container {{ max-width: 1200px; margin: 0 auto; background: white; padding: 32px; border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.05); }}
        h1, h2, h3 {{ color: #111827; }}
        .badge {{ display: inline-block; padding: 8px 12px; border-radius: 999px; background: #e0f2fe; color: #075985; font-weight: bold; margin-right: 8px; }}
        table {{ width: 100%; border-collapse: collapse; margin: 18px 0; }}
        th, td {{ border: 1px solid #e5e7eb; padding: 10px 12px; text-align: left; vertical-align: top; }}
        th {{ width: 220px; background: #f9fafb; }}
        .section {{ margin-top: 24px; }}
        .brief {{ white-space: pre-wrap; line-height: 1.6; }}
      </style>
    </head>
    <body>
      <div class=\"container\">
        <h1>{html.escape(report.company_name)} ({html.escape(report.symbol)})</h1>
        <div>
          <span class=\"badge\">Rating: {html.escape(summary.rating)}</span>
          <span class=\"badge\">Value: {html.escape(summary.value)}</span>
          <span class=\"badge\">Risk: {html.escape(summary.risk)}</span>
          <span class=\"badge\">Sentiment: {html.escape(summary.sentiment)}</span>
        </div>
        <p><strong>Generated:</strong> {html.escape(report.generated_at)}</p>

        <div class=\"section\">
          <h2>Executive Summary</h2>
          <div class=\"brief\">{readable_brief}</div>
        </div>

        <div class=\"section\">
          <h2>Financial Overview</h2>
          <table>
            {row('Company', overview.get('company_name', report.company_name))}
            {row('Sector', overview.get('sector', 'N/A'))}
            {row('Industry', overview.get('industry', 'N/A'))}
            {row('Market Cap', overview.get('market_cap', 'N/A'))}
            {row('Current Price', overview.get('current_price', 'N/A'))}
            {row('P/E Ratio', overview.get('pe_ratio', 'N/A'))}
            {row('Dividend Yield', overview.get('dividend_yield', 'N/A'))}
            {row('Currency', overview.get('currency', 'USD'))}
          </table>
        </div>

        <div class=\"section\">
          <h2>Valuation</h2>
          <table>
            {row('Method', valuation.method)}
            {row('Intrinsic Value', valuation.intrinsic_value if valuation.intrinsic_value is not None else 'N/A')}
            {row('Current Price', valuation.current_price if valuation.current_price is not None else 'N/A')}
            {row('Gap %', valuation.valuation_gap_percent if valuation.valuation_gap_percent is not None else 'N/A')}
            {row('Notes', valuation.notes or 'N/A')}
          </table>
        </div>

        <div class=\"section\">
          <h2>Risk Assessment</h2>
          <table>
            {row('Risk Level', risk.level)}
            {row('Factors', '; '.join(risk.factors) if risk.factors else 'N/A')}
            {row('Metrics', risk.metrics if risk.metrics else 'N/A')}
            {row('Notes', risk.notes or 'N/A')}
          </table>
        </div>

        <div class=\"section\">
          <h2>Sentiment</h2>
          <table>
            {row('Label', sentiment.label)}
            {row('Score', sentiment.score)}
            {row('Headline Summary', sentiment.headline_summary or 'N/A')}
            {row('Articles Considered', sentiment.articles_considered)}
          </table>
        </div>

        <div class=\"section\">
          <h2>Full Recommendation</h2>
          <div class=\"brief\">{readable_brief}</div>
        </div>
      </div>
    </body>
    </html>
    """
    return html_report.strip()


async def generate_report_html_async(stock_name: str) -> str:
    report = await generate_report_payload_async(stock_name)
    return render_report_to_html(report)


def run_analysis_json(stock_name: str) -> str:
    return asyncio.run(generate_report_payload_async(stock_name)).model_dump_json(indent=2)
