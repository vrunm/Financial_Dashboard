"""Streamlit page that searches the text of every company's SEC filings."""
import math
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from utils import fulltext
from utils.market_views import try_fetch


def search_all_page():
    st.header("Search all SEC filings")
    st.caption("Which filings mention a word or phrase, across every company that files with the SEC.")
    query = st.text_input("Word or phrase", placeholder="rare earth")
    exact = st.checkbox("Exact phrase", value=True)
    forms = st.multiselect("Forms", list(fulltext.FORMS), default=["10-K", "10-Q"])
    today = date.today()
    first = date.fromisoformat(fulltext.FIRST_DATE)
    a, b = st.columns(2)
    start = a.date_input("Filed from", today - timedelta(days=365), min_value=first, max_value=today)
    end = b.date_input("Filed to", today, min_value=first, max_value=today)
    if not query.strip() or not forms:
        st.info("Enter a word or phrase and choose at least one form.")
        return
    if start > end:
        st.warning("The first date is after the last date.")
        return
    wanted = (query, tuple(forms), start.isoformat(), end.isoformat(), exact)
    # A new search starts again at the first page.
    page = int(st.number_input("Page", 1, fulltext.MAX_RESULTS // fulltext.PAGE_SIZE, 1, key=f"sec_page_{wanted}"))
    with st.spinner("Searching SEC filings"):
        result = try_fetch("SEC full-text search", fulltext.search, *wanted, page)
    if result is None:
        return
    filings, total, capped = result
    if not filings:
        st.info("No filings matched." if page == 1 else "There are no results on this page.")
        return
    pages = math.ceil(min(total, fulltext.MAX_RESULTS) / fulltext.PAGE_SIZE)
    st.write(f"{total:,}{'+' if capped else ''} matching documents. Page {page} of {pages} shows "
             f"{len(filings)} filings.")
    table = pd.DataFrame([{"Company": f["company"], "Form": f["form"], "Filed": f["filed"],
                           "Matched in": ", ".join(dict.fromkeys(f["matched"])), "Link": f["url"]} for f in filings])
    st.dataframe(table, width="stretch", hide_index=True, column_config={"Link": st.column_config.LinkColumn()})
    st.download_button("Download this page (CSV)", table.to_csv(index=False), file_name="sec_search.csv")
    st.caption("From the search behind SEC EDGAR, which covers filings since 2001, ranked by relevance. It returns "
               "documents, including exhibits and amendments, with no text snippets, and stops counting at 10,000, "
               "so a broad term does not list every company. One filing can appear on more than one page.")
