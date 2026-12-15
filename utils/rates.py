"""Treasury yields and corporate credit spreads from FRED's CSV download (no key). Only caching uses Streamlit."""
import io

import pandas as pd
import requests
import streamlit as st

FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
TREASURY = {"3 month": "DGS3MO", "2 year": "DGS2", "10 year": "DGS10", "30 year": "DGS30"}
SPREADS = {
    "Investment grade (ICE BofA)": "BAMLC0A0CM",
    "BBB (ICE BofA)": "BAMLC0A4CBBB",
    "High yield (ICE BofA)": "BAMLH0A0HYM2",
    "Moody's Baa minus 10-year Treasury": "BAA10Y",
}


def parse_fred(text):
    """One FRED series CSV -> Series indexed by date. Blank or '.' values (holidays) are dropped."""
    frame = pd.read_csv(io.StringIO(text), na_values=".")
    if frame.shape[1] != 2 or frame.columns[0] != "observation_date":
        raise ValueError("Unexpected response from FRED.")
    series = frame.set_index(pd.to_datetime(frame.iloc[:, 0])).iloc[:, 1]
    series.index.name = "Date"
    return pd.to_numeric(series, errors="coerce").dropna()


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def fetch_series(series_id):
    resp = requests.get(FRED_URL, params={"id": series_id}, timeout=30)
    resp.raise_for_status()
    return parse_fred(resp.text)


def transform(series, how):
    """'yoy' turns a monthly index into its percent change over 12 months; anything else leaves it unchanged."""
    if how == "yoy":
        return (series.pct_change(12) * 100).dropna()
    return series
