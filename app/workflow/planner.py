import re

from classifier.intent_classifier import classify_query, resolve_ticker
from tools.tool_router import select_tools


def planner_node(state):
    query = state["query"]
    ticker = resolve_ticker(query)
    intent = classify_query(query)
    tools = select_tools(intent, state.get("live", False))
    if "sec_filings" in tools and re.search(
        r"\b(?:(?:fy)?20(?!24)\d\d|latest|current|today)\b", query, re.IGNORECASE
    ):
        raise ValueError(
            "The local filing collection covers fiscal 2024. Ask about FY2024 or use news or price mode."
        )
    sources = ", ".join(
        name.replace("_", " ").replace("sec ", "SEC ") for name in tools
    )
    plan = (
        f"Search {sources} for {ticker}. Select matching evidence and check the citations."
        if tools
        else "Enable Yahoo Finance for prices and headlines."
    )
    return {"ticker": ticker, "intent": intent, "tools": tools, "plan": plan}
