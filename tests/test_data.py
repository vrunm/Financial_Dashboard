import pandas as pd

from utils.data import (
    build_long_frame,
    clean_topics,
    highlight_topics,
    period_label,
    period_order,
    search_summaries,
    signed_score,
    word_frequencies,
)


def make_frames():
    summary = pd.DataFrame({"Company": ["Meta"], "Year": [2021], "Business": ["Users grow and risk is brisk."],
                            "Risk Factor": ["Rules <b>change</b>."]})
    cls = pd.DataFrame({"Company": ["Meta"], "Year": [2021], "Business": ["{'label': 'POSITIVE', 'score': 0.9}"],
                        "Risk Factor": ["{'label': 'NEGATIVE', 'score': 0.8}"]})
    top = pd.DataFrame({"Company": ["Meta"], "Year": [2021], "Business": ["[(4.0, 'users grow'), (1.0, 'ab1')]"],
                        "Risk Factor": ["[]"]})
    return summary, cls, top


def test_build_long_frame_signs_and_parses():
    df = build_long_frame(*make_frames())
    assert len(df) == 2
    by = df.set_index("Section")
    assert by.loc["Business", "Signed"] == 0.9
    assert by.loc["Risk Factor", "Signed"] == -0.8
    assert by.loc["Business", "Sector"] == "Technology"


def test_signed_score():
    assert signed_score("NEGATIVE", 0.5) == -0.5


def test_clean_topics_drops_numeric_and_short():
    topics = [(4.0, "users grow"), (1.0, "ab1"), (2.0, "it"), (3.0, "Users, Grow!")]
    assert clean_topics(topics) == [(4.0, "users grow")]


def test_highlight_uses_word_boundaries_and_escapes():
    out = highlight_topics("Brisk risk <b>x</b>", [(2.0, "risk")])
    assert out == "Brisk <mark class=\"topic\">risk</mark> &lt;b&gt;x&lt;/b&gt;"


def test_highlight_regex_chars_are_literal():
    assert highlight_topics("a.c abc", [(1.0, "a.c")]) == '<mark class="topic">a.c</mark> abc'


def test_word_frequencies_sums_scores():
    df = build_long_frame(*make_frames())
    assert word_frequencies(df).to_dict("records") == [{"Phrase": "users grow", "Score": 4.0}]


def test_search_is_literal_and_case_insensitive():
    df = build_long_frame(*make_frames())
    assert len(search_summaries(df, "RISK")) == 1
    assert len(search_summaries(df, "(")) == 0
    assert len(search_summaries(df, "")) == 0


def make_quarterly_frames():
    summary = pd.DataFrame({"Company": ["Meta", "Meta"], "Year": [2022, 2022], "Quarter": [1, 2],
                            "Legal Proceedings": ["Suits filed.", None]})
    cls = pd.DataFrame({"Company": ["Meta", "Meta"], "Year": [2022, 2022], "Quarter": [1, 2],
                        "Legal Proceedings": ["{'label': 'NEGATIVE', 'score': 0.7}", None]})
    top = pd.DataFrame({"Company": ["Meta", "Meta"], "Year": [2022, 2022], "Quarter": [1, 2],
                        "Legal Proceedings": ["[(2.0, 'suits filed')]", None]})
    return summary, cls, top


def test_quarterly_frame_has_period_and_drops_sections_without_text():
    df = build_long_frame(*make_quarterly_frames(), form="10-Q")
    assert df[["Form", "Year", "Quarter", "Period", "Signed"]].to_dict("records") == [
        {"Form": "10-Q", "Year": 2022, "Quarter": 1, "Period": "2022 Q1", "Signed": -0.7}]


def test_annual_frame_has_quarter_zero_and_year_period():
    df = build_long_frame(*make_frames())
    assert set(df.Quarter) == {0} and set(df.Period) == {"2021"} and set(df.Form) == {"10-K"}


def test_duplicate_filing_rows_are_collapsed():
    summary, cls, top = make_frames()
    doubled = [pd.concat([f, f], ignore_index=True) for f in (summary, cls, top)]
    assert len(build_long_frame(*doubled)) == 2


def test_period_label_and_order():
    assert period_label(2021, 0) == "2021" and period_label(2021, 3) == "2021 Q3"
    df = pd.concat([build_long_frame(*make_quarterly_frames(), form="10-Q"), build_long_frame(*make_frames())])
    assert period_order(df) == ["2021", "2022 Q1"]
