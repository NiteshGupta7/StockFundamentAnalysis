from __future__ import annotations

import argparse
import asyncio
import tempfile

import gradio as gr
from rich.console import Console
from rich.panel import Panel

from agents.orchestrator import generate_report_html_async, generate_report_json_async, run_analysis_async
from services.langsmith_logger import get_langsmith_config, log_runtime_status
from utils.report_formatter import color_text, format_report_header

console = Console()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Stock Fundamental Analysis Multi-Agent CLI")
    parser.add_argument("--symbol", help="Stock symbol or company name (example: AAPL or Apple Inc.)")
    parser.add_argument("--ui", action="store_true", help="Launch Gradio UI instead of CLI mode")
    parser.add_argument("--json", action="store_true", help="Print the final structured JSON report instead of the brief")
    parser.add_argument("--html", action="store_true", help="Print the final HTML report instead of the brief")
    return parser


def launch_gradio_ui() -> None:
    def analyze_stock(symbol: str) -> str:
        if not symbol or not symbol.strip():
            return "Please enter a stock symbol or company name."
        return asyncio.run(run_analysis_async(symbol))

    def generate_html_report(symbol: str) -> tuple[str, str | None]:
        if not symbol or not symbol.strip():
            return "Please enter a stock symbol or company name.", None

        html_report = asyncio.run(generate_report_html_async(symbol))
        with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as temporary_file:
            temporary_file.write(html_report)
            temp_path = temporary_file.name
        return html_report, temp_path

    with gr.Blocks(title="Stock Fundamental Analysis") as demo:
        gr.Markdown("# Stock Fundamental Analysis")
        symbol_input = gr.Textbox(label="Stock symbol or company name", placeholder="AAPL or Apple Inc.")

        with gr.Row():
            submit = gr.Button("Analyze")
            html_submit = gr.Button("Generate HTML report")

        output = gr.Textbox(label="Investment brief", lines=24)
        html_output = gr.HTML(label="Full HTML report")
        html_download = gr.File(label="Download HTML report")

        submit.click(fn=analyze_stock, inputs=symbol_input, outputs=output)
        html_submit.click(fn=generate_html_report, inputs=symbol_input, outputs=[html_output, html_download])

    demo.launch(debug=True, share=True)


async def async_main() -> None:
    args = build_parser().parse_args()

    if args.ui:
        launch_gradio_ui()
        return

    if not args.symbol:
        raise SystemExit("Please provide a stock symbol using --symbol or use --ui to launch the browser-based app.")

    config = get_langsmith_config()
    log_runtime_status(f"Running stock fundamental analysis for {args.symbol}")
    if config["api_key"]:
        console.print(color_text("LangSmith tracing enabled", "cyan"))
    else:
        console.print(color_text("LangSmith tracing not configured", "yellow"))

    console.print(format_report_header(f"Fundamental Analysis: {args.symbol}"))
    if args.json:
        report_json = await generate_report_json_async(args.symbol)
        console.print(report_json)
        return

    if args.html:
        report_html = await generate_report_html_async(args.symbol)
        console.print(report_html)
        return

    result = await run_analysis_async(args.symbol)
    console.print(Panel(str(result), title="Investment Brief", border_style="green"))


if __name__ == "__main__":
    asyncio.run(async_main())
