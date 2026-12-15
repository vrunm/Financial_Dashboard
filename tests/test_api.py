"""The read-only API over the bundled CSVs. No network."""
import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

import api  # noqa: E402

client = TestClient(api.app)


def test_health_and_companies():
    assert client.get("/health").json() == {"status": "ok"}
    names = {c["name"] for c in client.get("/companies").json()}
    assert "Pfizer" in names and len(names) == 10


def test_summaries_and_sentiment_come_from_the_data():
    rows = client.get("/summaries", params={"company": "Pfizer", "form": "10-K", "year": 2021}).json()
    assert rows and {r["Form"] for r in rows} == {"10-K"} and all(r["Summary"] for r in rows)
    assert client.get("/summaries", params={"company": "Nobody"}).status_code == 404
    assert client.get("/sentiment", params={"company": "Pfizer"}).json()[0]["MeanSignedSentiment"] is not None


def test_search_returns_cited_passages():
    results = client.get("/search", params={"q": "supply chain"}).json()
    assert results and {"Company", "Form", "Period", "Section", "Passage"} <= set(results[0])


def test_api_key_is_required_only_when_configured(monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    assert client.get("/companies").status_code == 401
    assert client.get("/companies", headers={"X-API-Key": "secret"}).status_code == 200
    assert client.get("/health").status_code == 200
