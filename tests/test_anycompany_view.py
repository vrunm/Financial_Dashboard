import pandas as pd
from streamlit.testing.v1 import AppTest

from utils import edgar, filings, textsearch
from utils.edgar import Filing


def page():
    from utils.research_views import any_company_page

    any_company_page()


def test_20f_filings_load_and_a_whole_document_is_announced(monkeypatch):
    listed = [Filing("20-F", "2025-12-31", "b", 2025), Filing("20-F", "2024-12-31", "a", 2024)]
    rows = [("AbbVie", "20-F", year, 0, str(year), edgar.FULL_DOCUMENT, "Our annual report. " * 20)
            for year in (2024, 2025)]
    monkeypatch.setattr(filings, "list_filings", lambda cik: listed)
    monkeypatch.setattr(filings, "load", lambda name, chosen: pd.DataFrame(rows, columns=textsearch.FILING_COLUMNS))

    at = AppTest.from_function(page).run(timeout=30)
    assert len(at.multiselect[0].value) == 2
    at.button[0].click().run()
    assert not at.exception
    assert any("read as one document" in i.value for i in at.info)
