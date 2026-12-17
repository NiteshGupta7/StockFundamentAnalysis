# Stock Fundamental Analysis Multi-Agent Project

This project builds a multi-agent investment research workflow that accepts a stock name or ticker and returns a structured fundamental analysis report.

## Agents

- OrchestratorAgent: coordinates the full workflow and returns the investment brief
- FinancialDataAgent: analyzes financial statements and computes ratios
- NewsAndSentimentAgent: searches for recent news and measures sentiment
- RiskAgent: evaluates downside, leverage, and operational risk
- ValuationAgent: runs DCF and peer valuation analysis
- ReportWriterAgent: compiles the final polished report

## Tech stack

- Strands Agents
- OpenAI API (preferred)
- Yahoo Finance
- Tavily for news search
- Alpha Vantage for optional financial data enrichment
- LangSmith for tracing/logging
- CLI interface today, with optional Gradio UI support for later

## Setup

1. Copy `.env.example` to `.env` or use the workspace root `.env`.
2. Fill in your API keys.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
python app.py --symbol AAPL
```

You can also pass a company name:

```bash
python app.py --symbol "Apple Inc."
```

## Notes

- The project is intentionally scaffolded for easy extension.
- The orchestrator can be upgraded later to A2A, remote agents, or a UI layer.
