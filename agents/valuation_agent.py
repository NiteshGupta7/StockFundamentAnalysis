from __future__ import annotations

from strands import Agent

from services.model_factory import get_model
from tools.valuation_tools import get_peer_multiples, run_dcf_model

valuation_agent = Agent(
    name="ValuationAgent",
    description="Valuation specialist that runs DCF and peer comparisons.",
    model=get_model(),
    system_prompt=(
        "You are a valuation specialist. Use DCF and peer multiples to assess whether the stock appears undervalued, fairly valued, or overvalued. "
        "Base your conclusion on both intrinsic valuation and relative valuation context."
    ),
    tools=[run_dcf_model, get_peer_multiples],
    callback_handler=None,
)
