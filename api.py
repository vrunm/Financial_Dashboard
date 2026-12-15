"""Read-only JSON API over the dashboard's data.

    pip install -r requirements-api.txt
    uvicorn api:app --port 8000

Set API_KEY to require an `X-API-Key` header on every request except /health.
"""
import os
import secrets

from fastapi import Depends, FastAPI, Header, HTTPException, Query

from utils import fundamentals, textsearch
from utils.config import COMPANIES, SECTORS, TICKERS
from utils.data import load_data


def check_key(x_api_key: str | None = Header(default=None)):
    key = os.environ.get("API_KEY")
    if key and not secrets.compare_digest(x_api_key or "", key):
        raise HTTPException(status_code=401, detail="Missing or wrong X-API-Key.")


app = FastAPI(title="Financial Dashboard API")
protected = [Depends(check_key)]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/companies", dependencies=protected)
def companies():
    return [{"name": n, "ticker": TICKERS[n], "cik": COMPANIES[n], "sector": SECTORS[n]} for n in COMPANIES]


@app.get("/summaries", dependencies=protected)
def summaries(company: str, form: str | None = None, year: int | None = None, quarter: int | None = None):
    df = load_data()
    df = df[df.Company == company]
    for column, value in (("Form", form), ("Year", year), ("Quarter", quarter)):
        if value is not None:
            df = df[df[column] == value]
    if df.empty:
        raise HTTPException(status_code=404, detail="No matching filings.")
    return df[["Company", "Form", "Period", "Section", "Label", "Score", "Signed", "Summary"]].astype(
        {"Section": str}).to_dict("records")


@app.get("/sentiment", dependencies=protected)
def sentiment(company: str):
    df = load_data()
    df = df[df.Company == company]
    if df.empty:
        raise HTTPException(status_code=404, detail="Unknown company.")
    grouped = df.groupby(["Form", "Year", "Quarter"]).Signed.mean().reset_index()
    return grouped.rename(columns={"Signed": "MeanSignedSentiment"}).to_dict("records")


@app.get("/search", dependencies=protected)
def search(q: str = Query(min_length=2), limit: int = Query(10, ge=1, le=50)):
    return textsearch.build_index().search(q, limit)


@app.get("/financials/{ticker}", dependencies=protected)
def financials(ticker: str):
    name = next((n for n, t in TICKERS.items() if t == ticker.upper()), None)
    if name is None:
        raise HTTPException(status_code=404, detail="Only the dashboard's companies are available here.")
    statements = fundamentals.fetch_statements(COMPANIES[name])
    return statements.astype(object).where(statements.notna(), None).to_dict()
