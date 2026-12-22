from utils import config, europe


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
