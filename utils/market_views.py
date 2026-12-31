"""Streamlit pages for prices, financials, portfolio risk, news and rates."""
import altair as alt
import pandas as pd
import streamlit as st

from utils import export, fundamentals, market, prices, rates, risk, screener, universe
from utils.config import COMPANIES, INDICES, TICKERS
from utils.world import COMPANIES_ABROAD, currency

BENCHMARK = "^GSPC"
BENCHMARK_NAME = "S&P 500"
PERIODS = {"1 year": 1, "3 years": 3, "5 years": 5, "10 years": 10, "All": None}
RATIO_NUMBERS = ["Current ratio", "Debt / equity", "Interest coverage"]


MEASURES = """- **Total return:** the gain or loss over the whole period.
- **Annualized return:** the yearly rate that adds up to the total return.
- **Volatility:** how widely returns swing. Higher means a bumpier ride.
- **Sharpe ratio:** return above the risk-free rate for each unit of volatility. Higher is better.
- **Sortino ratio:** like Sharpe, but only counts the swings downward. Higher is better.
- **Max drawdown:** the biggest fall from a high point before recovering.
- **Hit rate:** the share of months that ended with a gain.
- **Beta:** how strongly it moves with the index. 1 means about as much as the index."""


def try_fetch(what, fetch, *args):
    """Run a fetch. On failure show why and return None, so the rest of the page still loads."""
    try:
        return fetch(*args)
    except Exception as err:  # network, rate limit or a changed response format
        hint = ""
        response = getattr(err, "response", None)
        if response is not None and response.status_code == 403 and "sec.gov" in str(response.url):
            hint = " The SEC may be refusing the generic client name; set SEC_USER_AGENT to your name and email."
        st.warning(f"{what} is unavailable right now ({type(err).__name__}). Try again later.{hint}")
        return None


def money(value):
    if value is None:
        return "N/A"
    sign, value = "-" if value < 0 else "", abs(value)
    return f"{sign}${value / 1e9:,.2f}B"


def number(value, suffix="x"):
    return "N/A" if value is None else f"{value:,.1f}{suffix}"


def percent(value):
    return "N/A" if value is None else f"{value:.1%}"


def line_chart(frame, y_title, height=380):
    """One line per column of a date-indexed frame."""
    data = frame.rename_axis("Date").reset_index().melt("Date", var_name="Series", value_name="Value").dropna()
    return (alt.Chart(data).mark_line()
            .encode(x=alt.X("Date:T", title=None), y=alt.Y("Value:Q", title=y_title, scale=alt.Scale(zero=False)),
                    color=alt.Color("Series:N", title=None),
                    tooltip=["Series", "Date:T", alt.Tooltip("Value:Q", format=",.2f")])
            .properties(height=height))


def pick_any_company(key):
    """A built-in company, or any US-listed company found by ticker or name. Returns (name, ticker, cik) or None."""
    names = list(TICKERS) + ["Other company..."]
    choice = st.selectbox("Company", names, key=key)
    if choice != "Other company...":
        return choice, TICKERS[choice], COMPANIES[choice]
    query = st.text_input("Ticker or company name", key=f"{key}_query")
    if not query.strip():
        return None
    table = try_fetch("The SEC ticker list", universe.fetch_universe)
    if table is None:
        return None
    found = universe.search(table, query)
    if found.empty:
        st.info("No US-listed company matched.")
        return None
    labels = [f"{r.ticker} - {r.title}" for r in found.itertuples()]
    row = found.iloc[labels.index(st.selectbox("Match", labels, key=f"{key}_match"))]
    return row.title, row.ticker, int(row.cik)


def pick_company(key):
    """(name, ticker) of a built-in company or any other US-listed company."""
    picked = pick_any_company(key)
    return (None, None) if picked is None else picked[:2]


def prices_page():
    st.header("Price history")
    picked = st.multiselect("Companies", list(TICKERS), default=["Pfizer"])
    abroad = st.multiselect("DAX, FTSE 100, Straits Times and KOSPI 200 companies", list(COMPANIES_ABROAD))
    other = st.text_input("Other tickers (comma separated)", placeholder="NVDA, JNJ")
    period = st.radio("Period", list(PERIODS), horizontal=True)
    benchmarks = st.multiselect("Compare with an index", list(INDICES))
    names = {TICKERS[c]: c for c in picked}
    names.update({COMPANIES_ABROAD[c]: c for c in abroad})
    names.update({t.strip().upper(): t.strip().upper() for t in other.split(",") if t.strip()})
    if not names:
        st.info("Pick at least one company.")
        return
    names.update({INDICES[i]: i for i in benchmarks})
    history = try_fetch("Price history", prices.fetch_history, tuple(names))
    if history is None:
        return
    close, volume = (frame[list(names)].rename(columns=names) for frame in history)
    years = PERIODS[period]
    if len(names) > 1:
        shown = prices.rebase(prices.window(close, years))
        if shown.empty:
            st.info("These series have no dates in common.")
            return
        st.altair_chart(line_chart(shown, "Rebased to 100"), width="stretch")
    else:
        ticker, name = next(iter(names.items()))
        unit = "points" if ticker in INDICES.values() else currency(ticker)
        lines = pd.DataFrame({name: close[name]}).dropna()
        for days in (50, 200):
            if st.checkbox(f"{days}-day moving average"):
                lines[f"{days}-day average"] = lines[name].rolling(days).mean()
        title = f"Adjusted price ({unit})" if unit else "Adjusted price"
        st.altair_chart(line_chart(prices.window(lines, years), title), width="stretch")
        # A fixed column name: Vega reads the dot in names like "Alphabet Inc." as nested data.
        traded = volume[[name]].rename(columns={name: "Volume"}).dropna()
        bars = prices.window(traded, years).rename_axis("Date").reset_index()
        st.altair_chart(alt.Chart(bars).mark_bar().encode(
            x=alt.X("Date:T", title=None), y=alt.Y("Volume:Q", title="Volume")).properties(height=120),
            width="stretch")
    st.caption("Yahoo Finance (unofficial). Prices are adjusted for splits and dividends, so older values differ "
               "from the prices quoted at the time. The last point may be an unfinished trading day. Each series is in "
               "its own currency (London shares mostly in pence) with no exchange rate conversion. The DAX counts "
               "reinvested dividends; the other indices do not. Some histories outside the US start late because "
               "Yahoo's older data has errors.")
    st.download_button("Download prices (CSV)", prices.window(close, years).to_csv(), file_name="prices.csv")


def show_statements(statements, note):
    for title, lines in fundamentals.STATEMENTS.items():
        st.subheader(title)
        table = statements.loc[lines]
        shown = pd.DataFrame(
            {end: [("N/A" if v is None else f"{v:,.2f}") if line == "Diluted EPS" else money(v)
                   for line, v in table[end].items()] for end in table.columns}, index=lines)
        st.dataframe(shown, width="stretch")
    st.caption(f"{note} Latest restated values are used. "
               "N/A means the figure was not found under the standard tags used here. Total debt is approximate "
               "and leaves out most leases, so it can be lower than other sources show. Check important figures "
               "against the filing.")
    st.download_button("Download statements (CSV)", statements.to_csv(), file_name="statements.csv")


def show_ratios(statements):
    table = fundamentals.ratios(statements)
    shown = pd.DataFrame(
        {end: [number(v) if name in RATIO_NUMBERS else percent(v) for name, v in table[end].items()]
         for end in table.columns}, index=table.index)
    st.dataframe(shown, width="stretch")
    chosen = st.multiselect("Chart ratios", fundamentals.PERCENT_RATIOS, default=["Net margin", "FCF margin"])
    if chosen:
        values = table.loc[chosen].T.astype(float) * 100
        values.index = pd.to_datetime(values.index)
        st.altair_chart(line_chart(values, "Percent", 300).mark_line(point=True), width="stretch")
    st.caption("Returns use year-end balances, not averages. Ratios over zero or negative equity are shown as N/A. "
               "These ratios mean different things in different industries.")


def show_valuation(company, ticker, statements, basis):
    quote = try_fetch("Market value", market.fetch_market_cap, ticker)
    if quote is None:
        return
    end = statements.columns[-1]
    latest = statements[end].to_dict()
    values = fundamentals.multiples(latest, quote["market_cap"])
    st.caption(f"Today's market value from Yahoo Finance against the {basis} {end}, from SEC filings.")
    columns = st.columns(4)
    columns[0].metric("Market cap", money(quote["market_cap"]))
    columns[1].metric("P/E (from filings)", number(values["P/E"]))
    columns[2].metric("P/E (Yahoo, trailing)", number(quote["trailing_pe"]))
    columns[3].metric("EV / EBITDA", number(values["EV / EBITDA"]))
    columns = st.columns(4)
    columns[0].metric("Price / sales", number(values["Price / sales"]))
    columns[1].metric("Price / book", number(values["Price / book"]))
    columns[2].metric("EV / sales", number(values["EV / sales"]))
    columns[3].metric("FCF yield", percent(values["FCF yield"]))

    st.subheader("Simple discounted cash flow")
    needed = {"free cash flow": latest["Free cash flow"], "total debt": latest["Total debt"], "cash": latest["Cash"]}
    missing = [name for name, value in needed.items() if value is None]
    if missing:
        st.info("A DCF is not available because these figures are missing: " + ", ".join(missing))
        return
    a, b, c, d = st.columns(4)
    growth = a.number_input("Yearly FCF growth %", -20.0, 40.0, 5.0, 0.5)
    discount = b.number_input("Discount rate %", 1.0, 30.0, 9.0, 0.5)
    terminal = c.number_input("Terminal growth %", -5.0, 8.0, 2.5, 0.25)
    years = d.number_input("Forecast years", 1, 15, 5)
    try:
        result = fundamentals.dcf(latest["Free cash flow"], growth / 100, discount / 100, terminal / 100,
                                  int(years), latest["Total debt"], latest["Cash"], quote["shares"])
    except ValueError as err:
        st.info(str(err))
        return
    left, right = st.columns(2)
    left.metric("DCF value per share", f"${result['per_share']:,.2f}",
                f"{result['per_share'] / quote['price'] - 1:+.1%} vs price")
    right.metric("Current price", f"${quote['price']:,.2f}")
    st.caption(f"Starts from {money(latest['Free cash flow'])} of free cash flow (operating cash flow minus capital "
               "expenditure). The result depends heavily on your assumptions. It is not a price target or "
               "investment advice. It is a poor fit for financial companies.")


PEER_LIMIT = 20


def peer_view(company, ticker, cik):
    """The selected company beside the ten and any tickers the user adds."""
    # Streamlit forgets a widget's value when its page is not shown, so the typed group is kept separately.
    if "peer_input" not in st.session_state:
        st.session_state["peer_input"] = st.session_state.get("peer_group", "")
    text = st.text_input("Add peers by ticker (comma separated)", key="peer_input", placeholder="NVDA, JNJ")
    st.session_state["peer_group"] = text
    include_ten = st.checkbox("Include the ten dashboard companies", value=company in COMPANIES,
                              key=f"peer_ten_{cik}")
    added = []
    if text.strip():
        listed = try_fetch("The SEC ticker list", universe.fetch_universe)
        if listed is not None:
            added, missing = universe.find_tickers(listed, text)
            if missing:
                st.warning("Not found: " + ", ".join(missing))
    ten = [(name, TICKERS[name], number) for name, number in COMPANIES.items()] if include_ten else []
    # Typed tickers come before the ten, so the limit never drops them first.
    group = universe.unique_companies([(company, ticker, cik), *added, *ten])
    if len(group) > PEER_LIMIT:
        st.warning(f"Only the first {PEER_LIMIT} companies are shown.")
    with st.spinner("Loading companies"):
        table = screener.peer_table(group[:PEER_LIMIT])
    st.dataframe(table, width="stretch")
    stats = screener.peer_stats(table)
    st.markdown("**Peer statistics**")
    st.dataframe(stats, width="stretch")
    st.caption("Across the companies shown, the selected one included. Missing and negative multiples are left "
               "out; negative free cash flow yields are kept.")
    st.download_button("Download comparison (Excel)", export.to_excel({"Peers": table, "Statistics": stats}),
                       file_name=f"{ticker}_peers.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.caption("Each company's latest twelve reported months against today's market cap. Blank means not "
               "available. Periods end on different dates. The group is kept for this session only.")


def financials_page():
    st.header("Financials and valuation")
    picked = pick_any_company("fin_company")
    if picked is None:
        return
    company, ticker, cik = picked
    view = st.radio("View", ["Statements", "Ratios", "Valuation", "Peer valuation"], horizontal=True)
    if view == "Peer valuation":
        peer_view(company, ticker, cik)
        return
    financials = try_fetch("SEC financial data", fundamentals.fetch_financials, cik)
    if financials is None:
        return
    if financials["annual"].empty:
        st.info("No annual revenue data was found.")
        return
    if view == "Valuation":
        show_valuation(company, ticker, *fundamentals.valuation_basis(financials))
        return
    bases = {"Annual": ("annual", "Fiscal years from 10-K XBRL data, by end date."),
             "Quarterly": ("quarterly", "Single quarters from 10-Q and 10-K XBRL data. Year-to-date and fourth "
                                        "quarter figures are worked out by subtraction. Fourth quarter EPS is "
                                        "blank because it cannot be worked out that way."),
             "Trailing 12 months": ("trailing", "The twelve months to the latest quarter and, where available, to "
                                                "the same quarter a year earlier. Balance sheet lines are as of "
                                                "that date. EPS cannot be summed across periods, so it is blank.")}
    if view == "Ratios":
        del bases["Quarterly"]  # returns and turnover on a single quarter would not compare with the yearly ones
    key, note = bases[st.radio("Basis", list(bases), horizontal=True)]
    if financials[key].empty:
        st.info("There is not enough data for this basis.")
    elif view == "Statements":
        show_statements(financials[key], note)
    else:
        show_ratios(financials[key])


def portfolio_page():
    st.header("Portfolio and risk")
    st.caption("Enter weights or amounts. They are scaled to add up to 100%. Nothing is saved.")
    picked = st.multiselect("Holdings", list(TICKERS), default=["Pfizer", "Microsoft Corporation", "Costco"])
    weights = {}
    for i, company in enumerate(picked):
        if i % 5 == 0:
            columns = st.columns(5)
        weights[company] = columns[i % 5].number_input(company, 0.0, value=1.0, step=0.5, key=f"w_{company}")
    a, b = st.columns(2)
    period = a.radio("Period", list(PERIODS), horizontal=True, index=1, key="risk_period")
    risk_free = b.number_input("Risk-free rate % (for the Sharpe ratio)", 0.0, 20.0, 4.0, 0.25)
    try:
        weights = risk.normalize_weights(weights)
    except ValueError as err:
        st.info(str(err))
        return
    names = {TICKERS[c]: c for c in weights}
    names[BENCHMARK] = BENCHMARK_NAME
    history = try_fetch("Price history", prices.fetch_history, tuple(names))
    if history is None:
        return
    close = prices.window(history[0][list(names)].rename(columns=names), PERIODS[period])
    returns = risk.daily_returns(close)
    try:
        portfolio = risk.portfolio_returns(returns, weights)
        stats = {"Portfolio": risk.risk_summary(portfolio, returns[BENCHMARK_NAME], risk_free / 100),
                 BENCHMARK_NAME: risk.risk_summary(returns[BENCHMARK_NAME], returns[BENCHMARK_NAME], risk_free / 100)}
    except ValueError as err:
        st.info(str(err))
        return
    st.write(f"{returns.index[0]:%d %b %Y} to {returns.index[-1]:%d %b %Y}")
    plain = ("Sharpe ratio", "Sortino ratio", "Beta")
    st.dataframe(pd.DataFrame(
        {name: [("N/A" if v is None else f"{v:.2f}") if k in plain else percent(v) for k, v in s.items()]
         for name, s in stats.items()}, index=list(stats["Portfolio"])), width="stretch")
    growth = pd.DataFrame({"Portfolio": (1 + portfolio).cumprod() * 100,
                           BENCHMARK_NAME: (1 + returns[BENCHMARK_NAME]).cumprod() * 100})
    with st.expander("What these measures mean"):
        st.markdown(MEASURES + """
- **Value at risk:** on 19 days out of 20 in this period, the one-day loss was no bigger than this.
- **Expected shortfall:** the average loss on the worst 1 day in 20.""")
    st.altair_chart(line_chart(growth, "Growth of 100"), width="stretch")
    st.markdown("**Correlation of daily returns**")
    st.dataframe(returns.corr().round(2), width="stretch")
    st.caption("Assumes the weights are rebalanced daily, with no fees or taxes. Returns include dividends through "
               "adjusted prices; the S&P 500 index does not include dividends. Value at risk and expected shortfall "
               "are one-day losses at 95% based on this period only. Past results don't limit future losses. The "
               "holdings were chosen today, which flatters past results.")


def show_estimates(ticker):
    data = try_fetch("Analyst estimates", market.fetch_estimates, ticker)
    if data is None:
        return
    if all(v is None for v in data.values()):
        st.info("Yahoo returned no analyst estimates.")
        return
    targets = data["analyst_price_targets"]
    if targets:
        for column, key in zip(st.columns(4), ["current", "low", "mean", "high"]):
            label = "Current price" if key == "current" else f"{key.title()} target"
            column.metric(label, f"${targets[key]:,.2f}" if targets.get(key) is not None else "N/A")
    for key, title in [("recommendations", "Recommendation counts (0m is this month)"),
                       ("earnings_estimate", "EPS estimates"), ("revenue_estimate", "Revenue estimates (USD)")]:
        if data[key] is not None:
            st.markdown(f"**{title}**")
            st.dataframe(data[key], width="stretch")
    st.caption("Consensus figures as reported by Yahoo Finance (unofficial). In period names, q is quarter and "
               "y is year; 0 is the current one and +1 the next.")


def news_page():
    st.header("News and analyst estimates")
    company, ticker = pick_company("news_company")
    if company is None:
        return
    view = st.radio("View", ["News", "Analyst estimates"], horizontal=True)
    if view == "Analyst estimates":
        show_estimates(ticker)
        return
    items = try_fetch("News", market.fetch_news, ticker)
    if items is None:
        return
    if not items:
        st.info("Yahoo returned no news.")
    for item in items:
        url = item["url"].replace("(", "%28").replace(")", "%29").replace(" ", "%20")
        st.markdown(f"**[{market.escape_markdown(item['title'])}]({url})**")
        st.caption(market.escape_markdown(f"{item['publisher']} | {item['published']}"))
    st.caption("Headlines from Yahoo Finance. Some stories only mention the company and are not mainly about it.")


def series_frame(mapping):
    """Fetch several FRED series into one frame, leaving out any that fail."""
    found, failed = {}, []
    for name, series_id in mapping.items():
        try:
            found[name] = rates.fetch_series(series_id)
        except Exception:  # one series failing must not hide the others
            failed.append(name)
    if failed:
        st.warning("Unavailable right now: " + ", ".join(failed))
    return pd.DataFrame(found).sort_index()


def show_series(title, mapping, years):
    st.subheader(title)
    frame = series_frame(mapping)
    if frame.empty:
        return
    columns = st.columns(len(frame.columns))
    for column, name in zip(columns, frame.columns):
        values = frame[name].dropna()
        change = None if len(values) < 2 else f"{(values.iloc[-1] - values.iloc[-2]) * 100:+.0f} bp"
        column.metric(name, f"{values.iloc[-1]:.2f}%", change, delta_color="off",
                      help=f"As of {values.index[-1]:%d %b %Y}")
    st.altair_chart(line_chart(prices.window(frame, years), "Percent", 320), width="stretch")


def company_debt():
    st.subheader("Company debt from 10-K filings")
    picked = pick_any_company("bond_company")
    if picked is None:
        return
    statements = try_fetch("SEC financial data", fundamentals.fetch_statements, picked[2])
    if statements is None or statements.empty:
        return
    rows = statements.loc[["Total debt", "Cash", "Interest expense"]]
    st.dataframe(rows.apply(lambda column: column.map(money)), width="stretch")


def rates_page():
    st.header("Bonds and rates")
    st.info("This page has market-wide yields and spreads plus each company's debt from its filings. It does not "
            "have prices or yields of individual company bonds.")
    period = st.radio("Period", list(PERIODS), horizontal=True, key="rates_period")
    show_series("US Treasury yields", rates.TREASURY, PERIODS[period])
    show_series("Corporate credit spreads", rates.SPREADS, PERIODS[period])
    st.caption("Source: FRED, Federal Reserve Bank of St. Louis. FRED offers only about three years of the ICE BofA "
               "series. ICE BofA and Moody's data are owned by those companies and have their own terms of use.")
    company_debt()
