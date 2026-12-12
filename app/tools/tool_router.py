ROUTES = {
    "company_overview": ["sec_filings", "company_info"],
    "risk_analysis": ["sec_filings", "company_news"],
    "sec_filing_analysis": ["sec_filings"],
    "financial_performance": ["sec_filings"],
    "stock_analysis": ["stock_price"],
    "news_research": ["company_news"],
}


def select_tools(intent: str, live: bool) -> list[str]:
    return [tool for tool in ROUTES[intent] if live or tool == "sec_filings"]
