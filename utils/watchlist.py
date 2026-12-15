"""A saved watchlist and the alert rules checked against it. No Streamlit calls.

The list is a JSON file next to the app. On a hosted app with a temporary disk it can be lost on restart.
Alerts are checked when the Watchlist page is opened; nothing runs in the background or sends messages.
"""
import json
import os
from datetime import date

import utils.config as config
from utils.changes import filing_rows, keyword_changes, previous_key

DEFAULT_SETTINGS = {"price_move": 5.0, "sentiment_drop": 0.3}


def load(path=None):
    path = path or config.WATCHLIST_PATH
    if not os.path.exists(path):
        return {"items": {}, "settings": dict(DEFAULT_SETTINGS)}
    with open(path) as handle:
        data = json.load(handle)
    return {"items": data.get("items", {}), "settings": {**DEFAULT_SETTINGS, **data.get("settings", {})}}


def save(data, path=None):
    path = path or config.WATCHLIST_PATH
    temporary = path + ".tmp"
    with open(temporary, "w") as handle:
        json.dump(data, handle, indent=2)
    os.replace(temporary, path)


def add(data, ticker, name, cik):
    """Add a ticker. A new item has seen no filings yet, so its first check reports nothing old as new."""
    data["items"][ticker.upper()] = {"name": name, "cik": cik, "last_seen": date.today().isoformat()}
    return data


def remove(data, ticker):
    data["items"].pop(ticker.upper(), None)
    return data


def price_alert(ticker, change, threshold):
    if change is not None and abs(change) >= threshold:
        return f"{ticker} moved {change:+.1f}% in the last session (limit {threshold:g}%)."
    return None


def filing_alerts(ticker, filings, last_seen, forms=("8-K", "10-K", "10-Q")):
    """One message per filing of the chosen forms dated after `last_seen`."""
    return [f"{ticker} filed a {f['form']} on {f['date']}" + (f" (items {', '.join(f['items'])})" if f["items"] else "")
            for f in filings if f["form"] in forms and f["date"] > last_seen]


def sentiment_alert(name, df, drop):
    """Alert when the latest filing's mean signed sentiment fell by `drop` or more against the filing before."""
    mine = df[df.Company == name]
    if mine.empty:
        return None
    latest = mine.sort_values(["Year", "Quarter"]).iloc[-1]
    before_year, before_quarter = previous_key(latest.Year, latest.Quarter)
    now = filing_rows(mine, name, latest.Form, latest.Year, latest.Quarter)
    before = filing_rows(mine, name, latest.Form, before_year, before_quarter)
    if before.empty:
        return None
    change = now.Signed.mean() - before.Signed.mean()
    if change <= -drop:
        return f"{name} sentiment in {latest.Period} {latest.Form} fell {change:+.2f} against the previous filing."
    return None


def risk_phrase_alert(name, df, limit=5):
    """The newest risk-factor keywords that were not in the previous filing of the same form."""
    mine = df[(df.Company == name) & (df.Section == "Risk Factor")]
    if mine.empty:
        return None
    latest = mine.sort_values(["Year", "Quarter"]).iloc[-1]
    before = filing_rows(mine, name, latest.Form, *previous_key(latest.Year, latest.Quarter))
    if before.empty:
        return None
    new, _ = keyword_changes(filing_rows(mine, name, latest.Form, latest.Year, latest.Quarter), before, limit)
    return f"{name} {latest.Period} risk factors add: {', '.join(new)}." if new else None


def evaluate(data, quotes, filings_by_ticker, df):
    """All current alerts as [(ticker, message)]. Missing inputs for a ticker skip only that rule."""
    settings = data["settings"]
    out = []
    for ticker, item in data["items"].items():
        quote = quotes.get(ticker)
        found = [price_alert(ticker, quote[1] if quote else None, settings["price_move"])]
        found += filing_alerts(ticker, filings_by_ticker.get(ticker, []), item["last_seen"])
        found += [sentiment_alert(item["name"], df, settings["sentiment_drop"]),
                  risk_phrase_alert(item["name"], df)]
        out += [(ticker, message) for message in found if message]
    return out
