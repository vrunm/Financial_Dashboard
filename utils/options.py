"""Option chains from Yahoo Finance and Black-Scholes values. Only caching uses Streamlit.

Greeks come from the Black-Scholes model with no dividends, applied to Yahoo's implied volatility. American
options on dividend payers will differ somewhat.
"""
import math

import pandas as pd
import streamlit as st
import yfinance as yf

SQRT_TWO = math.sqrt(2)


def norm_cdf(x):
    return 0.5 * (1 + math.erf(x / SQRT_TWO))


def norm_pdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def _d1_d2(spot, strike, years, rate, vol):
    d1 = (math.log(spot / strike) + (rate + 0.5 * vol * vol) * years) / (vol * math.sqrt(years))
    return d1, d1 - vol * math.sqrt(years)


def price(kind, spot, strike, years, rate, vol):
    """Black-Scholes price of a 'call' or 'put'."""
    if years <= 0 or vol <= 0:
        return max(spot - strike, 0.0) if kind == "call" else max(strike - spot, 0.0)
    d1, d2 = _d1_d2(spot, strike, years, rate, vol)
    discounted = strike * math.exp(-rate * years)
    if kind == "call":
        return spot * norm_cdf(d1) - discounted * norm_cdf(d2)
    return discounted * norm_cdf(-d2) - spot * norm_cdf(-d1)


def greeks(kind, spot, strike, years, rate, vol):
    """Delta, gamma, vega (per 1 vol point), theta (per day) and rho (per 1 rate point). None when the inputs
    leave no time or volatility."""
    if years <= 0 or vol <= 0 or spot <= 0 or strike <= 0:
        return None
    d1, d2 = _d1_d2(spot, strike, years, rate, vol)
    root = math.sqrt(years)
    decay = -spot * norm_pdf(d1) * vol / (2 * root)
    carry = rate * strike * math.exp(-rate * years)
    sign = 1 if kind == "call" else -1
    return {
        "Delta": norm_cdf(d1) if kind == "call" else norm_cdf(d1) - 1,
        "Gamma": norm_pdf(d1) / (spot * vol * root),
        "Vega": spot * norm_pdf(d1) * root / 100,
        "Theta": (decay - sign * carry * norm_cdf(sign * d2)) / 365,
        "Rho": sign * strike * years * math.exp(-rate * years) * norm_cdf(sign * d2) / 100,
    }


def implied_vol(kind, market_price, spot, strike, years, rate):
    """Volatility that reproduces `market_price`, by bisection. None when the price is outside what the model
    can produce."""
    if years <= 0 or market_price <= 0:
        return None
    low, high = 1e-4, 5.0
    if not price(kind, spot, strike, years, rate, low) <= market_price <= price(kind, spot, strike, years, rate, high):
        return None
    for _ in range(100):
        mid = (low + high) / 2
        if price(kind, spot, strike, years, rate, mid) < market_price:
            low = mid
        else:
            high = mid
    return (low + high) / 2


MIN_YAHOO_VOL = 0.02  # Yahoo shows values near zero when its quote is stale, for example outside market hours


def row_vol(row, kind, spot, years, rate):
    """Yahoo's implied volatility when it looks real, else one solved from the bid/ask midpoint or last price.
    None when neither works."""
    given = row.impliedVolatility
    if pd.notna(given) and given >= MIN_YAHOO_VOL:
        return float(given)
    mid = (row.bid + row.ask) / 2 if row.bid > 0 and row.ask > 0 else row.lastPrice
    return implied_vol(kind, mid, spot, row.strike, years, rate) if pd.notna(mid) else None


def add_greeks(chain, kind, spot, years, rate):
    """The chain with a Vol column and Delta, Gamma, Vega, Theta and Rho columns."""
    rows = []
    for row in chain.itertuples():
        vol = row_vol(row, kind, spot, years, rate)
        found = greeks(kind, spot, row.strike, years, rate, vol) if vol else None
        rows.append({"Vol": vol, **(found or {})})
    extra = pd.DataFrame(rows, index=chain.index, columns=["Vol", "Delta", "Gamma", "Vega", "Theta", "Rho"])
    return pd.concat([chain, extra], axis=1)


def put_call_ratio(calls, puts, column="openInterest"):
    """Puts over calls by open interest (or volume). None when there are no calls."""
    total = float(calls[column].fillna(0).sum())
    return float(puts[column].fillna(0).sum()) / total if total > 0 else None


def years_to(expiry, today=None):
    today = today or pd.Timestamp.today().normalize()
    return max((pd.Timestamp(expiry) - today).days, 0) / 365


@st.cache_data(ttl=300, show_spinner=False)
def fetch_expiries(ticker):
    expiries = yf.Ticker(ticker).options
    if not expiries:
        raise ValueError(f"No listed options for {ticker}.")
    return list(expiries)


@st.cache_data(ttl=300, show_spinner=False)
def fetch_chain(ticker, expiry):
    """(calls, puts) for one expiry."""
    chain = yf.Ticker(ticker).option_chain(expiry)
    return chain.calls, chain.puts


def term_structure(ticker, spot, expiries, rate, count=8):
    """At-the-money call volatility for the next `count` expiries: [(expiry, vol)]. Expiries with no usable
    value are left out."""
    out = []
    for expiry in expiries[:count]:
        calls, _ = fetch_chain(ticker, expiry)
        if calls.empty:
            continue
        nearest = calls.iloc[(calls.strike - spot).abs().argsort().iloc[0]]
        vol = row_vol(nearest, "call", spot, years_to(expiry), rate)
        if vol:
            out.append((expiry, vol))
    return out
