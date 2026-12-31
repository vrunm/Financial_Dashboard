"""Fetch 10-K, 10-Q and 20-F filings from SEC EDGAR and split them into items. Needs `requests` and `beautifulsoup4`."""
import os
import re
import time
import warnings
from dataclasses import dataclass

import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

SUBMISSIONS_URL = "https://data.sec.gov/submissions/"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/"
MIN_INTERVAL = 0.15  # EDGAR allows 10 requests/second

BLOCK_TAGS = ["div", "p", "tr", "br", "li", "table", "h1", "h2", "h3", "h4", "h5", "h6"]
PART_RE = re.compile(r"^[ \t]*part\s+(iv|i{1,3})\b", re.IGNORECASE | re.MULTILINE)
ITEM_RE = re.compile(
    r"^[ \t]*(?:part\s+(?:iv|i{1,3})[\s.,:\-–—]+)?item\s+(\d{1,2}[A-C]?)\b", re.IGNORECASE | re.MULTILINE
)
# The number of a 20-F item, ignoring a sub-item letter: "Item 5", "Item 5A" and "Item 5.A" all belong to Item 5.
ITEM_20F_RE = re.compile(r"^[ \t]*item\s+(\d{1,2})(?:\.?[A-K])?\b", re.IGNORECASE | re.MULTILINE)
RISK_20F_RE = re.compile(r"^[ \t]*(?:item\s+3[ \t.]*)?d[.\s]\s*risk\s+factors", re.IGNORECASE | re.MULTILINE)
ANNUAL_FORMS = ("10-K", "20-F")
# Items 3, 4 and 5 of a real 20-F are each longer than this. Less means a heading was missed or only indexed.
MIN_20F_CHARS = 5_000
FULL_DOCUMENT = "Full document"


@dataclass(frozen=True)
class Filing:
    form: str
    report_date: str  # YYYY-MM-DD
    url: str
    year: int = 0  # fiscal year, filled by assign_periods
    quarter: int = 0  # 1-3 for a 10-Q, 0 for an annual report


class EdgarClient:
    def __init__(self, user_agent=None):
        user_agent = user_agent or os.environ.get("SEC_USER_AGENT")
        if not user_agent:
            raise SystemExit('Set SEC_USER_AGENT to "Your Name your@email.com"; SEC EDGAR rejects anonymous requests.')
        self.session = requests.Session()
        self.session.headers["User-Agent"] = user_agent
        self._last = 0.0

    def get(self, url):
        for attempt in range(5):
            wait = MIN_INTERVAL - (time.monotonic() - self._last)
            if wait > 0:
                time.sleep(wait)
            self._last = time.monotonic()
            try:
                resp = self.session.get(url, timeout=60)
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 4:
                    raise
                time.sleep(2 ** attempt)
                continue
            if resp.status_code in (429, 500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            resp.raise_for_status()
            return resp
        resp.raise_for_status()

    def list_filings(self, cik, since="2016-01-01", forms=("10-K", "10-Q")):
        """All filings of `forms` reported on or after `since`, with fiscal periods assigned."""
        main = self.get(f"{SUBMISSIONS_URL}CIK{cik:010d}.json").json()
        blocks = [main["filings"]["recent"]]
        for extra in main["filings"]["files"]:
            if extra["filingTo"] >= since:
                blocks.append(self.get(SUBMISSIONS_URL + extra["name"]).json())
        filings = []
        for block in blocks:
            for form, date, acc, doc in zip(block["form"], block["reportDate"], block["accessionNumber"],
                                            block["primaryDocument"]):
                if form in forms and date >= since:
                    url = f"{ARCHIVE_URL}{cik}/{acc.replace('-', '')}/{doc}"
                    filings.append(Filing(form, date, url))
        return assign_periods(filings)


def assign_periods(filings):
    """Set fiscal year and quarter. A 10-K's year is the year of its period end.

    A 20-F is an annual report like a 10-K.
    A 10-Q belongs to the fiscal year of the next 10-K, and its quarter is its rank after the previous 10-K.
    """
    ordered = sorted(filings, key=lambda f: f.report_date)
    annuals = [f for f in ordered if f.form in ANNUAL_FORMS]
    out = []
    for i, f in enumerate(ordered):
        if f.form in ANNUAL_FORMS:
            out.append(Filing(f.form, f.report_date, f.url, int(f.report_date[:4])))
            continue
        prev = max((a.report_date for a in annuals if a.report_date < f.report_date), default="")
        nxt = min((a for a in annuals if a.report_date > f.report_date), key=lambda a: a.report_date, default=None)
        quarter = sum(1 for q in ordered[: i + 1] if q.form == "10-Q" and q.report_date > prev)
        if nxt is not None:
            year = int(nxt.report_date[:4])
        elif prev:
            year = int(prev[:4]) + 1
        else:
            continue
        out.append(Filing(f.form, f.report_date, f.url, year, quarter))
    return out


def html_to_text(markup):
    """Visible text of a filing, one line per block element and one space between table cells."""
    soup = BeautifulSoup(markup, "lxml")
    for tag in soup.find_all(["script", "style", "ix:header"]):
        tag.decompose()
    for tag in soup.find_all(style=re.compile(r"display:\s*none", re.IGNORECASE)):
        tag.decompose()
    for tag in soup.find_all(["td", "th"]):
        tag.append(" ")
    for tag in soup.find_all(BLOCK_TAGS):
        tag.insert_before("\n")
        tag.append("\n")
    return soup.get_text().replace("\xa0", " ")


def split_items(text):
    """Map (part, item) -> section text. Where an item is found more than once (a table of contents entry and
    the real section) the longest candidate wins."""
    parts = [(m.start(), m.group(1).upper()) for m in PART_RE.finditer(text)]
    heads = [(m.start(), m.group(1).upper()) for m in ITEM_RE.finditer(text)]
    sections = {}
    for i, (pos, item) in enumerate(heads):
        end = heads[i + 1][0] if i + 1 < len(heads) else len(text)
        part = next((p for start, p in reversed(parts) if start <= pos), "I")
        key = (part, item)
        body = text[pos:end]
        if len(body) > len(sections.get(key, "")):
            sections[key] = body
    return sections


def clean(section, limit):
    return re.sub(r"\s+", " ", section).strip()[:limit]


def extract_filing(client, filing, columns, limit=6000):
    """One row of cleaned section text for a filing. `columns` maps column name -> (part, item) for a 10-Q
    or -> item for a 10-K (the part is then ignored)."""
    sections = split_items(html_to_text(client.get(filing.url).content))
    by_item = {}
    for (part, item), body in sections.items():
        if len(body) > len(by_item.get(item, "")):
            by_item[item] = body
    row = {}
    for name, spec in columns.items():
        if filing.form == "10-Q":
            row[name] = clean(sections.get(spec, ""), limit)
        else:
            row[name] = clean(by_item.get(spec, ""), limit)
    return row


def items_20f(text):
    """{item number: text}. Headings of one item that follow each other (its sub-items, or a repeated page header)
    are one run, and the longest run wins over the table of contents."""
    runs = []
    for m in ITEM_20F_RE.finditer(text):
        if not runs or runs[-1][0] != m.group(1):
            runs.append((m.group(1), m.start()))
    items = {}
    for i, (number, start) in enumerate(runs):
        body = text[start:runs[i + 1][1] if i + 1 < len(runs) else len(text)]
        if len(body) > len(items.get(number, "")):
            items[number] = body
    return items


def sections_20f(text, columns, limit, full_limit):
    """{name: text} of a 20-F. `columns` maps a name to its item number. Risk factors start at Item 3D.

    Some companies file their own annual report with a table saying where each item is, instead of item headings.
    When Item 3, 4 or 5 is missing or tiny, the whole document is returned as one section.
    """
    items = items_20f(text)
    if any(len(items.get(number, "")) < MIN_20F_CHARS for number in ("3", "4", "5")):
        return {FULL_DOCUMENT: clean(text, full_limit)}
    risk = RISK_20F_RE.search(items["3"])
    if risk:
        items["3"] = items["3"][risk.start():]
    return {name: clean(items.get(number, ""), limit) for name, number in columns.items()}
