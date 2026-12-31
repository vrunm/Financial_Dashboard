"""Streamlit pages for filing events, filing changes, search, ownership, the watchlist and reports."""
import pandas as pd
import streamlit as st

from utils import edgar, events, export, filings, market, prices, textsearch, watchlist
from utils import fundamentals as fundamentals_module
from utils.data import load_data
from utils.filing_search_view import search_and_ask
from utils.market import escape_markdown
from utils.market_views import money, pick_any_company, try_fetch


def filings_table(cik, forms):
    filings = try_fetch("SEC filing list", events.fetch_filings, cik)
    if filings is None:
        return None, []
    shown = [f for f in filings if f["form"] in forms]
    rows = [{"Filed": f["date"], "Form": f["form"], "What it reports": events.describe_items(f["items"]),
             "Link": events.filing_url(cik, f)} for f in shown]
    return pd.DataFrame(rows), shown


def events_page():
    st.header("Company events and earnings tone")
    picked = pick_any_company("events_company")
    if picked is None:
        return
    name, _, cik = picked
    table, filings = filings_table(cik, st.multiselect("Forms", list(events.FORMS_SHOWN), default=["8-K"]))
    if table is None:
        return
    if table.empty:
        st.info("No recent filings of these forms.")
    else:
        st.dataframe(table, width="stretch", hide_index=True, column_config={"Link": st.column_config.LinkColumn()})
    st.caption("From SEC EDGAR. Only the most recent filings are listed. 8-K item numbers say what happened.")

    st.subheader("Earnings release tone")
    releases = [f for f in filings if f["form"] == "8-K" and "2.02" in f["items"]]
    if releases:
        chosen = st.selectbox("Earnings release (8-K item 2.02)", releases, format_func=lambda f: f["date"])
        text = try_fetch("The earnings release", events.fetch_release_text, cik, chosen["accession"])
        if text:
            show_tone(text)
    else:
        st.info("No earnings releases among the filings listed (choose 8-K above).")

    st.subheader("Earnings call transcript tone")
    st.caption("Free sources do not publish call transcripts. Upload or paste one you have the right to use and it "
               "is scored here. Nothing is stored.")
    upload = st.file_uploader("Transcript (.txt)", type=["txt"])
    pasted = st.text_area("Or paste the transcript", height=150)
    transcript = upload.getvalue().decode("utf-8", "replace") if upload else pasted
    if transcript.strip():
        prepared, questions = events.split_call(transcript)
        columns = st.columns(2)
        for column, title, part in zip(columns, ["Prepared remarks", "Questions and answers"], [prepared, questions]):
            result = events.tone(part) if part.strip() else None
            column.metric(title, "N/A" if not result or result["score"] is None else f"{result['score']:+.2f}",
                          help="Positive minus negative tone words, divided by their total. -1 to 1.")
        show_tone(transcript, headline=False)
    st.caption(f"Tone is a word-list count for {name} text, not the fine-tuned model used on filings.")


def show_tone(text, headline=True):
    result = events.tone(text)
    if headline:
        a, b, c = st.columns(3)
        a.metric("Tone score", "N/A" if result["score"] is None else f"{result['score']:+.2f}")
        b.metric("Positive words", result["positive"])
        c.metric("Negative words", result["negative"])
    scored = [(p, t) for p, t in events.paragraph_tones(text) if t["score"] is not None]
    if scored:
        most_negative = min(scored, key=lambda pair: pair[1]["score"])
        most_positive = max(scored, key=lambda pair: pair[1]["score"])
        with st.expander("Most positive and most negative paragraphs"):
            st.markdown("**Most positive**")
            st.write(most_positive[0])
            st.markdown("**Most negative**")
            st.write(most_negative[0])


def changes_tab(df):
    """Redline of one section between two periods of the same company and form."""
    text = textsearch.load_filing_text()
    if text.empty:
        st.info("No filing text is available.")
        return
    company = st.selectbox("Company", sorted(text.Company.unique()), key="diff_company")
    mine = text[text.Company == company]
    form = st.radio("Filing", sorted(mine.Form.unique()), horizontal=True, key="diff_form")
    show_changes(mine[mine.Form == form], "diff")
    st.caption("The stored text is cut to 6,000 characters per section for most filings, so very long sections are "
               "compared in part.")


# Comparing word by word takes too long beyond this many characters in the two texts together.
REDLINE_LIMIT = 60_000


def show_changes(mine, key):
    """Pick a section and two periods from one company's filings of one form, and show what changed."""
    section = st.selectbox("Section", sorted(mine.Section.unique(), key=lambda s: (s != "Risk Factor", s)),
                           key=f"{key}_section")
    mine = mine[mine.Section == section].sort_values(["Year", "Quarter"])
    periods = list(mine.Period)
    if len(periods) < 2:
        st.info("This section has only one period of text.")
        return
    a, b = st.columns(2)
    old = a.selectbox("Earlier", periods, index=len(periods) - 2, key=f"{key}_old")
    new = b.selectbox("Later", periods, index=len(periods) - 1, key=f"{key}_new")
    old_text, new_text = (mine[mine.Period == p].Text.iloc[0] for p in (old, new))
    added, removed, similarity = textsearch.diff_sentences(old_text, new_text)
    c1, c2, c3 = st.columns(3)
    c1.metric("Sentences in common", f"{similarity:.0%}")
    c2.metric("Sentences added", len(added))
    c3.metric("Sentences removed", len(removed))
    if len(old_text) + len(new_text) <= REDLINE_LIMIT:
        st.markdown(textsearch.redline_html(old_text, new_text), unsafe_allow_html=True)
        st.caption("Green and underlined text is new; red struck-through text was removed.")
        return
    st.caption("This section is too long for a word-by-word comparison, so whole sentences are listed.")
    for title, sentences in (("Added", added), ("Removed", removed)):
        with st.expander(f"{title} sentences ({len(sentences)})", expanded=title == "Added"):
            for sentence in sentences:
                st.markdown(f"- {escape_markdown(sentence)}")


def search_tab(df):
    search_and_ask(None, "stored")
    st.caption("Stored text is cut to 6,000 characters per section for most filings. For whole sections, or any "
               "other company, use Research any company.")


def any_company_page():
    st.header("Research any company")
    st.caption("Reads 10-K, 10-Q and 20-F filings straight from SEC EDGAR. These get tone, changes and search, not the "
               "model summaries, which exist only for the ten companies under Filing research.")
    picked = pick_any_company("any_company")
    if picked is None:
        return
    name, _, cik = picked
    listed = try_fetch("The filing list", filings.list_filings, cik)
    if listed is None:
        return
    if not listed:
        st.info("No 10-K, 10-Q or 20-F filings were found. Companies that file 40-F are not covered.")
        return
    annual = [f for f in listed if f.form in edgar.ANNUAL_FORMS]
    chosen = st.multiselect("Filings (up to 6)", listed, default=annual[:2], format_func=filings.label,
                            max_selections=6, key=f"any_filings_{cik}")
    if st.button("Load filings", type="primary"):
        st.session_state["any_loaded"] = (cik, tuple(chosen))
    loaded = st.session_state.get("any_loaded")
    if not chosen or loaded != (cik, tuple(chosen)):
        st.info("Choose filings and press Load filings.")
        return
    with st.spinner("Reading the filings"):
        text = try_fetch("The filing text", filings.load, name, list(chosen))
    if text is None:
        return
    if text.empty:
        st.info("No sections could be read from these filings. Their layout may differ from the usual one.")
        return
    if edgar.FULL_DOCUMENT in set(text.Section):
        st.info("Standard 20-F item headings were not found in at least one filing, so it is read as one "
                "document. Parts filed as separate exhibits are not included, and a very long document is cut off.")
    ask_tab, change_tab, read_tab = st.tabs(["Search & ask", "Changes", "Read & tone"])
    with ask_tab:
        search_and_ask(text, "any")
    with change_tab:
        form = st.radio("Filing", sorted(text.Form.unique()), horizontal=True, key="any_form")
        show_changes(text[text.Form == form], "any")
    with read_tab:
        a, b = st.columns(2)
        period = a.selectbox("Filing", list(dict.fromkeys(text.Form + " " + text.Period)), key="any_read")
        mine = text[text.Form + " " + text.Period == period]
        section = b.selectbox("Section", list(mine.Section), key="any_read_section")
        body = mine[mine.Section == section].Text.iloc[0]
        show_tone(body)
        st.caption("Tone is a count of positive and negative words from a fixed list, from -1 to 1.")
        with st.expander("Section text"):
            st.markdown(escape_markdown(body))


def ownership_page():
    st.header("Ownership, insiders and short interest")
    picked = pick_any_company("own_company")
    if picked is None:
        return
    _, ticker, _ = picked
    view = st.radio("View", ["Insiders", "Institutions", "Short interest", "Earnings surprises"], horizontal=True)
    if view == "Short interest":
        data = try_fetch("Short interest", market.fetch_short_interest, ticker)
        if data:
            st.dataframe(pd.Series(data, name="Value").to_frame(), width="stretch")
            st.caption("Yahoo Finance, based on exchange reports published about twice a month.")
        return
    if view == "Earnings surprises":
        table = try_fetch("Earnings history", market.fetch_earnings_history, ticker)
        if table is not None and not table.empty:
            st.dataframe(table, width="stretch")
            st.caption("Reported EPS against the consensus estimate before the release. Yahoo Finance.")
        elif table is not None:
            st.info("Yahoo returned no earnings history.")
        return
    data = try_fetch("Ownership data", market.fetch_ownership, ticker)
    if data is None:
        return
    if view == "Insiders":
        transactions = data["insider_transactions"]
        if transactions is None:
            st.info("Yahoo returned no insider transactions.")
            return
        buys, sells = market.insider_summary(transactions)
        a, b = st.columns(2)
        a.metric("Purchases", buys)
        b.metric("Sales", sells)
        st.dataframe(transactions.drop(columns=["URL"], errors="ignore"), width="stretch", hide_index=True)
        st.caption("Insider (Form 4) transactions as listed by Yahoo. Sales are often planned or tax-related.")
        return
    if data["major_holders"] is not None:
        st.dataframe(data["major_holders"], width="stretch")
    for key, title in (("institutional_holders", "Largest institutions (13F filings)"),
                       ("mutualfund_holders", "Largest funds")):
        if data[key] is not None:
            st.markdown(f"**{title}**")
            st.dataframe(data[key], width="stretch", hide_index=True)
    st.caption("13F filings are quarterly and published up to 45 days after quarter end, so holdings lag.")


def watchlist_page():
    st.header("Watchlist and alerts")
    data = watchlist.load()
    saved_settings = dict(data["settings"])
    picked = pick_any_company("watch_company")
    if picked and st.button("Add to watchlist"):
        name, ticker, cik = picked
        try:
            watchlist.save(watchlist.add(data, ticker, name, cik))
        except OSError as err:
            st.error(f"Could not save the watchlist: {err.strerror}")
        st.rerun()
    if not data["items"]:
        st.info("The watchlist is empty.")
        return
    a, b = st.columns(2)
    data["settings"]["price_move"] = a.number_input("Alert on daily move of at least %", 0.5, 50.0,
                                                    data["settings"]["price_move"], 0.5)
    data["settings"]["sentiment_drop"] = b.number_input("Alert on sentiment drop of at least", 0.05, 2.0,
                                                        data["settings"]["sentiment_drop"], 0.05)
    quotes = prices.fetch_quotes(tuple(data["items"]))
    filings = {}
    for ticker, item in data["items"].items():
        found = try_fetch(f"Filings for {ticker}", events.fetch_filings, item["cik"])
        filings[ticker] = found or []
    alerts = watchlist.evaluate(data, quotes, filings, load_data())
    st.subheader("Alerts")
    if alerts:
        for ticker, message in alerts:
            st.warning(message)
    else:
        st.success("No alerts.")
    if st.button("Mark filings as seen"):
        for item in data["items"].values():
            item["last_seen"] = pd.Timestamp.today().date().isoformat()
        watchlist.save(data)
        st.rerun()
    rows = [{"Ticker": t, "Company": i["name"], "Price": quotes[t][0] if t in quotes else None,
             "Change %": quotes[t][1] if t in quotes else None, "Filings seen up to": i["last_seen"]}
            for t, i in data["items"].items()]
    st.dataframe(pd.DataFrame(rows), width="stretch", hide_index=True)
    removed = st.selectbox("Remove", [""] + list(data["items"]))
    if removed and st.button("Remove from watchlist"):
        watchlist.save(watchlist.remove(data, removed))
        st.rerun()
    if data["settings"] != saved_settings:
        watchlist.save(data)
    st.caption("Alerts are checked when this page opens. The app does not run in the background or send "
               "messages. The list is saved in a file next to the app, which a hosted app may lose on restart.")


def reports_page():
    st.header("Reports and export")
    company, ticker, cik = pick_any_company("report_company") or (None, None, None)
    if company is None:
        return
    df = load_data()
    mine = df[df.Company == company]
    summary_rows = None
    if not mine.empty:
        latest = mine.sort_values(["Year", "Quarter"]).iloc[-1]
        summary_rows = mine[(mine.Year == latest.Year) & (mine.Quarter == latest.Quarter) & (mine.Form == latest.Form)]
    statements = try_fetch("SEC financial data", fundamentals_module.fetch_statements, cik)
    quote = prices.fetch_quotes((ticker,)).get(ticker)
    watch = watchlist.load()
    alerts = [m for t, m in watchlist.evaluate(
        {"items": {ticker: {"name": company, "cik": cik, "last_seen": "9999"}}, "settings": watch["settings"]},
        {ticker: quote} if quote else {}, {}, df)]
    sections = export.company_brief(company, ticker, quote, summary_rows, statements, alerts)
    if not sections:
        st.info("There is nothing to put in a report for this company yet.")
        return
    try:
        st.download_button("Download brief (PDF)", export.to_pdf(f"{company} brief", sections),
                           file_name=f"{ticker}_brief.pdf", mime="application/pdf")
    except ImportError:
        st.info("Install fpdf2 to create PDF briefs.")
    sheets = {}
    if statements is not None and not statements.empty:
        sheets["Statements"] = statements.astype(float)
        sheets["Ratios"] = fundamentals_module.ratios(statements).astype(float)
    if summary_rows is not None:
        sheets["Filing summaries"] = summary_rows[["Form", "Period", "Section", "Label", "Score", "Summary"]]
    if sheets:
        st.download_button("Download data (Excel)", export.to_excel(sheets), file_name=f"{ticker}_data.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    if statements is not None and not statements.empty:
        latest_values = statements.iloc[:, -1]
        columns = st.columns(3)
        columns[0].metric("Revenue", money(latest_values["Revenue"]))
        columns[1].metric("Net income", money(latest_values["Net income"]))
        columns[2].metric("Free cash flow", money(latest_values["Free cash flow"]))
    st.caption("Briefs use the latest filing in this dashboard's data, SEC financials and Yahoo prices. "
               "Check important figures against the filings.")
