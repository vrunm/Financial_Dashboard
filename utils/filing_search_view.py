"""Streamlit pieces for searching filing text by words and meaning, and for cited answers."""
import os

import streamlit as st

from utils import answers, semantic, textsearch
from utils.market import escape_markdown


def read_settings():
    values = {}
    for name in answers.SETTINGS:
        value = os.environ.get(name)
        if not value:
            try:
                value = st.secrets.get(name)
            except FileNotFoundError:  # no secrets file at all
                value = None
        values[name] = value
    return values


@st.cache_resource(show_spinner=False, max_entries=4)
def _hybrid(frame):
    return semantic.Hybrid(textsearch.Index(frame), semantic.load_model().encode)


@st.cache_resource(show_spinner=False, max_entries=4)
def _words(frame):
    return textsearch.Index(frame)


@st.cache_resource(show_spinner=False)
def _stored_hybrid():
    return semantic.Hybrid(textsearch.build_index(), semantic.load_model().encode)


def find(frame, query, limit):
    """(passages, whether meaning was used). None means the stored filing text, which is prepared once and not
    reloaded on each search. Falls back to word matches if the model cannot be loaded."""
    try:
        hybrid = _stored_hybrid() if frame is None else _hybrid(frame)
        return hybrid.search(query, limit), True
    except Exception:  # a missing package or a failed download raises many error types
        words = textsearch.build_index() if frame is None else _words(frame)
        return words.search(query, limit), False


def search_and_ask(frame, key):
    query = st.text_input("Search or ask a question", placeholder="What could disrupt the supply chain?",
                          key=f"{key}_query")
    if not query.strip():
        st.caption("Passages are matched by words and by meaning, and each names its filing and section.")
        return
    limit = st.slider("Passages", 5, 30, 10, key=f"{key}_limit")
    with st.spinner("Searching (the first search prepares the text)"):
        results, by_meaning = find(frame, query, limit)
    if not by_meaning:
        st.warning("The meaning model could not be loaded, so these are word matches only.")
    if not results:
        st.info("No passage matched.")
        return
    answer_box(query, results, key)
    for r in results:
        st.markdown(f"**{r['Company']}** | {r['Form']} {r['Period']} | {r['Section']}")
        st.markdown(textsearch.highlight(r["Passage"], query), unsafe_allow_html=True)


def answer_box(question, passages, key):
    settings = read_settings()
    if not answers.enabled(settings):
        st.caption("Written answers are off. The owner can turn them on; see the README.")
        return
    password = st.text_input("Password for written answers", type="password", key=f"{key}_password")
    if not answers.password_ok(password, settings["ANSWERS_PASSWORD"]):
        if password:
            st.error("Wrong password.")
        return
    if not st.button("Answer with citations", key=f"{key}_ask"):
        return
    used = st.session_state.get("answers_used", 0)
    if used >= answers.MAX_QUESTIONS:
        st.info("This session has reached its limit of written answers.")
        return
    st.session_state["answers_used"] = used + 1
    try:
        with st.spinner("Writing an answer"):
            text, sources = answers.ask(question, passages, settings["ANTHROPIC_API_KEY"])
    except answers.AnswerError as err:
        st.error(str(err))
        return
    st.markdown(escape_markdown(text))
    for n, (title, quote) in enumerate(sources, 1):
        with st.expander(f"[{n}] {title}"):
            st.write(escape_markdown(quote))
    st.caption(f"Written by {answers.MODEL} from the passages below only. Check it against the filing.")
