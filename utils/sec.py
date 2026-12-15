"""Shared SEC EDGAR access for the app: the User-Agent rule and a cached JSON fetch."""
import requests
import streamlit as st

from utils.fundamentals import user_agent

SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{accession}/"


def get(url, **kwargs):
    """GET with the SEC User-Agent. Raises on HTTP errors, so failures are not cached by callers."""
    resp = requests.get(url, headers={"User-Agent": user_agent()}, timeout=60, **kwargs)
    resp.raise_for_status()
    return resp


@st.cache_data(ttl=1800, show_spinner=False)
def fetch_submissions(cik):
    return get(SUBMISSIONS_URL.format(cik=cik)).json()
