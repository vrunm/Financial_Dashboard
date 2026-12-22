"""Filing text for search and comparison: ranked passage search with citations, and redlines between two texts.

The search ranks passages with BM25 on word matches. It does not understand meaning, so a passage that uses
different words for the same idea will not be found. No Streamlit calls except the cache decorator.
"""
import difflib
import html
import math
import os
import re
from collections import Counter

import pandas as pd
import streamlit as st

import utils.config as config
from utils.data import period_label
from utils.theme import NEGATIVE_TINT, POSITIVE_TINT

TOKEN = re.compile(r"[a-z0-9][a-z0-9'-]*")
STOP = frozenset("""a an and are as at be been but by for from has have in into is it its of on or that the their
this to was were which will with our we not may such these those than also can could would should any all other
more most""".split())
SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9“\"(])")
FILING_COLUMNS = ["Company", "Form", "Year", "Quarter", "Period", "Section", "Text"]


def tokens(text):
    return [w for w in TOKEN.findall(text.lower()) if w not in STOP and len(w) > 1]


def sentences(text):
    return [s.strip() for s in SENTENCE.split(re.sub(r"\s+", " ", text).strip()) if s.strip()]


def passages(text, size=600):
    """Chunks of whole sentences of about `size` characters."""
    chunks, current = [], ""
    for sentence in sentences(text):
        if current and len(current) + len(sentence) > size:
            chunks.append(current)
            current = ""
        current = f"{current} {sentence}".strip()
    if current:
        chunks.append(current)
    return chunks


def _long_rows(frame, form, sections):
    """Raw filing text, one row per (company, year, quarter, section)."""
    keys = [c for c in ("Company", "Year", "Quarter") if c in frame]
    rows = []
    for record in frame.fillna("").to_dict("records"):
        for section in sections:
            text = str(record.get(section, ""))
            if len(text) >= 40:
                quarter = int(record.get("Quarter", 0)) if "Quarter" in keys else 0
                year = int(record["Year"])
                rows.append((record["Company"], form, year, quarter, period_label(year, quarter), section, text))
    return rows


@st.cache_data(show_spinner=False)
def load_filing_text():
    """All available filing text: the 2017-2021 full 10-K items plus the raw 10-K and 10-Q downloads. When the
    same section appears twice, the longer text is kept."""
    rows = []
    if os.path.exists(config.FULL_TEXT_CSV):
        full = pd.read_csv(config.FULL_TEXT_CSV).rename(columns={"Reporting_Date": "Year"})
        for item_name, item in config.TENK_ITEMS.items():
            if item in full:
                full[item_name] = full[item]
        rows += _long_rows(full, "10-K", list(config.TENK_ITEMS))
    raw = ((config.RAW_10K_CSV, "10-K", config.TENK_ITEMS), (config.RAW_10Q_CSV, "10-Q", config.TENQ_ITEMS))
    for path, form, items in raw:
        if os.path.exists(path):
            rows += _long_rows(pd.read_csv(path), form, list(items))
    frame = pd.DataFrame(rows, columns=FILING_COLUMNS)
    frame = frame.assign(Length=frame.Text.str.len()).sort_values("Length", ascending=False)
    keys = ["Company", "Form", "Year", "Quarter", "Section"]
    return frame.drop_duplicates(keys).drop(columns="Length").sort_values(keys).reset_index(drop=True)


class Index:
    """BM25 over passages. Each passage keeps the citation fields of the row it came from."""

    def __init__(self, frame, size=600, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.meta, self.counts = [], []
        for row in frame.itertuples():
            for chunk in passages(row.Text, size):
                self.meta.append({"Company": row.Company, "Form": row.Form, "Period": row.Period,
                                  "Section": row.Section, "Passage": chunk})
                self.counts.append(Counter(tokens(chunk)))
        self.lengths = [sum(c.values()) for c in self.counts]
        self.average = sum(self.lengths) / len(self.lengths) if self.lengths else 0.0
        document_frequency = Counter(word for c in self.counts for word in c)
        n = len(self.counts)
        self.idf = {w: math.log(1 + (n - df + 0.5) / (df + 0.5)) for w, df in document_frequency.items()}

    def _scores(self, query):
        """[(score, position)] of the passages sharing a word with the query, best first."""
        words = set(tokens(query))
        scored = []
        for i, counts in enumerate(self.counts):
            score = 0.0
            for word in words:
                tf = counts.get(word, 0)
                if tf:
                    norm = tf + self.k1 * (1 - self.b + self.b * self.lengths[i] / self.average)
                    score += self.idf[word] * tf * (self.k1 + 1) / norm
            if score > 0:
                scored.append((score, i))
        scored.sort(reverse=True)
        return scored

    def ranked(self, query):
        return [i for _, i in self._scores(query)]

    def search(self, query, limit=10):
        """Best passages first, each a dict with the citation fields, the passage and a score."""
        return [{**self.meta[i], "Score": round(score, 2)} for score, i in self._scores(query)[:limit]]


@st.cache_resource(show_spinner=False)
def build_index():
    return Index(load_filing_text())


def highlight(passage, query):
    """HTML-safe passage with the query words marked."""
    words = sorted(set(tokens(query)), key=len, reverse=True)
    escaped = html.escape(passage)
    if not words:
        return escaped
    pattern = re.compile(r"\b(" + "|".join(re.escape(html.escape(w)) for w in words) + r")\b", re.IGNORECASE)
    return pattern.sub(r"<mark>\1</mark>", escaped)


def diff_sentences(old, new):
    """(added, removed, similarity): sentences only in `new`, only in `old`, and the 0-1 similarity of the two."""
    a, b = sentences(old), sentences(new)
    matcher = difflib.SequenceMatcher(None, a, b, autojunk=False)
    added, removed = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag in ("replace", "delete"):
            removed += a[i1:i2]
        if tag in ("replace", "insert"):
            added += b[j1:j2]
    return added, removed, matcher.ratio()


def redline_html(old, new):
    """HTML with words only in `old` struck through and words only in `new` underlined."""
    a, b = html.escape(re.sub(r"\s+", " ", old)).split(" "), html.escape(re.sub(r"\s+", " ", new)).split(" ")
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            out.append(" ".join(b[j1:j2]))
            continue
        if tag in ("replace", "delete"):
            out.append(f"<del style='background:{NEGATIVE_TINT}'>" + " ".join(a[i1:i2]) + "</del>")
        if tag in ("replace", "insert"):
            out.append(f"<ins style='background:{POSITIVE_TINT};text-decoration:none'>" + " ".join(b[j1:j2]) + "</ins>")
    return " ".join(out)
