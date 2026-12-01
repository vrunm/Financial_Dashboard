"""Fundamentals, risk, price history, news and rates. No network."""
import pandas as pd
import pytest

from utils import fundamentals as f
from utils import market, prices, rates, risk


def fact(end, val, start=None, filed="2026-02-01", form="10-K"):
    out = {"end": end, "val": val, "filed": filed, "form": form}
    if start:
        out["start"] = start
    return out


def tag(*values):
    return {"units": {"USD": list(values)}}


def year(y, val, **kwargs):
    return fact(f"{y}-12-31", val, start=f"{y}-01-01", **kwargs)


def test_annual_values_ignores_quarters_and_prefers_restatements_and_tag_order():
    facts = {
        "First": tag(year(2025, 10, filed="2026-02-01"), year(2025, 11, filed="2027-02-01"),
                     fact("2025-12-31", 3, start="2025-10-01", filed="2028-01-01"), year(2024, 99, form="10-Q")),
        "Second": tag(year(2025, 500), year(2024, 8)),
    }
    assert f.annual_values(facts, ["First", "Second"]) == {"2025-12-31": 11, "2024-12-31": 8}


def test_statements_derive_lines_and_keep_missing_values_as_none():
    facts = {
        "Revenues": tag(year(2024, 100), year(2025, 120)),
        "CostOfRevenue": tag(year(2025, 70)),
        "NetCashProvidedByUsedInOperatingActivities": tag(year(2025, 30)),
        "PaymentsToAcquirePropertyPlantAndEquipment": tag(year(2025, 10)),
        "Depreciation": tag(year(2025, 4)),
    }
    s = f.build_statements(facts)
    assert list(s.columns) == ["2024-12-31", "2025-12-31"]
    assert s.loc["Gross profit", "2025-12-31"] == 50
    assert s.loc["Free cash flow", "2025-12-31"] == 20
    assert s.loc["D&A", "2025-12-31"] is None  # depreciation alone is not D&A
    assert s.loc["Net income", "2025-12-31"] is None
    table = f.ratios(s)
    assert table.loc["Revenue growth", "2025-12-31"] == pytest.approx(0.2)
    assert table.loc["Revenue growth", "2024-12-31"] is None
    assert table.loc["Net margin", "2025-12-31"] is None


@pytest.mark.parametrize("row, expected", [
    ({"LT noncurrent": 60, "All current debt": 5, "LT current": 3, "Short-term borrowings": 2}, 65),
    ({"LT noncurrent": 60, "LT current": 3, "Short-term borrowings": 2}, 65),
    ({"LT and leases noncurrent": 40, "LT current": 1}, 41),
    ({"LT total": 50, "LT current": 3, "Short-term borrowings": 2}, 52),
    ({"All current debt": 5}, None),
])
def test_total_debt_does_not_double_count(row, expected):
    assert f.total_debt(row) == expected


def test_multiples_and_negative_equity():
    latest = {"Net income": 10, "Revenue": 100, "Equity": -5, "Total debt": 30, "Cash": 10,
              "Operating income": 18, "D&A": 6, "Free cash flow": 12}
    out = f.multiples(latest, 200)
    assert out["P/E"] == 20
    assert out["EV / EBITDA"] == pytest.approx(220 / 24)
    assert out["Price / book"] is None
    assert f.multiples({**latest, "Total debt": None}, 200)["EV / sales"] is None


def test_dcf_matches_hand_calculation_and_rejects_bad_inputs():
    out = f.dcf(fcf=100, growth=0.0, discount=0.10, terminal_growth=0.0, years=1, debt=200, cash=50, shares=10)
    assert out["enterprise"] == pytest.approx(1000)
    assert out["per_share"] == pytest.approx(85)
    with pytest.raises(ValueError):
        f.dcf(100, 0.0, 0.02, 0.03, 5, 0, 0, 1)
    with pytest.raises(ValueError):
        f.dcf(-1, 0.0, 0.1, 0.02, 5, 0, 0, 1)


def test_user_agent_has_a_default(monkeypatch):
    monkeypatch.delenv("SEC_USER_AGENT", raising=False)
    assert f.user_agent() == f.DEFAULT_USER_AGENT


def test_weights():
    assert risk.normalize_weights({"A": 3, "B": 1, "C": 0}) == {"A": 0.75, "B": 0.25}
    for bad in ({"A": 0}, {"A": 2, "B": -1}):
        with pytest.raises(ValueError):
            risk.normalize_weights(bad)


def test_risk_measures():
    bench = pd.Series([0.01, -0.02, 0.005, -0.01] * 10)
    out = risk.risk_summary(bench * 2, bench)
    assert out["Beta"] == pytest.approx(2)
    assert out["Value at risk"] == pytest.approx(0.04)
    assert out["Expected shortfall"] == pytest.approx(0.04)
    assert risk.max_drawdown(pd.Series([-0.5, 1.0])) == pytest.approx(-0.5)
    with pytest.raises(ValueError):
        risk.risk_summary(bench[:5], bench[:5])


def test_portfolio_returns_use_shared_days():
    close = pd.DataFrame({"A": [None, 100.0, 110.0], "B": [50.0, 50.0, 45.0]})
    returns = risk.daily_returns(close)
    assert risk.portfolio_returns(returns, {"A": 0.5, "B": 0.5}).tolist() == pytest.approx([0.0])


def test_window_and_rebase():
    index = pd.to_datetime(["2024-01-02", "2025-06-02", "2026-06-02"])
    close = pd.DataFrame({"A": [10.0, 20.0, 30.0], "B": [None, 5.0, 10.0]}, index=index)
    assert len(prices.window(close, 1)) == 2
    assert len(prices.window(close, None)) == 3
    assert prices.rebase(close).iloc[-1].tolist() == [150.0, 200.0]


def test_history_rejects_a_missing_ticker(monkeypatch):
    frame = pd.DataFrame({"A": [1.0], "B": [None]})
    monkeypatch.setattr(prices.yf, "download", lambda *a, **k: {"Close": frame, "Volume": frame})
    with pytest.raises(ValueError, match="B"):
        prices.fetch_history.__wrapped__(("A", "B"))


def test_parse_news_skips_unsafe_and_incomplete_items():
    def item(title, url, day):
        return {"content": {"title": title, "pubDate": f"{day}T00:00:00Z", "canonicalUrl": {"url": url}}}

    items = [item("Old", "https://a.example", "2026-01-01"), item("New", "https://b.example", "2026-02-01"),
             item("Bad", "javascript:alert(1)", "2026-03-01"), {"content": None}, {}]
    assert [n["title"] for n in market.parse_news(items)] == ["New", "Old"]
    assert market.escape_markdown("[x](y) $1") == "\\[x\\]\\(y\\) \\$1"


def test_parse_fred():
    series = rates.parse_fred("observation_date,DGS10\n2026-11-25,4.85\n2026-11-26,\n2026-11-27,.\n")
    assert series.tolist() == [4.85]
    with pytest.raises(ValueError):
        rates.parse_fred("<html>,x\n1,2\n")
