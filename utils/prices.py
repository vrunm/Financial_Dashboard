"""Latest and historical prices from Yahoo Finance (unofficial, may be delayed). Only caching uses Streamlit."""
import pandas as pd
import streamlit as st
import yfinance as yf

from utils.world import history_start


def quotes_from_closes(closes):
    """Daily closes (one column per ticker) -> {ticker: (price, percent change or None, date of the price)}."""
    quotes = {}
    for ticker in closes.columns:
        series = closes[ticker].dropna()
        if series.empty:
            continue
        price = float(series.iloc[-1])
        change = (price / float(series.iloc[-2]) - 1) * 100 if len(series) > 1 else None
        quotes[ticker] = (price, change, series.index[-1].date())
    return quotes


@st.cache_data(ttl=60, show_spinner=False)
def fetch_quotes(tickers):
    """One batched request. Returns {} on failure, which is cached too, so reruns don't wait on Yahoo again."""
    try:
        # While the market is open, the last daily bar should hold the current price.
        data = yf.download(list(tickers), period="5d", interval="1d", auto_adjust=False, progress=False, timeout=10)
        return quotes_from_closes(data["Close"])
    except Exception:  # Yahoo can fail or rate limit; the rest of the dashboard must still load
        return {}


@st.cache_data(ttl=60, show_spinner=False)
def fetch_index_quote(ticker):
    """(level, percent change against the previous close or None), for symbols that have no daily history."""
    info = yf.Ticker(ticker).info
    level, previous = info.get("regularMarketPrice"), info.get("previousClose")
    if not level:
        raise ValueError(f"Yahoo returned no level for {ticker}.")
    return level, (level / previous - 1) * 100 if previous else None


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_history(tickers):
    """Full daily history with prices adjusted for splits and dividends: (close, volume), one column per ticker.

    Raises when a ticker comes back empty, so a partial download is not cached or silently used.
    """
    data = yf.download(list(tickers), period="max", interval="1d", auto_adjust=True, progress=False, timeout=30)
    close, volume = data["Close"], data["Volume"]
    missing = [t for t in tickers if t not in close or close[t].dropna().empty]
    if missing:
        raise ValueError("No price history for: " + ", ".join(missing))
    for ticker in tickers:
        start = history_start(ticker)
        if start:
            close.loc[close.index < start, ticker] = None
            volume.loc[volume.index < start, ticker] = None
    return close, volume


@st.cache_data(ttl=3600, show_spinner=False, max_entries=8)
def fetch_closes(tickers, start):
    """(adjusted closes from `start`, symbols with no data). For long lists, where one bad symbol must not stop
    the rest. Raises when nothing comes back."""
    data = yf.download(list(tickers), start=start, interval="1d", auto_adjust=True, progress=False, timeout=60)
    close = data["Close"].dropna(axis=1, how="all").dropna(how="all")
    if close.empty:
        raise ValueError("No price history came back.")
    for ticker in close.columns:
        first = history_start(ticker)
        if first:
            close.loc[close.index < first, ticker] = None
    return close, [t for t in tickers if t not in close]


def window(frame, years):
    """The last `years` years of a date-indexed frame. None means everything."""
    if years is None or frame.empty:
        return frame
    return frame[frame.index >= frame.index[-1] - pd.DateOffset(years=years)]


def rebase(close):
    """Each column set to 100 on the first day on which all columns have a price."""
    common = close.dropna()
    return common / common.iloc[0] * 100 if len(common) else common
