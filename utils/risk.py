"""Portfolio return and risk measures from daily adjusted prices. No Streamlit calls."""
import numpy as np
import pandas as pd

TRADING_DAYS = 252


def normalize_weights(weights):
    """Long-only weights scaled to sum to 1. Zero weights are dropped."""
    if any(w < 0 for w in weights.values()):
        raise ValueError("Weights cannot be negative.")
    total = sum(weights.values())
    if total <= 0:
        raise ValueError("Give at least one holding a weight above zero.")
    return {k: v / total for k, v in weights.items() if v > 0}


def daily_returns(prices):
    """Daily returns over the days on which every column has a price."""
    return prices.dropna().pct_change().dropna()


def portfolio_returns(returns, weights):
    """Constant weights, which means rebalancing every day."""
    w = pd.Series(weights)
    return returns[w.index] @ w


def max_drawdown(returns):
    wealth = pd.concat([pd.Series([1.0]), (1 + returns).cumprod()], ignore_index=True)
    return float((wealth / wealth.cummax() - 1).min())


def hit_rate(returns):
    """Share of months with a gain, leaving out months spent wholly in cash. None without dates."""
    if not isinstance(returns.index, pd.DatetimeIndex):
        return None
    monthly = (1 + returns).groupby(returns.index.to_period("M")).prod() - 1
    active = monthly[monthly != 0]
    return float((active > 0).mean()) if len(active) else None


def risk_summary(returns, benchmark, risk_free=0.0, confidence=0.95):
    """Fractions, not percent. VaR and expected shortfall are one-day historical losses as positive numbers."""
    if len(returns) < 20:
        raise ValueError("At least 20 days of returns are needed.")
    years = len(returns) / TRADING_DAYS
    total = float((1 + returns).prod() - 1)
    volatility = float(returns.std() * np.sqrt(TRADING_DAYS))
    excess = float(returns.mean() * TRADING_DAYS - risk_free)
    # Downside deviation: shortfalls below the risk-free rate, averaged over all days.
    shortfall = np.minimum(returns - risk_free / TRADING_DAYS, 0)
    downside = float(np.sqrt((shortfall ** 2).mean() * TRADING_DAYS))
    cutoff = float(returns.quantile(1 - confidence))
    variance = float(benchmark.var())
    return {
        "Total return": total,
        "Annualized return": (1 + total) ** (1 / years) - 1,
        "Annualized volatility": volatility,
        "Sharpe ratio": excess / volatility if volatility > 0 else None,
        "Sortino ratio": excess / downside if downside > 0 else None,
        "Hit rate (months up)": hit_rate(returns),
        "Beta": float(returns.cov(benchmark)) / variance if variance > 0 else None,
        "Max drawdown": max_drawdown(returns),
        "Value at risk": max(-cutoff, 0.0),
        "Expected shortfall": max(-float(returns[returns <= cutoff].mean()), 0.0),
    }
