"""Streamlit page for backtesting monthly stock-picking rules."""
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st

from utils import backtest, prices, risk, world
from utils.config import TICKERS
from utils.market import escape_markdown
from utils.market_views import MEASURES, line_chart, percent, try_fetch

# List name -> (symbols, main quote currency, index symbol, index name)
UNIVERSES = {
    "US (the ten companies, plus any you add)": (TICKERS, "USD", "^SP500TR", "S&P 500 with dividends"),
    "DAX": (world.DAX, "EUR", "^GDAXI", "DAX"),
    "FTSE 100": (world.FTSE_100, "pence", "^FTSE", "FTSE 100 (no dividends)"),
    "Straits Times": (world.STI, "SGD", "^STI", "Straits Times (no dividends)"),
    "KOSPI 200": (world.KOSPI_200, "KRW", "^KS11", "KOSPI (no dividends)"),
}
RULES = {"Momentum": "Buys the stocks that rose most over the past twelve months, leaving out the latest month.",
         "Mean reversion": "Buys the stocks that fell most last month.",
         "Seasonality": "Buys the stocks with the best average return in the coming calendar month, in earlier years."}
HOW_IT_WORKS = """A **backtest** replays a trading rule over past prices to show what would have happened if you had
followed it. Here, once a month, the rule picks some stocks from the list, buys them in equal amounts, and holds
them until the next month.

Compare the result with two things:
- **Equal weight, same list:** holding every stock in the list. If the rule does not beat this, picking added nothing.
- **The index:** the market as a whole.

A good past result does not mean the rule will work in future."""
# Extra history before the test, mostly so seasonality has earlier years to learn from.
WARMUP_YEARS = 10


def members(name, extra):
    """(symbols, names or typed symbols left out because they are quoted in another currency)."""
    listed, main, _, _ = UNIVERSES[name]
    symbols = [t for t in listed.values() if main == "USD" or world.currency(t) == main]
    other = [n for n, t in listed.items() if t not in symbols]
    if main == "USD":
        added = [t.strip().upper() for t in extra.replace("\n", ",").split(",") if t.strip()]
        for ticker in dict.fromkeys(added):
            if world.currency(ticker) != "USD":
                other.append(ticker)
            elif ticker not in symbols:
                symbols.append(ticker)
    return symbols, other


def backtest_page():
    st.header("Strategy lab")
    st.caption("Replays a monthly rule over past prices. This shows what would have happened, not what will.")
    with st.expander("What is this and how do I read it?"):
        st.markdown(HOW_IT_WORKS)
    name = st.selectbox("Stocks", list(UNIVERSES))
    extra = st.text_input("Add US tickers (comma separated)") if UNIVERSES[name][1] == "USD" else ""
    symbols, other = members(name, extra)
    rule = st.radio("Rule", list(backtest.STRATEGIES), horizontal=True)
    st.caption(RULES[rule])
    a, b, c, d = st.columns(4)
    years = a.selectbox("Years tested", [3, 5, 10], index=1)
    top = b.number_input("Stocks held", 1, max(len(symbols) - 1, 1), min(max(len(symbols) // 5, 3), len(symbols) - 1))
    cost = c.number_input("Trading cost (basis points)", 0.0, 200.0, 10.0, 5.0,
                          help="Charged on each purchase and sale. 10 basis points is 0.1%.")
    risk_free = d.number_input("Risk-free rate %", 0.0, 20.0, 4.0, 0.25)
    settings = (name, tuple(symbols), rule, years, int(top), cost, risk_free)
    if st.button("Run backtest", type="primary"):
        st.session_state["backtest"] = settings
    if st.session_state.get("backtest") != settings:
        st.info("Choose the settings and press Run backtest.")
        return
    show_results(name, symbols, other, rule, years, int(top), cost, risk_free / 100)


def show_luck(rule, luck):
    st.subheader("Random-portfolio test")
    left, middle, right = st.columns(3)
    left.metric(f"{rule}, a year before costs", percent(luck["rule"]))
    middle.metric("Typical random pick", percent(float(np.median(luck["random"]))))
    right.metric("Random picks beaten", f"{luck['beaten']:.0%}")
    verdict = f"{1 - luck['beaten']:.1%} of random picks did as well or better (ties count as half)."
    if luck["beaten"] < 0.95:
        verdict += " That is short of the usual 95% bar, so luck is a reasonable explanation."
    st.write(verdict)
    data = pd.DataFrame({"Return": luck["random"] * 100})
    title = "Annualized return before costs, %"
    bars = alt.Chart(data).mark_bar().encode(
        x=alt.X("Return:Q", bin=alt.Bin(maxbins=40), title=title),
        y=alt.Y("count()", title="Random picks"))
    line = alt.Chart(pd.DataFrame({"Return": [luck["rule"] * 100]})).mark_rule(color="red", size=3).encode(
        x=alt.X("Return:Q", title=title))
    st.altair_chart((bars + line).properties(height=250), width="stretch")
    st.caption(f"{len(luck['random']):,} random portfolios, each holding as many stocks as the rule, over the same "
               "months, drawn from the stocks the rule could choose from. The red line is the rule. Trading costs are "
               "left out on both sides. This looks at return only, not risk, and does not correct for survivorship "
               "bias or for trying many settings.")


def show_results(name, symbols, other, rule, years, top, cost, risk_free):
    index_symbol, index_name = UNIVERSES[name][2:]
    since = (pd.Timestamp.today().normalize() - pd.DateOffset(years=years + WARMUP_YEARS)).date().isoformat()
    with st.spinner("Loading prices"):
        found = try_fetch("Price history", prices.fetch_closes, tuple(symbols), since)
        index = try_fetch("The index", prices.fetch_closes, (index_symbol,), since)
    if found is None or index is None:
        return
    close, missing = found
    index = index[0]
    if index.empty or close.shape[1] <= top:
        st.info("There is not enough price data to run this.")
        return
    # Some exchanges leave gaps; a few missing days keep the last price, a longer gap means no price.
    close = close.ffill(limit=5)
    start = close.index[-1] - pd.DateOffset(years=years)
    monthly = backtest.month_ends(close)
    try:
        scores = backtest.STRATEGIES[rule](monthly)
        result = backtest.run(close, scores, top, cost, start)
        luck = backtest.luck_test(close, scores, top, start)
        everything = backtest.run(close, backtest.equal_weight(monthly), close.shape[1], cost, start)
        first = result["returns"].index[0]
        level = index.iloc[:, 0].reindex(close.index.union(index.index)).ffill().reindex(result["returns"].index)
        if pd.isna(level.iloc[0]):  # a short index history would show as a flat, wrong comparison
            raise ValueError(f"The {index_name} has no price history for this period, so there is no comparison.")
        benchmark = level.pct_change(fill_method=None).fillna(0)
        series = {rule: result["returns"], "Equal weight, same list": everything["returns"].loc[first:],
                  index_name: benchmark}
        stats = {label: risk.risk_summary(r, benchmark, risk_free) for label, r in series.items()}
    except ValueError as err:
        st.info(str(err))
        return
    stats[rule]["Turnover per year"] = result["turnover"]
    stats["Equal weight, same list"]["Turnover per year"] = everything["turnover"]

    st.write(f"{first:%d %b %Y} to {close.index[-1]:%d %b %Y}, {close.shape[1]} stocks")
    rows = ["Total return", "Annualized return", "Annualized volatility", "Sharpe ratio", "Sortino ratio",
            "Max drawdown", "Hit rate (months up)", "Turnover per year", "Beta"]
    plain = ("Sharpe ratio", "Sortino ratio", "Beta")
    table = {label: [("N/A" if s.get(k) is None else f"{s[k]:.2f}") if k in plain else percent(s.get(k)) for k in rows]
             for label, s in stats.items()}
    st.dataframe(pd.DataFrame(table, index=rows), width="stretch")
    with st.expander("What these measures mean"):
        st.markdown(MEASURES + "\n- **Turnover per year:** how much of the portfolio is replaced each year. "
                    "More turnover means more trading cost.")
    growth = pd.DataFrame({label: (1 + r).cumprod() * 10_000 for label, r in series.items()})
    st.altair_chart(line_chart(growth, "Value of 10,000"), width="stretch")
    st.altair_chart(line_chart((growth / growth.cummax().clip(lower=10_000) - 1) * 100, "Fall from peak %", 220),
                    width="stretch")
    show_luck(rule, luck)
    names = {symbol: company for company, symbol in UNIVERSES[name][0].items()}
    st.write(f"Held since the rebalance on {result['since']:%d %b %Y}: "
             + escape_markdown(", ".join(names.get(t, t) for t in result["holdings"])))
    if missing:
        st.warning("No prices for: " + ", ".join(missing))
    if other:
        st.caption("Left out because they are not quoted in the list's currency: " + escape_markdown(", ".join(other)))
    st.caption("**Read before relying on this.** The list is today's members, so companies that failed or dropped "
               "out are missing and results look better than they would have been. Compare with the equal weight "
               "column, which shares that bias. Signals use one day's close and trade at the next. Costs are only "
               "the figure you set: no taxes, spreads or market impact, and cash earns nothing. Turnover is the "
               "share of the portfolio replaced per year. Trying many settings until one looks good mostly fits "
               "luck. Yahoo Finance prices are unofficial and can contain errors. This is not investment advice.")
