"""Look up any US-listed company by ticker or name, using the SEC's ticker file. Only caching uses Streamlit."""
import pandas as pd
import streamlit as st

from utils.config import COMPANIES, TICKERS
from utils.sec import get

TICKER_FILE = "https://www.sec.gov/files/company_tickers.json"


def parse_tickers(payload):
    """The SEC ticker file -> frame with columns cik, ticker, title."""
    rows = [{"cik": int(v["cik_str"]), "ticker": str(v["ticker"]).upper(), "title": str(v["title"])}
            for v in payload.values()]
    return pd.DataFrame(rows, columns=["cik", "ticker", "title"])


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def fetch_universe():
    return parse_tickers(get(TICKER_FILE).json())


def search(table, query, limit=10):
    """Rows whose ticker equals the query (first) or whose name contains it."""
    query = query.strip()
    if not query:
        return table.iloc[0:0]
    exact = table[table.ticker == query.upper()]
    named = table[table.title.str.contains(query, case=False, regex=False) & ~table.index.isin(exact.index)]
    return pd.concat([exact, named]).head(limit)


def find_tickers(table, text):
    """Comma separated tickers -> ([(name, ticker, cik)] in the order typed, [tickers the SEC file does not list])."""
    found, missing = [], []
    for ticker in dict.fromkeys(t.strip().upper() for t in text.split(",") if t.strip()):
        match = table[table.ticker == ticker]
        if match.empty:
            missing.append(ticker)
        else:
            found.append((match.iloc[0].title, ticker, int(match.iloc[0].cik)))
    return found, missing


def unique_companies(entries):
    """(name, ticker, cik) entries with the first one kept for each CIK, so a company is not listed twice under
    the SEC's spelling of its name or a second share class."""
    kept = {}
    for entry in entries:
        kept.setdefault(entry[2], entry)
    return list(kept.values())


def known_entries():
    """The ten built-in companies as {name: (ticker, cik)}."""
    return {name: (TICKERS[name], cik) for name, cik in COMPANIES.items()}


def cik_for(name, ticker):
    """CIK of a built-in company, else of the ticker from the SEC file. None when not found."""
    if name in COMPANIES:
        return COMPANIES[name]
    match = fetch_universe()
    match = match[match.ticker == ticker.upper()]
    return None if match.empty else int(match.iloc[0].cik)
