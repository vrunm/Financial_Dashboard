"""Recent SEC filings (8-K events included) and word-list tone scoring of release or transcript text.

Only caching uses Streamlit. The tone score is a simple word count, not the fine-tuned model used for 10-K
summaries, so treat it as a rough signal.
"""
import re

import streamlit as st

from utils import sec

ITEM_NAMES = {
    "1.01": "Entry into a material agreement", "1.02": "Termination of a material agreement",
    "1.03": "Bankruptcy or receivership", "2.01": "Completion of an acquisition or disposal",
    "2.02": "Results of operations (earnings release)", "2.03": "New direct financial obligation",
    "2.05": "Exit or restructuring costs", "2.06": "Material impairment",
    "3.01": "Listing notice or delisting", "3.02": "Unregistered sale of equity",
    "4.01": "Change of auditor", "4.02": "Financial statements should no longer be relied on",
    "5.01": "Change in control", "5.02": "Director or officer change",
    "5.03": "Change to bylaws or fiscal year", "5.07": "Shareholder vote results",
    "7.01": "Regulation FD disclosure", "8.01": "Other events", "9.01": "Financial statements and exhibits",
}
FORMS_SHOWN = ("8-K", "10-K", "10-Q", "S-3", "S-8", "DEF 14A", "4", "SC 13G", "SC 13D")

POSITIVE = frozenset("""achieve achieved achievement better beneficial boost breakthrough confident delivered
efficient enhance enhanced exceed exceeded excellent expand expanded gain gains growth healthy improve improved
improvement improving increase increased leading momentum opportunity outperform outperformed positive profitable
profitability progress record resilient robust solid stable strength strong strengthen strengthened success
successful surpass upside win""".split())
NEGATIVE = frozenset("""adverse challenge challenges challenging concern concerns decline declined declining decrease
decreased deteriorate deterioration difficult disappointing downturn drop dropped fail failed failure headwind
headwinds impairment inflationary lawsuit litigation loss losses lower negative pressure pressures recession risk
risks shortfall slowdown slowing softness uncertain uncertainty unfavorable volatile volatility weak weaker
weakness worse worsen""".split())
WORD = re.compile(r"[a-z']+")


def parse_filings(block, limit=60):
    """The 'recent' block of a submissions file -> list of dicts, newest first, for the forms in FORMS_SHOWN."""
    out = []
    items = block.get("items") or [""] * len(block["form"])
    for form, date, acc, doc, item in zip(block["form"], block["filingDate"], block["accessionNumber"],
                                          block["primaryDocument"], items):
        if form not in FORMS_SHOWN:
            continue
        codes = [c for c in item.split(",") if c]
        out.append({"form": form, "date": date, "accession": acc, "document": doc, "items": codes})
    return sorted(out, key=lambda f: f["date"], reverse=True)[:limit]


def filing_url(cik, filing):
    folder = sec.ARCHIVE_URL.format(cik=cik, accession=filing["accession"].replace("-", ""))
    return folder + filing["document"]


def describe_items(codes):
    return "; ".join(f"{c} {ITEM_NAMES.get(c, 'Other')}" for c in codes)


def fetch_filings(cik):
    return parse_filings(sec.fetch_submissions(cik)["filings"]["recent"])


def tone(text):
    """Word-list tone: {'positive', 'negative', 'words', 'score'}. The score runs from -1 to 1 and is None when
    no tone words are found."""
    words = WORD.findall(text.lower())
    pos = sum(w in POSITIVE for w in words)
    neg = sum(w in NEGATIVE for w in words)
    return {"positive": pos, "negative": neg, "words": len(words),
            "score": (pos - neg) / (pos + neg) if pos + neg else None}


def paragraph_tones(text, min_words=15):
    """[(paragraph, tone)] for paragraphs with enough words, in order. Paragraphs are separated by blank lines."""
    out = []
    for paragraph in re.split(r"\n\s*\n", text):
        paragraph = paragraph.strip()
        if len(paragraph.split()) >= min_words:
            out.append((paragraph, tone(paragraph)))
    return out


def split_call(text):
    """Split a transcript at the first question-and-answer marker: (prepared remarks, questions and answers).
    Returns the whole text and an empty string when no marker is found."""
    match = re.search(r"^.*\b(question[- ]and[- ]answer|q\s*&\s*a)\b.*$", text, re.IGNORECASE | re.MULTILINE)
    if not match:
        return text, ""
    return text[:match.start()], text[match.start():]


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def fetch_release_text(cik, accession):
    """Text of the first press-release exhibit (EX-99.x) of an 8-K, else of its main document. Raises on
    network errors."""
    from utils.edgar import html_to_text  # needs beautifulsoup4 and lxml

    folder = sec.ARCHIVE_URL.format(cik=cik, accession=accession.replace("-", ""))
    index = sec.get(folder + "index.json").json()
    names = [item["name"] for item in index["directory"]["item"]]
    exhibits = [n for n in names
                if re.search(r"(ex|exhibit)[-_]?99", n, re.IGNORECASE) and n.endswith((".htm", ".html"))]
    if not exhibits:
        raise ValueError("This filing has no press-release exhibit.")
    return html_to_text(sec.get(folder + exhibits[0]).content).strip()
