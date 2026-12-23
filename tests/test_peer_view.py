import pandas as pd
from streamlit.testing.v1 import AppTest

from utils import fundamentals, market, universe


def page():
    import streamlit as st

    from utils.market_views import peer_view

    if st.checkbox("Peer view", value=True, key="show"):
        peer_view("Alpha Inc", "AAA", 1)


def test_typed_peers_show_and_are_kept_after_leaving_the_view(monkeypatch):
    listed = universe.parse_tickers({"0": {"cik_str": 2, "ticker": "BBB", "title": "Beta Corp"}})
    year = pd.DataFrame({"2025-12-31": {"Revenue": 50.0, "Net income": 10.0, "Operating income": 12.0, "D&A": 3.0,
                                        "Total debt": 20.0, "Cash": 5.0, "Equity": 40.0, "Free cash flow": 8.0}})
    monkeypatch.setattr(universe, "fetch_universe", lambda: listed)
    monkeypatch.setattr(fundamentals, "fetch_financials", lambda cik: {"annual": year, "trailing": pd.DataFrame()})
    monkeypatch.setattr(market, "fetch_market_cap", lambda ticker: {"market_cap": 200.0})

    at = AppTest.from_function(page).run(timeout=30)
    at.text_input(key="peer_input").input("bbb, nope").run()
    assert not at.exception
    assert list(at.dataframe[0].value.index) == ["Alpha Inc", "Beta Corp"]
    assert [w.value for w in at.warning] == ["Not found: NOPE"]

    at.checkbox(key="show").uncheck().run()
    at.checkbox(key="show").check().run()
    assert at.text_input(key="peer_input").value == "bbb, nope"
    assert list(at.dataframe[0].value.index) == ["Alpha Inc", "Beta Corp"]
