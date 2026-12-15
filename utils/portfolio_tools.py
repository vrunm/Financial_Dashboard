"""Holdings upload, factor exposure, stress tests and the efficient frontier. No Streamlit calls except caching."""
import io
import zipfile

import numpy as np
import pandas as pd
import requests
import streamlit as st

from utils.risk import TRADING_DAYS

FACTOR_URL = ("https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/"
              "F-F_Research_Data_5_Factors_2x3_daily_CSV.zip")
FACTORS = ["Mkt-RF", "SMB", "HML", "RMW", "CMA"]


def parse_holdings(text):
    """CSV text with a 'ticker' column and one of 'weight', 'value' or 'shares' -> (weights or None, shares).

    Weights are scaled to add up to 1. When only shares are given, `weights` is None and the share counts are
    returned, to be priced by the caller.
    """
    frame = pd.read_csv(io.StringIO(text))
    frame.columns = [str(c).strip().lower() for c in frame.columns]
    if "ticker" not in frame:
        raise ValueError("The file needs a 'ticker' column.")
    frame["ticker"] = frame["ticker"].astype(str).str.strip().str.upper()
    if frame["ticker"].duplicated().any():
        raise ValueError("Each ticker may appear only once.")
    for column in ("weight", "value"):
        if column in frame:
            amounts = pd.to_numeric(frame[column], errors="coerce")
            if amounts.isna().any() or (amounts < 0).any() or amounts.sum() <= 0:
                raise ValueError(f"The '{column}' column must hold positive numbers.")
            return (amounts / amounts.sum()).set_axis(frame["ticker"]).to_dict(), None
    if "shares" in frame:
        shares = pd.to_numeric(frame["shares"], errors="coerce")
        if shares.isna().any() or (shares <= 0).any():
            raise ValueError("The 'shares' column must hold positive numbers.")
        return None, shares.set_axis(frame["ticker"]).to_dict()
    raise ValueError("The file needs a 'weight', 'value' or 'shares' column.")


def weights_from_shares(shares, last_prices):
    values = {t: n * last_prices[t] for t, n in shares.items()}
    total = sum(values.values())
    return {t: v / total for t, v in values.items()}


def parse_factors(text):
    """Ken French daily factor file text -> frame of decimal daily returns indexed by date, with RF."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip().startswith("Mkt-RF") or ",Mkt-RF" in line)
    rows = []
    for line in lines[start + 1:]:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 7 or not parts[0].isdigit():
            break
        rows.append(parts[:7])
    frame = pd.DataFrame(rows, columns=["Date"] + FACTORS + ["RF"])
    frame.index = pd.to_datetime(frame.pop("Date"), format="%Y%m%d")
    return frame.astype(float) / 100


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def fetch_factors():
    resp = requests.get(FACTOR_URL, timeout=60)
    resp.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(resp.content)) as archive:
        return parse_factors(archive.read(archive.namelist()[0]).decode("latin-1"))


def factor_exposure(returns, factors):
    """Regress daily excess portfolio returns on the five Fama-French factors over the shared dates.

    Returns a frame with Beta and t-stat per factor, and alpha (annualized), R-squared and the day count.
    """
    data = pd.concat([returns.rename("r"), factors], axis=1, join="inner").dropna()
    if len(data) < 60:
        raise ValueError("At least 60 days that overlap with the factor data are needed.")
    y = (data["r"] - data["RF"]).to_numpy()
    x = np.column_stack([np.ones(len(data)), data[FACTORS].to_numpy()])
    coefficients, *_ = np.linalg.lstsq(x, y, rcond=None)
    residuals = y - x @ coefficients
    dof = len(y) - x.shape[1]
    variance = residuals @ residuals / dof
    errors = np.sqrt(np.diag(variance * np.linalg.inv(x.T @ x)))
    total = ((y - y.mean()) ** 2).sum()
    table = pd.DataFrame({"Beta": coefficients[1:], "t-stat": coefficients[1:] / errors[1:]}, index=FACTORS)
    r_squared = float(1 - residuals @ residuals / total)
    return table, {"alpha": float(coefficients[0] * TRADING_DAYS), "r_squared": r_squared,
                   "days": len(y), "start": data.index[0], "end": data.index[-1]}


def stress_window(close, weights, start, end):
    """Return of the weighted holdings between the closes on `start` and `end`, using only holdings that have a
    price on both dates. Returns (return, covered weight) or None when no holding has both prices."""
    a, b = close.loc[:start].dropna(how="all"), close.loc[:end].dropna(how="all")
    if a.empty or b.empty:
        return None
    first, last = a.iloc[-1], b.iloc[-1]
    usable = [t for t in weights if pd.notna(first.get(t)) and pd.notna(last.get(t))]
    if not usable:
        return None
    covered = sum(weights[t] for t in usable)
    value = sum(weights[t] / covered * (last[t] / first[t] - 1) for t in usable)
    return float(value), float(covered)


def market_shock(beta, shock):
    """Estimated portfolio move for a market move of `shock` (fractions), assuming the beta holds."""
    return beta * shock


def frontier(returns, samples=5000, risk_free=0.0, seed=0):
    """Random long-only portfolios plus the lowest-volatility and highest-Sharpe ones among them.

    Returns (cloud frame with Return, Volatility, Sharpe and one weight column per holding, row index of the
    highest Sharpe ratio, row index of the lowest volatility).
    A sampled frontier approximates the true one; it does not solve the optimization exactly.
    """
    names = list(returns.columns)
    mean = returns.mean().to_numpy() * TRADING_DAYS
    covariance = returns.cov().to_numpy() * TRADING_DAYS
    weights = np.random.default_rng(seed).dirichlet(np.ones(len(names)), size=samples)
    expected = weights @ mean
    volatility = np.sqrt(np.einsum("ij,jk,ik->i", weights, covariance, weights))
    sharpe = (expected - risk_free) / volatility
    cloud = pd.DataFrame({"Return": expected, "Volatility": volatility, "Sharpe": sharpe})
    cloud[names] = weights
    return cloud, int(np.argmax(sharpe)), int(np.argmin(volatility))
