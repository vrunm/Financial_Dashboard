import pandas as pd

from utils import config, prices, world


def test_member_lists_are_complete_and_use_yahoo_symbols():
    assert (len(world.DAX), len(world.FTSE_100)) == (40, 100)
    assert world.FTSE_100["BT Group"] == "BT-A.L"
    assert len(set(world.DAX.values()) | set(world.FTSE_100.values())) == 140
    assert (len(world.STI), len(world.KOSPI_200)) == (30, 200)
    assert world.KOSPI_200["Amorepacific"] == "090430.KS"  # leading zeros are part of the code
    assert len(world.COMPANIES_ABROAD) == len(set(world.COMPANIES_ABROAD.values())) == 370
    assert not set(world.COMPANIES_ABROAD) & set(config.TICKERS)


def test_quote_currency():
    assert world.currency("SAP.DE") == world.currency("AIR.PA") == "EUR"
    assert world.currency("SHEL.L") == "pence"
    assert world.currency("CPG.L") == "USD"
    assert world.currency("NVDA") == "USD"
    assert world.currency("D05.SI") == "SGD"
    assert world.currency("J36.SI") == "USD"
    assert world.currency("005930.KS") == "KRW"
    assert world.currency("7203.T") is None


def test_history_drops_the_unreliable_early_london_data(monkeypatch):
    index = pd.to_datetime(["1999-12-31", "2000-01-04"])
    data = {name: pd.DataFrame({"BA.L": [12.0, 196.0], "SAP.DE": [1.0, 2.0]}, index=index)
            for name in ("Close", "Volume")}
    monkeypatch.setattr(prices.yf, "download", lambda *a, **k: data)
    close, _ = prices.fetch_history.__wrapped__(("BA.L", "SAP.DE"))
    assert close["BA.L"].dropna().tolist() == [196.0]
    assert close["SAP.DE"].tolist() == [1.0, 2.0]
