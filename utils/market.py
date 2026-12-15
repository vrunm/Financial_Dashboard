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


def _frame(value):
    return value if value is not None and len(value) else None


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_ownership(ticker):
    """Insider transactions, institutional and fund holders, and the ownership split. Each entry is None when
    Yahoo has nothing or that request fails. Institutional holders come from 13F filings."""
    stock = yf.Ticker(ticker)
    out = {}
    for name in ("insider_transactions", "institutional_holders", "mutualfund_holders", "major_holders"):
        try:
            out[name] = _frame(getattr(stock, name))
        except Exception:  # yfinance raises many error types
            out[name] = None
    return out


def insider_summary(transactions):
    """(buys, sells) as counts of transactions whose description says purchase or sale. Gifts and option
    exercises count as neither."""
    if transactions is None or "Text" not in transactions:
        return 0, 0
    text = transactions["Text"].fillna("").str.lower()
    return int(text.str.contains("purchase").sum()), int(text.str.contains("sale").sum())


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_short_interest(ticker):
    """Short interest fields from Yahoo's info. Raises when Yahoo returns nothing for the ticker."""
    info = yf.Ticker(ticker).info
    keys = {"sharesShort": "Shares short", "sharesShortPriorMonth": "Shares short, prior month",
            "shortPercentOfFloat": "Short % of float", "shortRatio": "Days to cover",
            "floatShares": "Float shares", "heldPercentInsiders": "Held by insiders",
            "heldPercentInstitutions": "Held by institutions"}
    found = {label: info.get(key) for key, label in keys.items() if info.get(key) is not None}
    if not found:
        raise ValueError(f"Yahoo returned no short interest for {ticker}.")
    return found


def surprise_table(history):
    """Earnings dates that already have a reported EPS -> columns Estimate, Reported, Surprise %. Newest first."""
    if history is None or history.empty:
        return history
    table = history.rename(columns={"EPS Estimate": "Estimate", "Reported EPS": "Reported",
                                    "Surprise(%)": "Surprise %"})
    keep = [c for c in ("Estimate", "Reported", "Surprise %") if c in table]
    table = table[keep].dropna(subset=["Reported"]) if "Reported" in keep else table[keep]
    return table.sort_index(ascending=False)


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_earnings_history(ticker):
    return surprise_table(yf.Ticker(ticker).get_earnings_dates(limit=24))


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_calendar(ticker):
    """Next earnings and dividend dates as {label: value}. Empty when Yahoo has none."""
    calendar = yf.Ticker(ticker).calendar or {}
    out = {}
    for key, label in (("Earnings Date", "Next earnings"), ("Ex-Dividend Date", "Ex-dividend date"),
                       ("Dividend Date", "Dividend payment date")):
        value = calendar.get(key)
        if isinstance(value, (list, tuple)):
            value = value[0] if value else None
        if value is not None:
            out[label] = value
    return out
