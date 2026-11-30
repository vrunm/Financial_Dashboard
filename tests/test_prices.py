import pandas as pd
import pytest

from utils import config, prices


def test_every_company_has_a_ticker():
    assert set(config.TICKERS) == set(config.SECTORS)


def test_quotes_from_closes_skips_gaps_and_empty_tickers():
    closes = pd.DataFrame(
        {"A": [100.0, 110.0, None], "B": [None, None, 5.0], "C": [None, None, None]},
        index=pd.to_datetime(["2026-11-24", "2026-11-25", "2026-11-27"]),
    )
    quotes = prices.quotes_from_closes(closes)
    price, change, day = quotes["A"]
    assert (price, str(day)) == (110.0, "2026-11-25")
    assert change == pytest.approx(10.0)
    assert quotes["B"][:2] == (5.0, None)
    assert "C" not in quotes


def test_fetch_returns_nothing_when_yahoo_fails_or_is_empty(monkeypatch):
    def boom(*args, **kwargs):
        raise ConnectionError("blocked")

    monkeypatch.setattr(prices.yf, "download", boom)
    assert prices.fetch_quotes.__wrapped__(("A",)) == {}
    monkeypatch.setattr(prices.yf, "download", lambda *args, **kwargs: {"Close": pd.DataFrame(columns=["A"])})
    assert prices.fetch_quotes.__wrapped__(("A",)) == {}
