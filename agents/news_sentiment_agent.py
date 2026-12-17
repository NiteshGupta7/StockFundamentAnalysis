from __future__ import annotations

from strands import Agent

from services.model_factory import get_model
from tools.news_tools import analyze_sentiment, search_recent_news

news_sentiment_agent = Agent(
    name="NewsAndSentimentAgent",
    description="News desk that gathers recent stock news and determines overall sentiment.",
    model=get_model(),
    system_prompt=(
        "You are the news desk and sentiment analyst. Use the recent-news and sentiment tools to summarize the latest market narrative, "
        "neutralize noise, and conclude whether the sentiment is bullish, bearish, or neutral."
    ),
    tools=[search_recent_news, analyze_sentiment],
    callback_handler=None,
)
