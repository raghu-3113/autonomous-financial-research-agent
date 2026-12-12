"""Optional Yahoo Finance data. Return a common evidence format."""

import re
from datetime import UTC, datetime
from math import isfinite
from urllib.parse import urlsplit

from classifier.intent_classifier import COMPANIES


def _stock(ticker):
    import yfinance

    return yfinance.Ticker(ticker)


def _record(ticker, title, text, date=None):
    text = " ".join(text.split())
    return {
        "title": title,
        "text": text,
        "url": f"https://finance.yahoo.com/quote/{ticker}/",
        "date": date or datetime.now(UTC).date().isoformat(),
    }


def get_stock_price(ticker):
    stock = _stock(ticker)
    history = stock.history(period="5d", auto_adjust=False, timeout=8)
    if history.empty:
        return []
    close = history["Close"].dropna()
    if close.empty or not isfinite(close.iloc[-1]):
        return []
    return [
        _record(
            ticker,
            "Yahoo Finance · Daily price",
            f"{ticker} last reported daily close was USD {close.iloc[-1]:,.2f}.",
            close.index[-1].date().isoformat(),
        )
    ]


def get_company_info(ticker):
    info = _stock(ticker).info or {}
    values = [
        f"{label} {info[key]}"
        for key, label in (
            ("longName", "Company"),
            ("sector", "Sector"),
            ("marketCap", "Market cap (USD)"),
            ("website", "Website"),
        )
        if info.get(key)
    ]
    return (
        [_record(ticker, "Yahoo Finance · Profile", " · ".join(values))]
        if values
        else []
    )


def get_company_news(ticker, intent="news_research"):
    results = []
    issuer = re.compile(rf"\b(?:{ticker}|{COMPANIES[ticker]})\b", re.IGNORECASE)
    for article in _stock(ticker).get_news(count=30) or []:
        content = article.get("content") or article
        title = " ".join((content.get("title") or "").split())
        if not issuer.search(title) or any(r["text"] == title for r in results):
            continue
        if intent == "risk_analysis" and not any(
            word in title.lower()
            for word in (
                "risk",
                "lawsuit",
                "supply",
                "competition",
                "regulat",
                "warning",
                "decline",
                "antitrust",
                "cyber",
                "investigation",
            )
        ):
            continue
        link = (content.get("canonicalUrl") or {}).get("url") or article.get("link")
        row = _record(
            ticker,
            "Yahoo Finance · Headline",
            title,
            (content.get("pubDate") or "")[:10] or "Undated",
        )
        if link and urlsplit(link).scheme == "https" and urlsplit(link).hostname:
            row["url"] = link
        results.append(row)
    return results[:5]
