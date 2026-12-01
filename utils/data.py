"""Loading and shaping the dashboard data. No Streamlit calls except the cache decorator."""
import ast
import html
import os
import re

import pandas as pd
import streamlit as st

import utils.config as config

ID_COLUMNS = ["Company", "Year"]


def parse_literal(value):
    """Parse a Python-literal cell (dict or list of tuples) without using eval."""
    return ast.literal_eval(value)


def signed_score(label, score):
    return score if label == "POSITIVE" else -score


def period_label(year, quarter):
    return f"{year}" if quarter == 0 else f"{year} Q{quarter}"


def build_long_frame(summary_df, classification_df, topic_df, form="10-K"):
    """One row per (company, year, quarter, section) with summary, sentiment and topics.

    A 10-K frame has no Quarter column and gets Quarter 0. Sections with no text are dropped.
    """
    keys = ID_COLUMNS + (["Quarter"] if "Quarter" in summary_df else [])
    sections = [c for c in summary_df.columns if c not in keys]
    frames = [f.drop_duplicates(subset=keys, keep="last") for f in (summary_df, classification_df, topic_df)]

    summary, sentiment, topics = (
        f.melt(id_vars=keys, value_vars=sections, var_name="Section", value_name=name)
        for f, name in zip(frames, ["Summary", "Sentiment", "Topics"])
    )
    df = summary.merge(sentiment, on=keys + ["Section"]).merge(topics, on=keys + ["Section"])
    df = df[df["Summary"].notna() & df["Sentiment"].notna() & df["Topics"].notna()].copy()
    if "Quarter" not in df:
        df["Quarter"] = 0
    parsed = df["Sentiment"].map(parse_literal)
    df["Label"] = parsed.map(lambda d: d["label"])
    df["Score"] = parsed.map(lambda d: float(d["score"]))
    df["Signed"] = [signed_score(lab, sc) for lab, sc in zip(df["Label"], df["Score"])]
    df["Topics"] = df["Topics"].map(parse_literal)
    df["Sector"] = df["Company"].map(config.SECTORS).fillna("Other")
    df["Form"] = form
    df["Year"] = df["Year"].astype(int)
    df["Quarter"] = df["Quarter"].astype(int)
    df["Period"] = [period_label(y, q) for y, q in zip(df["Year"], df["Quarter"])]
    df["Section"] = pd.Categorical(df["Section"], categories=sections, ordered=True)
    return df.drop(columns="Sentiment")


def read_frame(summary_path, classification_path, topic_path, form):
    return build_long_frame(
        pd.read_csv(summary_path), pd.read_csv(classification_path), pd.read_csv(topic_path), form
    )


@st.cache_data(show_spinner=False)
def load_data():
    """10-K rows and, when the 10-Q CSVs exist, 10-Q rows. Sections are ordered 10-K first, then 10-Q only ones."""
    frames = [read_frame(config.SUMMARIZED_CSV, config.CLASSIFIED_CSV, config.TOPIC_EXTRACTED_CSV, "10-K")]
    if os.path.exists(config.SUMMARIZED_10Q_CSV):
        frames.append(read_frame(config.SUMMARIZED_10Q_CSV, config.CLASSIFIED_10Q_CSV,
                                 config.TOPIC_EXTRACTED_10Q_CSV, "10-Q"))
    categories = list(dict.fromkeys(c for f in frames for c in f["Section"].cat.categories))
    df = pd.concat([f.astype({"Section": object}) for f in frames], ignore_index=True)
    df["Section"] = pd.Categorical(df["Section"], categories=categories, ordered=True)
    return df


@st.cache_data(show_spinner=False)
def load_full_text():
    """{(company, year): {section: text}} for the 10-K filings that have full item text."""
    if not os.path.exists(config.FULL_TEXT_CSV):
        return {}
    raw = pd.read_csv(config.FULL_TEXT_CSV).fillna("")
    return {
        (row["Company"], int(row["Reporting_Date"])): {
            name: str(row[item]) for name, item in config.TENK_ITEMS.items()
        }
        for row in raw.to_dict("records")
    }


def clean_topics(topics, min_len=4):
    """Drop numeric/short phrases, strip punctuation, dedupe keeping the best score."""
    best = {}
    for score, phrase in topics:
        if re.search(r"\d", phrase):
            continue
        cleaned = re.sub(r"[^\w\s]", "", phrase).strip()
        if len(cleaned) < min_len:
            continue
        key = cleaned.lower()
        if key not in best or score > best[key][0]:
            best[key] = (score, cleaned)
    return sorted(best.values(), key=lambda t: -t[0])


def highlight_topics(text, topics, show_score=False):
    """Return HTML-safe text with topic phrases highlighted (whole words, case-insensitive)."""
    phrases = {phrase.lower(): score for score, phrase in topics}
    escaped = html.escape(text)
    if not phrases:
        return escaped
    ordered = sorted(phrases, key=len, reverse=True)
    pattern = re.compile(r"\b(" + "|".join(re.escape(html.escape(p)) for p in ordered) + r")\b", re.IGNORECASE)

    def repl(match):
        word = match.group(0)
        badge = ""
        if show_score:
            score = phrases[html.unescape(word).lower()]
            badge = f'<span class="topic-score">{score:.1f}</span>'
        return f'<mark class="topic">{word}{badge}</mark>'

    return pattern.sub(repl, escaped)


def word_frequencies(df, top_n=20):
    """Aggregate topic phrase scores over the given rows."""
    totals = {}
    for topics in df["Topics"]:
        for score, phrase in clean_topics(topics):
            key = phrase.lower()
            totals[key] = totals.get(key, 0) + score
    out = pd.DataFrame(sorted(totals.items(), key=lambda kv: -kv[1])[:top_n], columns=["Phrase", "Score"])
    return out


def search_summaries(df, query):
    query = query.strip()
    if not query:
        return df.iloc[0:0]
    return df[df["Summary"].str.contains(re.escape(query), case=False, na=False)]


def period_order(df):
    """Period labels in chronological order."""
    return list(df.drop_duplicates("Period").sort_values(["Year", "Quarter"])["Period"])
