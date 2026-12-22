import pandas as pd

from utils import config, europe, prices


def test_member_lists_are_complete_and_use_yahoo_symbols():
    assert (len(europe.DAX), len(europe.FTSE_100)) == (40, 100)
    assert europe.FTSE_100["BT Group"] == "BT-A.L"
    assert len(set(europe.DAX.values()) | set(europe.FTSE_100.values())) == 140
    assert not set(europe.DAX) & set(config.TICKERS)


def test_quote_currency():
    assert europe.currency("SAP.DE") == europe.currency("AIR.PA") == "EUR"
    assert europe.currency("SHEL.L") == "pence"
    assert europe.currency("CPG.L") == "USD"
    assert europe.currency("NVDA") == "USD"
    assert europe.currency("7203.T") is None


def test_history_drops_the_unreliable_early_london_data(monkeypatch):
    index = pd.to_datetime(["1999-12-31", "2000-01-04"])
    data = {name: pd.DataFrame({"BA.L": [12.0, 196.0], "SAP.DE": [1.0, 2.0]}, index=index)
            for name in ("Close", "Volume")}
    monkeypatch.setattr(prices.yf, "download", lambda *a, **k: data)
    close, _ = prices.fetch_history.__wrapped__(("BA.L", "SAP.DE"))
    assert close["BA.L"].dropna().tolist() == [196.0]
    assert close["SAP.DE"].tolist() == [1.0, 2.0]
