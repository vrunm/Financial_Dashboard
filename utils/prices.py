"""Latest stock prices from Yahoo Finance (unofficial, may be delayed). Only the cache decorator uses Streamlit."""
import streamlit as st
import yfinance as yf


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
