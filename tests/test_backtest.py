import numpy as np
import pandas as pd
import pytest

from utils import backtest, risk


def prices(**columns):
    n = len(next(iter(columns.values())))
    return pd.DataFrame(columns, index=pd.bdate_range("2025-01-01", periods=n), dtype=float)


def test_one_stock_without_costs_is_buy_and_hold_from_the_day_after_the_signal():
    close = prices(A=np.linspace(100, 200, 80))
    monthly = backtest.month_ends(close)
    out = backtest.run(close, backtest.equal_weight(monthly), 1, cost_bps=0)
    bought = close.index.get_loc(monthly.index[0]) + 1
    assert out["returns"].index[0] == close.index[bought]
    assert np.prod(1 + out["returns"]) == pytest.approx(200 / close.A.iloc[bought])
    assert out["turnover"] == pytest.approx(0)


def test_weights_drift_and_costs_fall_on_the_amount_traded():
    close = prices(A=[10, 10, 20, 20], B=[10, 10, 10, 10])
    scores = pd.DataFrame(0.0, index=close.index[[0, 2]], columns=close.columns)
    out = backtest.run(close, scores, 2, cost_bps=100)
    # Buy 50/50 (1% of 1.0), A doubles, then trade back to 50/50.
    first = 0.99
    drifted = np.array([first / 2 * 2, first / 2])
    traded = np.abs(drifted.sum() / 2 - drifted).sum()
    assert np.prod(1 + out["returns"]) == pytest.approx(drifted.sum() - traded * 0.01)
    # One sixth of the portfolio replaced, over the one-month floor on the length of a test.
    assert out["turnover"] == pytest.approx(2.0)


def test_later_prices_never_change_earlier_results():
    rng = np.random.default_rng(0)
    close = prices(**{n: 100 * np.cumprod(1 + rng.normal(0, 0.02, 1300)) for n in "ABCDE"})
    changed = close.copy()
    cut = 1100
    changed.iloc[cut:] = changed.iloc[cut:] * rng.uniform(0.2, 5, changed.iloc[cut:].shape)
    for rule in backtest.STRATEGIES.values():
        a, b = (backtest.run(c, rule(backtest.month_ends(c)), 2)["returns"] for c in (close, changed))
        pd.testing.assert_series_equal(a[a.index < close.index[cut]], b[b.index < close.index[cut]])


def test_rules_pick_the_expected_stock():
    months = pd.date_range("2024-01-31", periods=14, freq="30D")
    monthly = pd.DataFrame({"Up": np.linspace(10, 30, 14), "Down": np.linspace(30, 10, 14)}, index=months)
    assert backtest.momentum(monthly).iloc[-1].idxmax() == "Up"
    assert backtest.mean_reversion(monthly).iloc[-1].idxmax() == "Down"


def test_seasonality_waits_for_enough_earlier_years():
    close = prices(A=np.linspace(100, 300, 1300))
    scores = backtest.seasonality(backtest.month_ends(close))
    assert scores.A.iloc[:24].isna().all() and scores.A.iloc[-1] > 0


def test_sortino_and_hit_rate():
    returns = pd.Series([0.02, -0.01] * 20, index=pd.bdate_range("2025-01-01", periods=40))
    out = risk.risk_summary(returns, returns)
    assert out["Sortino ratio"] == pytest.approx(0.005 * 252 / np.sqrt(0.0001 / 2 * 252))
    assert out["Hit rate (months up)"] == 1.0


def trending(n=600):
    """Five stocks with steady, different growth rates."""
    days = np.arange(n)
    return prices(**{name: 100 * np.exp(rate * days) for name, rate in zip("ABCDE", (0.002, 0.001, 0, -0.001, -0.002))})


def test_luck_test_figure_matches_the_backtest_without_costs():
    rng = np.random.default_rng(1)
    close = prices(**{n: 100 * np.cumprod(1 + rng.normal(0, 0.02, 600)) for n in "ABCDE"})
    scores = backtest.momentum(backtest.month_ends(close))
    out = backtest.run(close, scores, 2, cost_bps=0)
    total = np.prod(1 + out["returns"])
    assert backtest.luck_test(close, scores, 2)["rule"] == pytest.approx(total ** (252 / len(out["returns"])) - 1)


def test_luck_test_rates_a_rule_that_keeps_finding_the_best_stock():
    close = trending()
    scores = backtest.momentum(backtest.month_ends(close))
    assert backtest.luck_test(close, scores, 1)["beaten"] > 0.99


def test_luck_test_draws_only_stocks_the_rule_could_score():
    close = trending()
    scores = backtest.equal_weight(backtest.month_ends(close))
    scores["A"] = np.nan  # the best stock is out of bounds for the rule and for the random picks
    out = backtest.luck_test(close, scores, 4)
    np.testing.assert_allclose(out["random"], out["rule"])
    assert out["beaten"] == 0.5
