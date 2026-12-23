import pytest
import requests
from streamlit.testing.v1 import AppTest

from utils import fulltext


def hit(identifier, file_type, form="10-K", name="Acme Corp  (ACME)  (CIK 0000000042)"):
    return {"_id": identifier, "_source": {"ciks": ["0000000042"], "display_names": [name], "form": form,
                                           "root_forms": ["10-K"], "file_type": file_type, "file_date": "2026-02-01"}}


def payload(*hits, total=None, relation="eq"):
    return {"hits": {"hits": list(hits), "total": {"value": len(hits) if total is None else total,
                                                   "relation": relation}}}


def test_documents_of_one_filing_become_one_row_linking_to_the_main_document():
    filings, total, capped = fulltext.parse(payload(
        hit("0000000042-26-000001:ex10.htm", "EX-10.3"), hit("0000000042-26-000001:annual.htm", "10-K"),
        hit("0000000042-26-000002:ex99.htm", "EX-99.1"), total=10_000, relation="gte"))
    assert (total, capped) == (10_000, True)
    assert [f["company"] for f in filings] == ["Acme Corp  (ACME)"] * 2
    assert filings[0]["matched"] == ["EX-10.3", "10-K"]
    assert filings[0]["url"] == "https://www.sec.gov/Archives/edgar/data/42/000000004226000001/annual.htm"
    assert filings[1]["url"].endswith("/000000004226000002/ex99.htm")
    assert fulltext.parse(payload()) == ([], 0, False)


def test_search_asks_for_an_exact_phrase_and_the_wanted_page():
    sent = fulltext.params(' "rare earth" ', ("10-K", "20-F"), "2025-01-01", "2026-01-01", page=3)
    assert (sent["q"], sent["forms"], sent["from"]) == ('"rare earth"', "10-K,20-F", 200)
    assert fulltext.params("rare earth", ("10-K",), "a", "b", exact=False)["q"] == "rare earth"


def failing(status):
    response = requests.Response()
    response.status_code = status
    return requests.HTTPError(response=response)


@pytest.mark.parametrize("status, calls", [(500, 5), (403, 1)])
def test_only_server_errors_are_retried(monkeypatch, status, calls):
    made = []

    def get(url, **kwargs):
        made.append(url)
        raise failing(status)

    monkeypatch.setattr(fulltext, "get", get)
    monkeypatch.setattr(fulltext.time, "sleep", lambda seconds: None)
    fulltext.search.clear()
    with pytest.raises(requests.HTTPError):
        fulltext.search("tariffs", ("10-K",), "2025-01-01", "2026-01-01")
    assert len(made) == calls


def page():
    from utils.fulltext_view import search_all_page

    search_all_page()


def test_the_page_lists_matching_filings(monkeypatch):
    row = {"company": "Acme Corp", "form": "10-K", "filed": "2026-02-01", "matched": ["10-K"], "url": "https://x"}
    monkeypatch.setattr(fulltext, "search", lambda *args: ([row], 1, False))
    at = AppTest.from_function(page).run(timeout=30)
    at.text_input[0].input("rare earth").run()
    assert not at.exception
    assert list(at.dataframe[0].value["Company"]) == ["Acme Corp"]
    assert any("1 matching documents. Page 1 of 1" in m.value for m in at.markdown)
