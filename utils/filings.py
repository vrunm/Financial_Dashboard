"""Fetch any company's 10-K, 10-Q and 20-F text from EDGAR on request. Only caching uses Streamlit."""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from utils import config, edgar
from utils.data import period_label
from utils.fundamentals import user_agent
from utils.textsearch import FILING_COLUMNS

# Exhibits and full financial statements are mostly tables, which read and search badly as text.
SKIPPED = {"Exhibits", "Financial Statements", "Financial Statements and Supplementary Data"}
SECTION_LIMIT = 200_000
FULL_LIMIT = 600_000
FORMS = ("10-K", "10-Q", "20-F")


@st.cache_data(ttl=3600, show_spinner=False, max_entries=100)
def list_filings(cik, years=4):
    """10-K, 10-Q and 20-F filings of the last `years` years, newest first."""
    since = (date.today() - timedelta(days=365 * years)).isoformat()
    return usable(edgar.EdgarClient(user_agent()).list_filings(cik, since, FORMS))


def usable(filings):
    """Newest first, without 10-Qs older than the first 10-K listed: their quarter number cannot be known."""
    annual = [f.report_date for f in filings if f.form in edgar.ANNUAL_FORMS]
    first = min(annual, default="")
    return sorted((f for f in filings if f.form in edgar.ANNUAL_FORMS or f.report_date > first),
                  key=lambda f: f.report_date, reverse=True)


def label(filing):
    return f"{filing.form} {period_label(filing.year, filing.quarter)} (period ended {filing.report_date})"


def rows(company, filing, sections):
    """{section: text} of one filing -> rows with the columns the search and redline tools use."""
    period = period_label(filing.year, filing.quarter)
    return [(company, filing.form, filing.year, filing.quarter, period, name, text)
            for name, text in sections.items() if len(text) >= 40]


@st.cache_data(ttl=24 * 3600, show_spinner=False, max_entries=20)
def fetch_sections(filing):
    """{section: text} of one filing."""
    client = edgar.EdgarClient(user_agent())
    if filing.form == "20-F":
        text = edgar.html_to_text(client.get(filing.url).content)
        return edgar.sections_20f(text, config.TWENTYF_ITEMS, SECTION_LIMIT, FULL_LIMIT)
    items = config.TENK_ITEMS if filing.form == "10-K" else config.TENQ_ITEMS
    wanted = {name: item for name, item in items.items() if name not in SKIPPED}
    return edgar.extract_filing(client, filing, wanted, limit=SECTION_LIMIT)


def load(company, filings):
    frame = [row for f in filings for row in rows(company, f, fetch_sections(f))]
    return pd.DataFrame(frame, columns=FILING_COLUMNS)
