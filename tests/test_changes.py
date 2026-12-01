import pandas as pd

from utils.changes import (
    comparable_sections,
    count_term,
    keyword_changes,
    mention_counts,
    previous_key,
    sentiment_changes,
)


def rows(signed, topics):
    return pd.DataFrame({"Section": list(signed), "Signed": list(signed.values()), "Topics": topics})


def test_previous_key():
    assert previous_key(2021, 0) == (2020, 0)
    assert previous_key(2021, 1) == (2020, 3)
    assert previous_key(2021, 3) == (2021, 2)


def test_sentiment_changes_only_shared_sections():
    current = rows({"Business": 0.9, "Risk Factor": -0.6}, [[], []])
    previous = rows({"Business": 0.5}, [[]])
    assert sentiment_changes(current, previous) == {"Business": 0.9 - 0.5}


def test_keyword_changes():
    current = rows({"Business": 0}, [[(4.0, "cloud growth"), (2.0, "china")]])
    previous = rows({"Business": 0}, [[(3.0, "China"), (1.0, "tariffs")]])
    assert keyword_changes(current, previous) == (["cloud growth"], ["tariffs"])


def test_count_term_whole_words_only():
    assert count_term("risk", "Risk, brisk risks (risk)") == 2


def test_comparable_sections_skips_stubs_and_missing():
    now = {"a": "x" * 100, "b": "x" * 1000, "c": "x" * 100}
    before = {"a": "y" * 120, "b": "y" * 30}
    assert comparable_sections(now, before, ["a", "b", "c"]) == (["a"], ["b", "c"])


def test_mention_counts():
    current = rows({"s": 0}, [[(2.0, "china"), (9.0, "a very long keyword phrase")]])
    previous = rows({"s": 0}, [[(1.0, "tariffs")]])
    out = mention_counts(current, previous, {"s": "China and China"}, {"s": "tariffs in China"}, ["s"])
    assert out.to_dict("records") == [
        {"Topic": "china", "Mentions": 2, "Previous": 1, "Change": 1},
        {"Topic": "tariffs", "Mentions": 0, "Previous": 1, "Change": -1},
    ]
