"""Replay monthly stock-picking rules over past daily prices. Pure pandas and numpy, no Streamlit.

Each rule scores every stock at a month-end close using only prices up to that close. The best `top` stocks are
bought in equal amounts at the next day's close and left to drift until the next month.
"""
import numpy as np
import pandas as pd

# Seasonality needs this many earlier years of the same calendar month.
MIN_SEASONS = 3


def month_ends(close):
    """The last trading day of each month, with its prices."""
    return close.groupby(close.index.to_period("M")).tail(1)


def momentum(monthly):
    """Return over the past twelve months, leaving out the latest month because it tends to reverse."""
    return monthly.shift(1) / monthly.shift(12) - 1


def mean_reversion(monthly):
    """The biggest losers of the latest month score highest."""
    return -(monthly / monthly.shift(1) - 1)


def seasonality(monthly):
    """Average return in the coming calendar month, over earlier years only."""
    returns = monthly / monthly.shift(1) - 1
    months = monthly.index.month
    scores = pd.DataFrame(np.nan, index=monthly.index, columns=monthly.columns)
    for i, date in enumerate(monthly.index):
        past = returns.iloc[: i + 1][months[: i + 1] == date.month % 12 + 1]
        scores.iloc[i] = past.mean().where(past.count() >= MIN_SEASONS)
    return scores


def equal_weight(monthly):
    """Every stock scores the same, so all are held."""
    return monthly * 0


STRATEGIES = {"Momentum": momentum, "Mean reversion": mean_reversion, "Seasonality": seasonality}


def _rebalances(close, scores, top, start):
    """{trading day number: (picked columns, columns the rule could score)} for each rebalance."""
    dates = close.index
    signals = scores if start is None else scores[scores.index >= start]
    out = {}
    for date, row in signals.iterrows():
        i = dates.get_loc(date) + 1
        if i < len(dates):
            eligible = row[close.loc[date].notna()].dropna()
            picks = eligible.sort_values(ascending=False, kind="stable").head(top)
            out[i] = (close.columns.get_indexer(picks.index), close.columns.get_indexer(eligible.index))
    if not out:
        raise ValueError("Not enough price history for this period.")
    return out


def run(close, scores, top, cost_bps=10.0, start=None):
    """Simulate holding the `top` highest scores, rebalanced monthly.

    `scores` has one row per signal date. `cost_bps` is charged on every amount bought or sold, the first
    purchase included. Uninvested money earns nothing. Returns {"returns": daily returns from the first trade,
    "turnover": one-way share of the portfolio replaced per year, "holdings": the latest picks,
    "since": the day they were bought}.
    """
    dates = close.index
    trades = {i: picks for i, (picks, _) in _rebalances(close, scores, top, start).items()}
    daily = close.ffill().pct_change(fill_method=None).fillna(0).to_numpy()
    held = np.zeros(close.shape[1])
    cash, equity, traded_total = 1.0, 1.0, 0.0
    first = min(trades)
    values, picks = [], []
    for i in range(first, len(dates)):
        held = held * (1 + daily[i])
        before = held.sum() + cash
        after = before
        if i in trades:
            chosen = trades[i]
            weights = np.zeros_like(held)
            if len(chosen):
                weights[chosen] = 1 / len(chosen)
            traded = np.abs(weights * before - held).sum()
            after = before - traded * cost_bps / 10_000
            held = weights * after
            cash = after - held.sum()
            if i != first:
                traded_total += traded / before
            picks, since = list(close.columns[chosen]), dates[i]
        values.append(after / equity - 1)
        equity = after
    years = max(len(values) / 252, 1 / 12)
    return {"returns": pd.Series(values, index=dates[first:]), "turnover": traded_total / 2 / years,
            "holdings": picks, "since": since}


def luck_test(close, scores, top, start=None, trials=1000, seed=0):
    """Compare a rule with random picking, before trading costs.

    Each trial holds as many stocks as the rule does, over the same months, drawn at random from the stocks the
    rule could score that month. Costs are left out because random picks trade far more than most rules, which
    would flatter the rule. Returns {"rule": annualized return, "random": one annualized return per trial,
    "beaten": share of trials the rule did better than, counting a tie as half}.
    """
    trades = _rebalances(close, scores, top, start)
    prices = close.ffill().to_numpy()
    days = list(trades)
    rng = np.random.default_rng(seed)
    rule, random = 1.0, np.ones(trials)
    for first, last in zip(days, days[1:] + [len(prices) - 1]):
        picks, eligible = trades[first]
        if not len(picks):
            continue  # in cash, for the rule and the random picks alike
        growth = prices[last] / prices[first]
        rule *= growth[picks].mean()
        drawn = rng.random((trials, len(eligible))).argsort(axis=1)[:, : len(picks)]
        random *= growth[eligible][drawn].mean(axis=1)
    years = max((len(prices) - days[0]) / 252, 1 / 12)
    rule, random = rule ** (1 / years) - 1, random ** (1 / years) - 1
    tied = np.isclose(random, rule)
    return {"rule": float(rule), "random": random, "beaten": float(((random < rule) & ~tied).mean() + tied.mean() / 2)}
