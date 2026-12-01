"""News, analyst estimates and company market data from Yahoo Finance (unofficial). Only caching uses Streamlit."""
from urllib.parse import urlparse

import streamlit as st
import yfinance as yf


def safe_url(url):
    return url if isinstance(url, str) and urlparse(url).scheme in ("http", "https") else None


def parse_news(items):
    """Yahoo news items -> [{title, publisher, published, url}], newest first. Incomplete items are skipped."""
    out = []
    for item in items or []:
        content = item.get("content") or {}
        url = None
        for key in ("clickThroughUrl", "canonicalUrl"):
            url = url or safe_url((content.get(key) or {}).get("url"))
        if not content.get("title") or not url:
            continue
        out.append({"title": content["title"], "url": url,
                    "publisher": (content.get("provider") or {}).get("displayName") or "Unknown",
                    "published": (content.get("pubDate") or "")[:10]})
    return sorted(out, key=lambda n: n["published"], reverse=True)


def escape_markdown(text):
    """Make outside text safe to place inside Markdown."""
    return "".join("\\" + c if c in "\\`*_[]()<>#|~$:" else c for c in text)


@st.cache_data(ttl=900, show_spinner=False)
def fetch_news(ticker):
    return parse_news(yf.Ticker(ticker).news)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_estimates(ticker):
    """Each entry is None when Yahoo has nothing or that request fails."""
    stock = yf.Ticker(ticker)
    out = {}
    for name in ("analyst_price_targets", "recommendations", "earnings_estimate", "revenue_estimate"):
        try:
            value = getattr(stock, name)
            out[name] = value if value is not None and len(value) else None
        except Exception:  # yfinance raises many error types
            out[name] = None
    return out


@st.cache_data(ttl=900, show_spinner=False)
def fetch_market_cap(ticker):
    """Yahoo's market cap, price and share count (market cap / price covers all share classes).

    Raises when unavailable, so the failure is not cached.
    """
    info = yf.Ticker(ticker).info
    cap = info.get("marketCap")
    price = info.get("currentPrice") or info.get("regularMarketPrice")
    if not cap or not price:
        raise ValueError(f"Yahoo returned no market cap or price for {ticker}.")
    return {"market_cap": cap, "price": price, "shares": cap / price, "trailing_pe": info.get("trailingPE")}
