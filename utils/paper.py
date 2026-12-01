"""Alpaca paper (simulated) trading. No Streamlit calls.

The base URL is fixed to the paper endpoint on purpose: this app must not be able to place real orders.
"""
import hmac
import math

import requests

PAPER_URL = "https://paper-api.alpaca.markets/v2"
SETTINGS = ("ALPACA_PAPER_ENABLED", "ALPACA_API_KEY", "ALPACA_SECRET_KEY", "PAPER_TRADING_PASSWORD")


class PaperError(Exception):
    pass


def missing_settings(values):
    """Names still needed before paper trading turns on. The enable flag must be exactly "true"."""
    missing = [name for name in SETTINGS if not values.get(name)]
    if values.get(SETTINGS[0]) and str(values[SETTINGS[0]]).lower() != "true":
        missing.insert(0, SETTINGS[0])
    return missing


def password_ok(given, expected):
    return bool(expected) and hmac.compare_digest(given.encode(), str(expected).encode())


def build_order(symbol, qty, side, allowed):
    """A market order for the day."""
    if symbol not in allowed:
        raise ValueError("That symbol is not one of the dashboard companies.")
    if side not in ("buy", "sell"):
        raise ValueError("Side must be buy or sell.")
    if not math.isfinite(qty) or qty < 1 or qty != int(qty):
        raise ValueError("Quantity must be a whole number of shares, at least 1.")
    return {"symbol": symbol, "qty": str(int(qty)), "side": side, "type": "market", "time_in_force": "day"}


def request(method, path, key, secret, **kwargs):
    """One request, never retried: retrying an order could place it twice."""
    headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
    try:
        resp = requests.request(method, PAPER_URL + path, headers=headers, timeout=20, **kwargs)
    except requests.RequestException as err:
        raise PaperError(f"Could not reach Alpaca ({type(err).__name__}). If you were placing an order, check "
                         "the recent orders before trying again.") from err
    if not resp.ok:
        try:
            message = resp.json().get("message", "")
        except ValueError:
            message = ""
        raise PaperError(f"Alpaca returned {resp.status_code}. {message}".strip())
    return resp.json()
