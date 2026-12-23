"""SEC EDGAR full-text search: which filings mention a word or phrase. Only caching uses Streamlit.

This is the endpoint behind the SEC's own search page. It is not a documented API, returns 100 matching documents
at a time with no snippets, stops counting at 10,000 and now and then answers with a server error.
"""
import re
import time

import requests
import streamlit as st

from utils.sec import get

SEARCH_URL = "https://efts.sec.gov/LATEST/search-index"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/"
FORMS = ("10-K", "10-Q", "8-K", "20-F", "40-F", "6-K")
PAGE_SIZE = 100
MAX_RESULTS = 10_000
FIRST_DATE = "2001-01-01"


def params(query, forms, start, end, exact=True, page=1):
    query = query.strip().replace('"', "")
    return {"q": f'"{query}"' if exact else query, "forms": ",".join(forms), "dateRange": "custom",
            "startdt": start, "enddt": end, "from": (page - 1) * PAGE_SIZE}


def parse(payload):
    """(filings, total, capped). Hits are single documents, so those of one filing are merged into one row that
    links to the main document when it matched, else to the best matching attachment."""
    filings = {}
    for hit in payload["hits"]["hits"]:
        source = hit["_source"]
        accession, _, filename = hit["_id"].partition(":")
        main = source.get("file_type") in (source.get("form"), *source.get("root_forms", []))
        row = filings.get(accession)
        if row is None:
            row = filings[accession] = {
                "company": re.sub(r"\s*\(CIK \d+\)", "", source["display_names"][0]).strip(),
                "form": source.get("form"), "filed": source.get("file_date"), "matched": [], "main": False}
        row["matched"].append(source.get("file_type") or filename)
        if "url" not in row or (main and not row["main"]):
            row["url"] = f"{ARCHIVE_URL}{int(source['ciks'][0])}/{accession.replace('-', '')}/{filename}"
            row["main"] = main
    total = payload["hits"]["total"]
    return list(filings.values()), total["value"], total["relation"] != "eq"


@st.cache_data(ttl=3600, show_spinner=False, max_entries=100)
def search(query, forms, start, end, exact=True, page=1):
    """One page of results. Server errors are retried, then raised so that failures are not cached."""
    for attempt in range(5):
        try:
            return parse(get(SEARCH_URL, params=params(query, forms, start, end, exact, page)).json())
        except requests.HTTPError as err:
            if attempt == 4 or err.response.status_code < 500:
                raise
            time.sleep(2 ** attempt)
