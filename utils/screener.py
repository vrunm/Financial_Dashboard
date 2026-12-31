"""Filter a table of companies by valuation, growth and sentiment. Only caching uses Streamlit."""
import pandas as pd
import streamlit as st

from utils import fundamentals, market
from utils.universe import cik_for

COLUMNS = ["Market cap ($B)", "P/E", "Price / sales", "Price / book", "EV / EBITDA", "FCF yield %",
           "Revenue growth %", "Net margin %", "Return on equity %", "Sentiment"]


def latest_sentiment(df, company):
    """Mean signed sentiment of the company's latest filing, or None when it has no filings in the data."""
    mine = df[df.Company == company]
    if mine.empty:
        return None
    latest = mine.sort_values(["Year", "Quarter"]).iloc[-1]
    return float(mine[(mine.Year == latest.Year) & (mine.Quarter == latest.Quarter) & (mine.Form == latest.Form)]
                 .Signed.mean())


def screen_row(statements, market_cap, sentiment):
    """One screener row from twelve-month statements and today's market cap. Fractions become percent."""
    latest = statements.iloc[:, -1].to_dict()
    values = fundamentals.multiples(latest, market_cap)
    ratios = fundamentals.ratios(statements).iloc[:, -1]

    def pct(value):
        return None if value is None or pd.isna(value) else float(value) * 100

    return {"Market cap ($B)": market_cap / 1e9, "P/E": values["P/E"], "Price / sales": values["Price / sales"],
            "Price / book": values["Price / book"], "EV / EBITDA": values["EV / EBITDA"],
            "FCF yield %": pct(values["FCF yield"]), "Revenue growth %": pct(ratios["Revenue growth"]),
            "Net margin %": pct(ratios["Net margin"]), "Return on equity %": pct(ratios["Return on equity"]),
            "Sentiment": sentiment}


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_row(name, ticker, sentiment):
    """Screener row for one company. Raises when SEC or Yahoo data is missing, so failures are not cached."""
    cik = cik_for(name, ticker)
    if cik is None:
        raise ValueError(f"{ticker} was not found in the SEC ticker list.")
    statements, _ = fundamentals.valuation_basis(fundamentals.fetch_financials(cik))
    if statements.empty:
        raise ValueError(f"No statements for {ticker}.")
    return screen_row(statements, market.fetch_market_cap(ticker)["market_cap"], sentiment)


def build_table(entries, df):
    """(table, failed): one row per {name: ticker} entry that loaded, and the names that did not."""
    rows, failed = {}, []
    for name, ticker in entries.items():
        try:
            rows[name] = fetch_row(name, ticker, latest_sentiment(df, name))
        except Exception:  # one company failing must not hide the others
            failed.append(name)
    return pd.DataFrame.from_dict(rows, orient="index", columns=COLUMNS).astype(float), failed


NO_FIGURES = "No 10-K or 10-Q figures under US accounting tags (common for foreign companies)"


def peer_table(entries):
    """Valuation multiples for [(name, ticker, cik)], one row each. A company that cannot be valued keeps its row,
    with the reason in Note."""
    rows = []
    for name, ticker, cik in entries:
        row = {"Company": name, "Ticker": ticker, "Twelve months to": None,
               **dict.fromkeys(fundamentals.multiples({}, None)), "Note": ""}
        rows.append(row)
        try:
            statements, _ = fundamentals.valuation_basis(fundamentals.fetch_financials(cik))
        except KeyError:  # the SEC data has no us-gaap block
            row["Note"] = NO_FIGURES
            continue
        except Exception as err:  # one company failing must not hide the others
            # SEC answers 404 for a company with no XBRL figures at all, which retrying will not change.
            status = getattr(getattr(err, "response", None), "status_code", None)
            row["Note"] = NO_FIGURES if status == 404 else "SEC data is unavailable right now"
            continue
        if statements.empty:
            row["Note"] = NO_FIGURES
            continue
        try:
            market_cap = market.fetch_market_cap(ticker)["market_cap"]
        except Exception:
            row["Note"] = "Yahoo market value is unavailable right now"
            continue
        row.update(fundamentals.multiples(statements.iloc[:, -1].to_dict(), market_cap))
        row["Twelve months to"] = statements.columns[-1]
    table = pd.DataFrame(rows).set_index("Company")
    table["FCF yield"] = table["FCF yield"].astype(float) * 100
    return table.rename(columns={"FCF yield": "FCF yield %"})


def apply_filters(table, rules):
    """Keep rows that pass every rule. A rule is (column, minimum or None, maximum or None). A missing value
    fails any rule on its column."""
    keep = pd.Series(True, index=table.index)
    for column, low, high in rules:
        if low is not None:
            keep &= table[column] >= low
        if high is not None:
            keep &= table[column] <= high
    return table[keep]


def peer_stats(table):
    """High, mean, median and low of each multiple. Negative and zero multiples are left out, since they do not
    compare. A yield can be negative and still compare, so it keeps every value."""
    out = {}
    for column in fundamentals.multiples({}, None):
        if column not in table:
            continue
        values = pd.to_numeric(table[column], errors="coerce").dropna()
        if not column.startswith("FCF yield"):
            values = values[values > 0]
        out[column] = [values.max(), values.mean(), values.median(), values.min()]
    return pd.DataFrame(out, index=["High", "Mean", "Median", "Low"])
