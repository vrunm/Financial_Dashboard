"""Comparing a filing with the one before it. No Streamlit calls."""
import re

import pandas as pd

from utils.data import clean_topics

MIN_TEXT_LENGTH = 20
MAX_LENGTH_RATIO = 5
MAX_TERM_WORDS = 3
# Single words that appear all over any filing and are not topics.
FILLER_TERMS = frozenset("""addition also continue continued current date following future generally include included
includes including item may part period result subject well within work years""".split())


def previous_key(year, quarter):
    """(year, quarter) of the period just before. 10-Qs cover Q1-Q3, so Q1 follows last year's Q3."""
    if quarter == 0:
        return year - 1, 0
    if quarter == 1:
        return year - 1, 3
    return year, quarter - 1


def filing_rows(df, company, form, year, quarter):
    return df[(df.Company == company) & (df.Form == form) & (df.Year == year) & (df.Quarter == quarter)]


def sentiment_changes(current, previous):
    """{section: change in signed score} for sections present in both filings."""
    before = dict(zip(previous.Section, previous.Signed))
    return {row.Section: row.Signed - before[row.Section] for row in current.itertuples() if row.Section in before}


def _phrases(rows):
    """{lowercase phrase: best score} over all rows."""
    best = {}
    for topics in rows.Topics:
        for score, phrase in clean_topics(topics):
            key = phrase.lower()
            best[key] = max(score, best.get(key, 0))
    return best


def keyword_changes(current, previous, top_n=10):
    """(new, dropped) keyword phrases, highest score first."""
    now, before = _phrases(current), _phrases(previous)

    def only_in(a, b):
        return sorted((p for p in a if p not in b), key=lambda p: (-a[p], p))[:top_n]

    return only_in(now, before), only_in(before, now)


def comparable_sections(current_text, previous_text, sections):
    """Split sections into (comparable, skipped) using the extracted full text of both filings.

    A section is skipped when either side is missing or one is over MAX_LENGTH_RATIO times longer than the
    other, which in this dataset means the extraction kept only a stub.
    """
    comparable, skipped = [], []
    for section in sections:
        a, b = current_text.get(section, ""), previous_text.get(section, "")
        short, long = sorted([len(a), len(b)])
        ok = short >= MIN_TEXT_LENGTH and long <= short * MAX_LENGTH_RATIO
        (comparable if ok else skipped).append(section)
    return comparable, skipped


def count_term(term, text):
    """Whole-word, case-insensitive occurrences."""
    return len(re.findall(rf"(?<!\w){re.escape(term)}(?!\w)", text, re.IGNORECASE))


def mention_counts(current, previous, current_text, previous_text, sections, top_n=15):
    """Mentions in the full text of both filings for short keyword phrases taken from either summary."""
    terms = {p for p in {**_phrases(current), **_phrases(previous)}
             if len(p.split()) <= MAX_TERM_WORDS and p not in FILLER_TERMS}
    now = " \n ".join(current_text[s] for s in sections)
    before = " \n ".join(previous_text[s] for s in sections)
    rows = []
    for term in terms:
        a, b = count_term(term, now), count_term(term, before)
        if a or b:
            rows.append((term, a, b, a - b))
    out = pd.DataFrame(rows, columns=["Topic", "Mentions", "Previous", "Change"])
    return out.sort_values(["Mentions", "Previous", "Topic"], ascending=[False, False, True]).head(top_n)
