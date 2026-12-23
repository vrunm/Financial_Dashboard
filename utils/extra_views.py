"""Streamlit pages for options, the screener, macro data and calendars, other asset classes and portfolio tools."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from utils import market, options, portfolio_tools, prices, rates, risk, screener, universe
from utils.config import (
    COMMODITIES,
    COMPANIES,
    CRYPTO,
    CRYPTO_INDICES,
    FX_PAIRS,
    INDICES,
    MACRO_SERIES,
    STRESS_WINDOWS,
    TICKERS,
)
from utils.data import load_data
from utils.market_views import BENCHMARK, BENCHMARK_NAME, PERIODS, line_chart, percent, series_frame, try_fetch
from utils.research_views import pick_any_company
from utils.theme import HIGHLIGHT, TEXT, change_color


def options_page():
    st.header("Options")
    picked = pick_any_company("opt_company")
    if picked is None:
        return
    _, ticker, _ = picked
    expiries = try_fetch("Option expiries", options.fetch_expiries, ticker)
    if expiries is None:
        return
    quote = prices.fetch_quotes((ticker,)).get(ticker)
    if quote is None:
        st.info("A current price is needed and Yahoo returned none.")
        return
    spot = quote[0]
    a, b = st.columns(2)
    expiry = a.selectbox("Expiry", expiries)
    rate = b.number_input("Risk-free rate %", 0.0, 20.0, 4.0, 0.25) / 100
    chain = try_fetch("The option chain", options.fetch_chain, ticker, expiry)
    if chain is None:
        return
    calls, puts = chain
    years = options.years_to(expiry)
    columns = st.columns(4)
    columns[0].metric("Spot", f"${spot:,.2f}")
    ratio = options.put_call_ratio(calls, puts)
    columns[1].metric("Put/call open interest", "N/A" if ratio is None else f"{ratio:.2f}")
    volume = options.put_call_ratio(calls, puts, "volume")
    columns[2].metric("Put/call volume", "N/A" if volume is None else f"{volume:.2f}")
    columns[3].metric("Days to expiry", int(years * 365))
    kind = st.radio("Show", ["Calls", "Puts"], horizontal=True)
    side = (calls if kind == "Calls" else puts).dropna(subset=["strike"])
    near = side[(side.strike > spot * 0.7) & (side.strike < spot * 1.3)]
    table = options.add_greeks(near, kind[:-1].lower(), spot, years, rate)
    cols = ["strike", "lastPrice", "bid", "ask", "volume", "openInterest", "Vol",
            "Delta", "Gamma", "Vega", "Theta", "Rho"]
    st.dataframe(table[[c for c in cols if c in table]].round(4), width="stretch", hide_index=True)
    smile = pd.concat([calls.assign(Side="Call"), puts.assign(Side="Put")])
    smile = smile[(smile.strike > spot * 0.7) & (smile.strike < spot * 1.3)
                  & (smile.impliedVolatility >= options.MIN_YAHOO_VOL)]
    st.altair_chart(alt.Chart(smile).mark_line(point=True).encode(
        x=alt.X("strike:Q", title="Strike", scale=alt.Scale(zero=False)),
        y=alt.Y("impliedVolatility:Q", title="Implied volatility", axis=alt.Axis(format="%")),
        color="Side:N", tooltip=["Side", "strike", alt.Tooltip("impliedVolatility:Q", format=".1%")]).properties(
        height=300), width="stretch")
    term = try_fetch("The volatility term structure", options.term_structure, ticker, spot, tuple(expiries), rate)
    if term:
        frame = pd.DataFrame(term, columns=["Expiry", "At-the-money implied volatility"]).set_index("Expiry")
        st.markdown("**Implied volatility by expiry**")
        st.line_chart(frame)
    st.caption("Yahoo Finance (unofficial, delayed). Vol is Yahoo's implied volatility, or one solved from the "
               "quoted price when Yahoo's looks stale. Greeks are Black-Scholes values with no dividends. Vega is "
               "per volatility point, theta per day, rho per rate point. "
               "Options carry risk of losing the whole premium.")


def screener_page():
    st.header("Screener")
    df = load_data()
    entries = dict(TICKERS)
    extra = st.text_input("Add tickers (comma separated)", placeholder="NVDA, JNJ")
    if extra.strip():
        universe_table = try_fetch("The SEC ticker list", universe.fetch_universe)
        if universe_table is not None:
            found, missing = universe.find_tickers(universe_table, extra)
            if missing:
                st.warning("Not found: " + ", ".join(missing))
            ten = [(name, ticker, COMPANIES[name]) for name, ticker in TICKERS.items()]
            entries = {name: ticker for name, ticker, _ in universe.unique_companies(ten + found)}
    with st.spinner("Loading companies (the first run is slow)"):
        table, failed = screener.build_table(entries, df)
    if failed:
        st.warning("Unavailable right now: " + ", ".join(failed))
    if table.empty:
        return
    rules = []
    with st.expander("Filters", expanded=True):
        columns = st.columns(3)
        for i, column in enumerate(screener.COLUMNS):
            values = table[column].dropna()
            if values.empty:
                continue
            low, high = columns[i % 3].slider(column, float(values.min()), float(values.max()),
                                              (float(values.min()), float(values.max())), key=f"screen_{column}")
            if low > values.min() or high < values.max():
                rules.append((column, low, high))
    shown = screener.apply_filters(table, rules)
    st.write(f"{len(shown)} of {len(table)} companies match.")
    st.dataframe(shown.sort_values("Market cap ($B)", ascending=False).round(2), width="stretch")
    st.download_button("Download results (CSV)", shown.to_csv(), file_name="screen.csv")
    st.caption("Latest twelve reported months against today's market cap. A filter on a column hides companies "
               "with no value there. Sentiment exists only for companies in this dashboard's filing data.")


def macro_page():
    st.header("Macro and calendars")
    view = st.radio("View", ["Economy", "Earnings and dividend calendar"], horizontal=True)
    if view == "Earnings and dividend calendar":
        calendar_view()
        return
    period = st.radio("Period", list(PERIODS), horizontal=True, index=2, key="macro_period")
    chosen = st.multiselect("Series", list(MACRO_SERIES), default=list(MACRO_SERIES)[:3])
    for name in chosen:
        series_id, how = MACRO_SERIES[name]
        frame = series_frame({name: series_id})
        if frame.empty:
            continue
        series = rates.transform(frame[name].dropna(), how)
        columns = st.columns([1, 3])
        columns[0].metric(name, f"{series.iloc[-1]:,.2f}", help=f"As of {series.index[-1]:%d %b %Y}")
        columns[1].altair_chart(line_chart(prices.window(series.to_frame(name), PERIODS[period]), name, 220),
                                width="stretch")
    st.caption("Source: FRED, Federal Reserve Bank of St. Louis. Monthly series are published with a delay. An "
               "economic release calendar is not included because no free source offers one without a key.")


def calendar_view():
    rows = []
    for company, ticker in TICKERS.items():
        try:
            rows.append({"Company": company, "Ticker": ticker, **market.fetch_calendar(ticker)})
        except Exception:  # one company failing must not hide the others
            rows.append({"Company": company, "Ticker": ticker})
    frame = pd.DataFrame(rows)
    for column in frame.columns[2:]:
        frame[column] = pd.to_datetime(frame[column], errors="coerce")
    sort_by = "Next earnings" if "Next earnings" in frame else "Ticker"
    st.dataframe(frame.sort_values(sort_by), width="stretch", hide_index=True)
    st.caption("Yahoo Finance (unofficial). Dates can move; a blank means Yahoo has none.")


def index_board():
    """Latest level and daily move of every index, whatever is picked below."""
    for column, (name, ticker) in zip(st.columns(len(INDICES)), INDICES.items()):
        try:  # one at a time, so one index failing does not hide the others
            values = prices.fetch_history((ticker,))[0][ticker].dropna()
        except Exception:  # yfinance raises many error types
            values = pd.Series(dtype=float)
        if len(values) < 2:
            column.metric(name, "N/A")
            continue
        change = round((values.iloc[-1] / values.iloc[-2] - 1) * 100, 2) + 0.0  # + 0.0 avoids "-0.00%"
        column.metric(name, f"{values.iloc[-1]:,.2f}", f"{change:+.2f}%", delta_color="normal" if change else "off",
                      help=f"As of {values.index[-1]:%d %b %Y}")
    st.caption("Change against the previous close; the latest day may be unfinished. Green is up and red is down "
               "for every market, including KOSPI, where Korean screens usually show up in red and down in blue.")


def crypto_index_board():
    """Latest level and daily move of the Bitcoin and XRP indices."""
    for column, (name, ticker) in zip(st.columns(len(CRYPTO_INDICES)), CRYPTO_INDICES.items()):
        try:
            level, change = prices.fetch_index_quote(ticker)
        except Exception:  # yfinance raises many error types
            column.metric(name, "N/A")
            continue
        delta = None if change is None else f"{round(change, 2) + 0.0:+.2f}%"
        column.metric(name, f"{level:,.4f}" if level < 10 else f"{level:,.2f}", delta)
    st.caption("Index levels in US dollars or points, with the change against the previous close. "
               "Yahoo has no history for these, so they are not in the chart below.")


def assets_page():
    st.header("Indices, currencies, commodities and crypto")
    groups = {"Stock indices": INDICES, "Currencies": FX_PAIRS, "Commodities": COMMODITIES, "Crypto": CRYPTO}
    group = st.radio("Group", list(groups), horizontal=True)
    mapping = groups[group]
    if group == "Stock indices":
        index_board()
    elif group == "Crypto":
        crypto_index_board()
    picked = st.multiselect("Series", list(mapping), default=list(mapping)[:3])
    period = st.radio("Period", list(PERIODS), horizontal=True, index=1, key="assets_period")
    if not picked:
        return
    names = {mapping[n]: n for n in picked}
    history = try_fetch("Price history", prices.fetch_history, tuple(names))
    if history is None:
        return
    close = history[0][list(names)].rename(columns=names)
    windowed = prices.window(close, PERIODS[period])
    summary = pd.DataFrame({"Last": windowed.ffill().iloc[-1],
                            "Change over period %": (windowed.ffill().iloc[-1] / windowed.bfill().iloc[0] - 1) * 100})
    change = "Change over period %"
    st.dataframe(summary.style.format({"Last": "{:,.4f}", change: "{:+.2f}"}, na_rep="N/A")
                 .apply(lambda column: column.map(change_color), subset=[change]), width="stretch")
    shown = prices.rebase(windowed) if len(names) > 1 else windowed
    st.altair_chart(line_chart(shown, "Rebased to 100" if len(names) > 1 else "Price"), width="stretch")
    st.caption("Yahoo Finance (unofficial). Futures prices are for the front contract and jump when it rolls. "
               "Currency quotes are as Yahoo lists them, for example USD/JPY is yen per dollar. "
               "Index levels are points; the DAX counts reinvested dividends, the others do not.")


def portfolio_lab_page():
    st.header("Portfolio lab")
    upload = st.file_uploader("Holdings (CSV with a ticker column and a weight, value or shares column)",
                              type=["csv"])
    weights, shares = None, None
    if upload:
        try:
            weights, shares = portfolio_tools.parse_holdings(upload.getvalue().decode("utf-8", "replace"))
        except ValueError as err:
            st.error(str(err))
            return
    else:
        picked = st.multiselect("Or pick holdings", list(TICKERS),
                                default=["Pfizer", "Microsoft Corporation", "Costco"])
        if not picked:
            return
        weights = {TICKERS[c]: 1 / len(picked) for c in picked}
    tickers = tuple(weights or shares)
    history = try_fetch("Price history", prices.fetch_history, tickers + (BENCHMARK,))
    if history is None:
        return
    close = history[0]
    if shares:
        weights = portfolio_tools.weights_from_shares(shares, close[list(tickers)].ffill().iloc[-1])
    weights = risk.normalize_weights(weights)
    st.dataframe(pd.Series(weights, name="Weight").map(percent).to_frame(), width="stretch")
    years = PERIODS[st.radio("History used", ["3 years", "5 years", "10 years"], horizontal=True, index=1)]
    returns = risk.daily_returns(prices.window(close[list(weights) + [BENCHMARK]], years))
    tabs = st.tabs(["Factor exposure", "Stress tests", "Efficient frontier"])
    with tabs[0]:
        factor_tab(returns, weights)
    with tabs[1]:
        stress_tab(close, returns, weights)
    with tabs[2]:
        frontier_tab(returns, weights)


def factor_tab(returns, weights):
    factors = try_fetch("Fama-French factor data", portfolio_tools.fetch_factors)
    if factors is None:
        return
    try:
        table, fit = portfolio_tools.factor_exposure(risk.portfolio_returns(returns, weights), factors)
    except ValueError as err:
        st.info(str(err))
        return
    a, b, c = st.columns(3)
    a.metric("Alpha (annualized)", percent(fit["alpha"]))
    b.metric("R-squared", f"{fit['r_squared']:.2f}")
    c.metric("Days used", fit["days"], help=f"{fit['start']:%d %b %Y} to {fit['end']:%d %b %Y}")
    st.dataframe(table.round(2), width="stretch")
    st.caption("Daily excess returns regressed on the five Fama-French factors (market, size, value, profitability, "
               "investment) from Kenneth French's data library, which lags by a few months. Beta shows tilt: for "
               "example a positive HML beta leans toward value stocks. A t-stat beyond about 2 is unlikely to be "
               "chance.")


def stress_tab(close, returns, weights):
    rows = []
    for name, (start, end) in STRESS_WINDOWS.items():
        result = portfolio_tools.stress_window(close, weights, start, end)
        benchmark = portfolio_tools.stress_window(close, {BENCHMARK: 1.0}, start, end)
        rows.append({"Scenario": name, "Portfolio": None if result is None else result[0],
                     "Holdings covered": None if result is None else result[1],
                     BENCHMARK_NAME: None if benchmark is None else benchmark[0]})
    table = pd.DataFrame(rows).set_index("Scenario")
    st.dataframe(table.apply(lambda c: c.map(percent)), width="stretch")
    portfolio = risk.portfolio_returns(returns, weights)
    beta = risk.risk_summary(portfolio, returns[BENCHMARK])["Beta"]
    if beta is not None:
        shocks = pd.DataFrame({"Market move": [-0.10, -0.20, -0.30]})
        shocks["Estimated portfolio move"] = [portfolio_tools.market_shock(beta, s) for s in shocks["Market move"]]
        st.markdown(f"**Market shock using beta {beta:.2f}**")
        st.dataframe(shocks.apply(lambda c: c.map(percent)), width="stretch", hide_index=True)
    st.caption("Historical scenarios use today's weights on past prices, with holdings that did not exist then "
               "left out and the rest rescaled (see Holdings covered). Shocks assume beta stays constant. Real "
               "losses can be larger.")


def frontier_tab(returns, weights):
    names = [t for t in weights if t in returns]
    if len(names) < 2:
        st.info("The frontier needs at least two holdings.")
        return
    risk_free = st.number_input("Risk-free rate %", 0.0, 20.0, 4.0, 0.25, key="frontier_rf") / 100
    cloud, best, lowest = portfolio_tools.frontier(returns[names], risk_free=risk_free)
    mine = risk.portfolio_returns(returns, {t: weights[t] for t in names})
    current = pd.DataFrame({"Return": [mine.mean() * risk.TRADING_DAYS],
                            "Volatility": [mine.std() * np.sqrt(risk.TRADING_DAYS)], "Label": ["Your weights"]})
    marks = pd.concat([cloud.loc[[best]].assign(Label="Highest Sharpe"), cloud.loc[[lowest]].assign(
        Label="Lowest volatility"), current])
    base = alt.Chart(cloud.sample(min(len(cloud), 2000), random_state=0)).mark_circle(size=12, opacity=0.4).encode(
        x=alt.X("Volatility:Q", axis=alt.Axis(format="%")), y=alt.Y("Return:Q", axis=alt.Axis(format="%")),
        color=alt.Color("Sharpe:Q", legend=alt.Legend(title="Sharpe")))
    points = alt.Chart(marks).mark_point(
        size=160, filled=True, opacity=1, stroke=TEXT, strokeWidth=1.5).encode(
        x="Volatility:Q", y="Return:Q",
        fill=alt.Fill("Label:N", title=None, scale=alt.Scale(domain=list(marks.Label),
                                                            range=[HIGHLIGHT, "#FFFFFF", TEXT])),
        shape=alt.Shape("Label:N", title=None),
        tooltip=["Label", alt.Tooltip("Return:Q", format=".1%"),
                                               alt.Tooltip("Volatility:Q", format=".1%")])
    st.altair_chart((base + points).properties(height=360), width="stretch")
    best_weights = pd.DataFrame({"Highest Sharpe": cloud.loc[best, names],
                                 "Lowest volatility": cloud.loc[lowest, names],
                                 "Your weights": pd.Series({t: weights[t] for t in names})})
    st.dataframe(best_weights.apply(lambda c: c.map(percent)), width="stretch")
    st.caption("5,000 random long-only portfolios, not an exact optimization. Expected returns come from the past "
               "mean, which is a weak guide to the future, so the best-Sharpe weights often just favor past winners.")
