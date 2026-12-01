"""Streamlit page for Alpaca paper trading. Off unless the owner configures it."""
import os

import pandas as pd
import streamlit as st

from utils import paper
from utils.config import TICKERS
from utils.market import escape_markdown

SETUP = """Paper trading is **off**. It places simulated orders in your own
[Alpaca](https://alpaca.markets) paper account. Use it on a copy that you run locally.

Add these to `.streamlit/secrets.toml` (ignored by git) or set them as environment variables:

```toml
ALPACA_PAPER_ENABLED = "true"
ALPACA_API_KEY = "your paper key"
ALPACA_SECRET_KEY = "your paper secret"
PAPER_TRADING_PASSWORD = "a long password you choose"
```
"""


def read_settings():
    values = {}
    for name in paper.SETTINGS:
        value = os.environ.get(name)
        if not value:
            try:
                value = st.secrets.get(name)
            except FileNotFoundError:  # no secrets file at all
                value = None
        values[name] = value
    return values


def show_table(title, rows, columns):
    st.subheader(title)
    if not rows:
        st.caption("None")
        return
    st.dataframe(pd.DataFrame(rows).reindex(columns=columns), width="stretch", hide_index=True)


def paper_page():
    st.header("Paper trading")
    settings = read_settings()
    if paper.missing_settings(settings):
        st.markdown(SETUP)
        return
    password = st.text_input("Paper trading password", type="password")
    if not paper.password_ok(password, settings["PAPER_TRADING_PASSWORD"]):
        if password:
            st.error("Wrong password.")
        return
    key, secret = settings["ALPACA_API_KEY"], settings["ALPACA_SECRET_KEY"]
    st.caption("Simulated account. No real money is used.")

    # clear_on_submit unticks the confirmation, so a second click cannot repeat the order by itself.
    with st.form("paper_order", clear_on_submit=True):
        a, b, c = st.columns(3)
        symbol = a.selectbox("Symbol", list(TICKERS.values()))
        side = b.selectbox("Side", ["buy", "sell"])
        qty = c.number_input("Shares", min_value=1, value=1, step=1)
        confirmed = st.checkbox("I want to place this paper market order")
        submitted = st.form_submit_button("Place paper order")
    if submitted:
        if not confirmed:
            st.warning("Tick the confirmation box to place the order. Nothing was sent.")
        else:
            try:
                order = paper.build_order(symbol, qty, side, set(TICKERS.values()))
                result = paper.request("POST", "/orders", key, secret, json=order)
                st.success(f"Order sent: {side} {int(qty)} {symbol}. Status: {result.get('status', 'unknown')}.")
            except (ValueError, paper.PaperError) as err:
                st.error(escape_markdown(str(err)))

    try:
        account = paper.request("GET", "/account", key, secret)
        positions = paper.request("GET", "/positions", key, secret)
        orders = paper.request("GET", "/orders", key, secret, params={"status": "all", "limit": 20})
    except paper.PaperError as err:
        st.error(escape_markdown(str(err)))
        return
    for column, (label, field) in zip(st.columns(3), [("Portfolio value", "portfolio_value"), ("Cash", "cash"),
                                                      ("Buying power", "buying_power")]):
        column.metric(label, f"${float(account.get(field, 0)):,.2f}")
    show_table("Positions", positions, ["symbol", "qty", "avg_entry_price", "current_price", "unrealized_pl"])
    show_table("Recent orders", orders, ["submitted_at", "symbol", "side", "qty", "status", "filled_avg_price"])
