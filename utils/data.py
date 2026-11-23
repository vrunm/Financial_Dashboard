"""Loading and shaping the dashboard data. No Streamlit calls except the cache decorator."""
import ast
import html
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


def build_long_frame(summary_df, classification_df, topic_df):
    """One row per (company, year, section) with summary, sentiment and topics."""
    sections = [c for c in summary_df.columns if c not in ID_COLUMNS]
    keys = ID_COLUMNS

    summary = summary_df.melt(id_vars=keys, value_vars=sections, var_name="Section", value_name="Summary")
    sentiment = classification_df.melt(id_vars=keys, value_vars=sections, var_name="Section", value_name="Sentiment")
    topics = topic_df.melt(id_vars=keys, value_vars=sections, var_name="Section", value_name="Topics")

    df = summary.merge(sentiment, on=keys + ["Section"]).merge(topics, on=keys + ["Section"])
    parsed = df["Sentiment"].map(parse_literal)
    df["Label"] = parsed.map(lambda d: d["label"])
    df["Score"] = parsed.map(lambda d: float(d["score"]))
    df["Signed"] = [signed_score(lab, sc) for lab, sc in zip(df["Label"], df["Score"])]
    df["Topics"] = df["Topics"].map(parse_literal)
    df["Sector"] = df["Company"].map(config.SECTORS).fillna("Other")
    df["Section"] = pd.Categorical(df["Section"], categories=sections, ordered=True)
    return df.drop(columns="Sentiment")


@st.cache_data(show_spinner=False)
def load_data():
    summary = pd.read_csv(config.SUMMARIZED_CSV)
    classification = pd.read_csv(config.CLASSIFIED_CSV)
    topics = pd.read_csv(config.TOPIC_EXTRACTED_CSV)
    return build_long_frame(summary, classification, topics)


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
