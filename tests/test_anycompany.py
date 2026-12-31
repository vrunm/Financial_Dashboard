from types import SimpleNamespace as NS

import numpy as np
import pandas as pd

from utils import answers, filings, semantic, textsearch
from utils.edgar import Filing


def test_quarters_before_the_first_annual_report_are_dropped():
    listed = [Filing("10-Q", "2024-03-31", "a", 2024, 1), Filing("10-K", "2024-12-31", "b", 2024),
              Filing("10-Q", "2025-03-31", "c", 2025, 1)]
    assert [f.url for f in filings.usable(listed)] == ["c", "b"]


def test_filing_rows_match_the_search_columns_and_skip_empty_sections():
    rows = filings.rows("Acme", Filing("10-Q", "2025-03-31", "u", 2025, 1), {"Risk Factor": "x" * 50, "Other": ""})
    frame = pd.DataFrame(rows, columns=textsearch.FILING_COLUMNS)
    assert list(frame.Period) == ["2025 Q1"] and list(frame.Section) == ["Risk Factor"]


def fake_encode(texts):
    """Two dimensions: how much a text is about supply, and about law."""
    return np.array([[t.lower().count("supplier") + t.lower().count("shortage"), t.lower().count("court")]
                     for t in texts], dtype=float)


def test_meaning_search_finds_a_passage_that_shares_no_words():
    rows = [("Acme", "10-K", 2025, 0, "2025", "Legal Proceedings", "A court ruled on the matter last spring."),
            ("Acme", "10-K", 2025, 0, "2025", "Risk Factor", "A supplier may fail to deliver parts to us.")]
    index = textsearch.Index(pd.DataFrame(rows, columns=textsearch.FILING_COLUMNS))
    assert index.search("shortage") == []
    assert semantic.Hybrid(index, fake_encode).search("shortage", 1)[0]["Section"] == "Risk Factor"


def test_answers_stay_off_without_every_setting():
    full = {"ANSWERS_ENABLED": "true", "ANTHROPIC_API_KEY": "k", "ANSWERS_PASSWORD": "p"}
    assert answers.enabled(full)
    assert not answers.enabled({})
    for name in full:
        assert not answers.enabled({**full, name: None})
    assert answers.password_ok("p", "p") and not answers.password_ok("q", "p") and not answers.password_ok("", "")


def test_answer_marks_each_citation_and_lists_sources_once():
    cite = NS(title="Acme 10-K 2025, Risk Factor", cited_text="A supplier may fail.")
    blocks = [NS(type="thinking"), NS(type="text", text="Suppliers.", citations=[cite]),
              NS(type="text", text=" Again.", citations=[cite])]
    reply = NS(stop_reason="end_turn", content=blocks)
    sent = {}

    def create(**kwargs):
        sent.update(kwargs)
        return reply

    passage = {"Company": "Acme", "Form": "10-K", "Period": "2025", "Section": "Risk Factor", "Passage": "A supplier."}
    client = NS(beta=NS(messages=NS(create=create)))
    text, sources = answers.ask("What is the risk?", [passage], "k", client=client)
    assert text == "Suppliers. [1] Again. [1]" and sources == [(cite.title, cite.cited_text)]
    block = sent["messages"][0]["content"][0]
    assert block["type"] == "search_result" and block["citations"] == {"enabled": True}


def test_20f_filings_are_listed_without_any_10k():
    listed = [Filing("20-F", "2024-12-31", "a", 2024), Filing("20-F", "2025-12-31", "b", 2025)]
    assert [f.url for f in filings.usable(listed)] == ["b", "a"]
