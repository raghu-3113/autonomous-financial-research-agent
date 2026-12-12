"""Resolve supported issuers and route requests without a network call."""

import re

COMPANIES = {"AAPL": "Apple", "NVDA": "NVIDIA", "TSLA": "Tesla"}


def resolve_ticker(query: str) -> str:
    if not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
        raise ValueError("Enter a question of up to 500 characters.")
    found = [
        ticker
        for ticker, name in COMPANIES.items()
        if re.search(rf"\b({name}|{ticker})\b", query, re.IGNORECASE)
    ]
    if len(found) != 1:
        raise ValueError(
            "Include one company per question. Choose Apple, NVIDIA or Tesla."
        )
    return found[0]


def classify_query(query: str) -> str:
    query = query.lower()
    rules = [
        ("news_research", r"\b(news|headlines?|announcements?)\b"),
        ("stock_analysis", r"\b(price|stock|shares?|quote)\b"),
        (
            "financial_performance",
            r"\b(revenues?|earnings|income|profit|margins?|sales|cash flow|financial performance)\b",
        ),
        (
            "sec_filing_analysis",
            r"\b(sec|10[ -]?k|filings?|disclosures?|annual report)\b",
        ),
        (
            "risk_analysis",
            r"\b(risks?|threats?|challenges?|supply chain|competition|cybersecurity|regulation)\b",
        ),
    ]
    return next(
        (intent for intent, pattern in rules if re.search(pattern, query)),
        "company_overview",
    )
