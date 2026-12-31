"""Paper trading. No network."""
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

from utils import paper

FULL = dict(zip(paper.SETTINGS, ["true", "key", "secret", "pw"]))
APP = str(Path(__file__).parent.parent / "app.py")


class Response:
    def __init__(self, status, body):
        self.status_code, self.ok, self._body = status, status < 400, body

    def json(self):
        return self._body


def test_stays_off_unless_fully_configured():
    assert paper.missing_settings(FULL) == []
    assert paper.missing_settings({**FULL, "ALPACA_PAPER_ENABLED": "false"}) == ["ALPACA_PAPER_ENABLED"]
    assert paper.missing_settings({**FULL, "PAPER_TRADING_PASSWORD": None}) == ["PAPER_TRADING_PASSWORD"]
    assert not paper.password_ok("", "")
    assert paper.password_ok("pw", "pw") and not paper.password_ok("p", "pw")


@pytest.mark.parametrize("args", [("TSLA", 1, "buy"), ("PFE", 0, "buy"), ("PFE", 1.5, "buy"),
                                  ("PFE", float("nan"), "buy"), ("PFE", 1, "short")])
def test_rejects_bad_orders(args):
    with pytest.raises(ValueError):
        paper.build_order(*args, allowed={"PFE"})


def test_only_the_paper_endpoint_is_used_and_orders_are_not_retried(monkeypatch):
    calls = []

    def fake(method, url, **kwargs):
        calls.append(url)
        raise requests.Timeout()

    monkeypatch.setattr(paper.requests, "request", fake)
    with pytest.raises(paper.PaperError, match="check the recent orders"):
        paper.request("POST", "/orders", "k", "s", json={})
    assert calls == ["https://paper-api.alpaca.markets/v2/orders"]
    monkeypatch.setattr(paper.requests, "request", lambda *a, **k: Response(403, {"message": "forbidden"}))
    with pytest.raises(paper.PaperError, match="403. forbidden"):
        paper.request("GET", "/account", "k", "s")


def open_page():
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    next(r for r in at.radio if r.label == "Section").set_value("Portfolio & strategy").run()
    next(r for r in at.radio if r.label == "Page").set_value("Paper trading").run()
    return at


@pytest.fixture
def offline(monkeypatch):
    """Records Alpaca calls and keeps the price strip off the network."""
    import yfinance

    calls = []

    def fake(method, url, **kwargs):
        calls.append((method, url, kwargs.get("json")))
        return Response(200, {"status": "accepted"} if method == "POST" else ({} if "account" in url else []))

    def no_prices(*args, **kwargs):
        raise ConnectionError("offline test")

    monkeypatch.setattr(requests, "request", fake)
    monkeypatch.setattr(yfinance, "download", no_prices)
    for name in paper.SETTINGS:
        monkeypatch.delenv(name, raising=False)
    return calls


def test_page_is_off_by_default(offline):
    at = open_page()
    assert not at.exception
    assert not at.button and not at.text_input
    assert offline == []


def test_page_needs_password_and_confirmation_before_ordering(offline, monkeypatch):
    for name, value in FULL.items():
        monkeypatch.setenv(name, value)
    at = open_page()
    at.text_input[0].input("wrong").run()
    assert not at.button and offline == []
    at.text_input[0].input("pw").run()
    at.button[0].click().run()
    assert not [c for c in offline if c[0] == "POST"]
    at.checkbox[0].check()
    at.button[0].click().run()
    posts = [c for c in offline if c[0] == "POST"]
    assert len(posts) == 1 and posts[0][2]["symbol"] == "ABBV"
    assert not at.exception
    at.run()
    assert len([c for c in offline if c[0] == "POST"]) == 1
