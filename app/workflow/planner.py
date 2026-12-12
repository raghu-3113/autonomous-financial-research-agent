from classifier.intent_classifier import classify_query, resolve_ticker
from tools.sec_tool import fiscal_year
from tools.tool_router import select_tools


def planner_node(state):
    query = state["query"]
    ticker = resolve_ticker(query)
    intent = classify_query(query)
    tools = select_tools(intent, state.get("live", False))
    period = " FY" + fiscal_year(ticker, query) if "sec_filings" in tools else ""
    sources = ", ".join(
        name.replace("_", " ").replace("sec ", "SEC ") for name in tools
    )
    plan = (
        f"Search {sources} for {ticker}{period}. Select matching evidence and check the citations."
        if tools
        else "Enable Yahoo Finance for prices and headlines."
    )
    return {"ticker": ticker, "intent": intent, "tools": tools, "plan": plan}
