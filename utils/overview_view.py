"""One-page summary of a company: price, valuation, recent results and filings."""
import pandas as pd
import streamlit as st

from utils import events, fundamentals, market, prices
from utils.market_views import line_chart, money, number, percent, pick_any_company, try_fetch

FILINGS_SHOWN = 8


def overview_page():
    st.header("Company overview")
    picked = pick_any_company("overview_company")
    if picked is None:
        return
    name, ticker, cik = picked
    st.subheader(f"{name} ({ticker})")
    show_market(ticker, cik)
    show_price_chart(ticker)
    show_recent_filings(cik)


def show_market(ticker, cik):
    """Price, valuation and results. Each source can fail without hiding the others."""
    quote = prices.fetch_quotes((ticker,)).get(ticker)
    value = try_fetch("Market value", market.fetch_market_cap, ticker)
    financials = try_fetch("SEC financial data", fundamentals.fetch_financials, cik)
    latest, basis, end = {}, None, None
    if financials is not None:
        table, basis = fundamentals.valuation_basis(financials)
        if not table.empty:
            end = table.columns[-1]
            latest = table[end].to_dict()
    cap = value["market_cap"] if value else None
    multiples = fundamentals.multiples(latest, cap)

    a, b, c, d = st.columns(4)
    if quote:
        price, change, _ = quote
        a.metric("Share price", f"${price:,.2f}", None if change is None else f"{change:+.2f}%")
    else:
        a.metric("Share price", "N/A")
    b.metric("Market cap", money(cap))
    c.metric("P/E", number(multiples["P/E"]))
    d.metric("EV / EBITDA", number(multiples["EV / EBITDA"]))

    a, b, c, d = st.columns(4)
    a.metric("Revenue", money(latest.get("Revenue")))
    b.metric("Net income", money(latest.get("Net income")))
    c.metric("Free cash flow", money(latest.get("Free cash flow")))
    d.metric("Net margin", percent(fundamentals.divide(latest.get("Net income"), latest.get("Revenue"), True)))

    sources = []
    if quote:
        sources.append(f"Price: Yahoo Finance, {quote[2]:%d %b %Y}, may be delayed.")
    if end:
        sources.append(f"Results: SEC XBRL data, {basis} {end}.")
    if sources:
        st.caption(" ".join(sources))


def show_price_chart(ticker):
    history = try_fetch("Price history", prices.fetch_history, (ticker,))
    if history is None:
        return
    st.markdown("**Share price, past year**")
    st.altair_chart(line_chart(prices.window(history[0], 1), "USD", 300), width="stretch")


def show_recent_filings(cik):
    filings = try_fetch("SEC filing list", events.fetch_filings, cik)
    if filings is None:
        return
    st.markdown("**Recent filings**")
    if not filings:
        st.info("No recent filings were found.")
        return
    rows = [{"Filed": f["date"], "Form": f["form"], "What it reports": events.describe_items(f["items"]),
             "Link": events.filing_url(cik, f)} for f in filings[:FILINGS_SHOWN]]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True,
                 column_config={"Link": st.column_config.LinkColumn()})
