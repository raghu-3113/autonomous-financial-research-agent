"""Rank EDGAR passages within a single issuer and section."""

import json
import re
from functools import lru_cache
from pathlib import Path

from classifier.intent_classifier import COMPANIES

DATA = Path(__file__).resolve().parents[2] / "data"
ITEMS = {"1": "Business", "1A": "Risk factors", "7": "Financial discussion"}
IGNORE = {
    "what",
    "who",
    "how",
    "when",
    "does",
    "did",
    "can",
    "which",
    "could",
    "are",
    "the",
    "and",
    "for",
    "from",
    "that",
    "with",
    "its",
    "about",
    "face",
    "faces",
    "company",
    "inc",
    "financial",
    "performance",
    "analyze",
    "describe",
    "summarize",
    "main",
    "key",
    "top",
    "major",
    "business",
    "model",
    "risks",
    "risk",
    "factors",
    "overview",
    "report",
    "annual",
    "filing",
    "filings",
    "sec",
    "disclosures",
    "disclosure",
    "explain",
}
IGNORE.update(
    {
        "change",
        "changed",
        "changes",
        "disclose",
        "discuss",
        "identify",
        "please",
        "face",
        "year",
        "fiscal",
    }
)
IGNORE.update(s.lower() for s in (*COMPANIES, *COMPANIES.values()))


IGNORE.update(
    {"latest", "current", "today", "year", "most", "recent", "available", "earnings"}
)
YEARS = {
    ticker: sorted(path.stem[-4:] for path in DATA.glob(f"{ticker}-20??.json"))
    for ticker in COMPANIES
}


def fiscal_year(ticker: str, query: str) -> str:
    years = YEARS[ticker]
    requested = set(re.findall(r"\b(?:fy\s*)?(20[0-9]{2})\b", query, re.IGNORECASE))
    if len(requested) > 1 or not requested.issubset(years):
        raise ValueError(
            f"Choose one fiscal year for {ticker}. Available years are {', '.join(years)}."
        )
    return next(iter(requested), years[-1])


@lru_cache(maxsize=12)
def filing(ticker: str, year: str) -> dict:
    if ticker not in COMPANIES or year not in YEARS[ticker]:
        raise ValueError("Unknown issuer")
    return json.loads((DATA / f"{ticker}-{year}.json").read_text(encoding="utf-8"))


def terms(text: str) -> list[str]:
    return [
        word.removesuffix("s")
        for word in re.findall(r"[a-z]{3,}", text.lower())
        if word not in IGNORE
    ]


def get_sec_filings(ticker: str, query: str, intent: str) -> list[dict]:
    item = {"company_overview": "1", "financial_performance": "7"}.get(intent, "1A")
    year = fiscal_year(ticker, query)
    doc = filing(ticker, year)
    words = terms(query)
    if not words:
        words = {
            "1": [],
            "7": ["revenue", "sale", "increased"],
            "1A": ["competition", "supplier", "demand"],
        }[item]
    phrase = " ".join(words)
    revenue = "revenue" in words

    def score(passage):
        tokens = terms(passage)
        if revenue and "sale" in tokens:
            tokens.append("revenue")
        hits = len(set(words).intersection(tokens))
        # Favor company-wide revenue over a cost or segment line.
        total = revenue and bool(
            re.search(r"total (?:net sales|revenues?)\b", passage, re.IGNORECASE)
        )
        return (
            hits,
            total
            and bool(
                re.search(
                    r"total (?:net sales|revenues?) (?:of|was|were) \$",
                    passage,
                    re.IGNORECASE,
                )
            ),
            total,
            revenue and "$" in passage and not passage.startswith("Cost of"),
            bool(phrase and phrase in " ".join(tokens)),
            -len(tokens) if hits else 0,
        )

    passages = sorted(dict.fromkeys(doc[item]), key=score, reverse=True)
    return [
        {
            "title": f"{ticker} · FY{year} · Item {item} · {ITEMS[item]}",
            "url": doc["url"],
            "text": text,
            "date": doc["fiscal_end"],
            "item": item,
        }
        for text in passages
        if not words or score(text)[0]
    ][:4]
