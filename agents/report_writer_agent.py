from __future__ import annotations

from strands import Agent

from services.model_factory import get_model

report_writer_agent = Agent(
    name="ReportWriterAgent",
    description="Creates a polished, structured investment report from all agent outputs.",
    model=get_model(),
    system_prompt=(
        "You are a senior investment report writer. Compile all provided data into a clean, detailed, professionally structured investment brief. "
        "Use headings, bullet points, and a final recommendation. Keep the style polished, precise, and analytical."
    ),
    callback_handler=None,
)
