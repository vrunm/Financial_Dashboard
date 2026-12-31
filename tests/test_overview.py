from datetime import date

import pandas as pd
from streamlit.testing.v1 import AppTest

import app
from utils import events, fundamentals, market, prices


def page():
    from utils.overview_view import overview_page

    overview_page()


def test_a_failed_source_leaves_the_rest_of_the_overview(monkeypatch):
    def unavailable(*args):
        raise ConnectionError("down")

    year = pd.DataFrame({"2025-12-31": {"Revenue": 50e9, "Net income": 10e9, "Operating income": 12e9, "D&A": 3e9,
                                        "Total debt": 20e9, "Cash": 5e9, "Free cash flow": 8e9, "Equity": 40e9}})
    monkeypatch.setattr(prices, "fetch_quotes", lambda tickers: {"ABBV": (100.0, 1.5, date(2026, 12, 30))})
    monkeypatch.setattr(market, "fetch_market_cap", lambda ticker: {"market_cap": 200e9})
    monkeypatch.setattr(fundamentals, "fetch_financials", lambda cik: {"annual": year, "trailing": pd.DataFrame()})
    monkeypatch.setattr(prices, "fetch_history", unavailable)
    monkeypatch.setattr(events, "fetch_filings", lambda cik: [])

    at = AppTest.from_function(page).run(timeout=30)
    assert not at.exception
    assert [m.value for m in at.metric] == ["$100.00", "$200.00B", "20.0x", "14.3x", "$50.00B", "$10.00B",
                                            "$8.00B", "20.0%"]
    assert any("Price history is unavailable" in w.value for w in at.warning)
    assert any("No recent filings" in i.value for i in at.info)


def test_every_page_is_in_exactly_one_menu_section():
    listed = [area for areas in app.SECTIONS.values() for area in areas]
    assert sorted(listed) == sorted(app.AREAS)
