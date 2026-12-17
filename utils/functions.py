import html

import altair as alt
import streamlit as st

from utils.changes import (
    comparable_sections,
    filing_rows,
    keyword_changes,
    mention_counts,
    previous_key,
    sentiment_changes,
)
from utils.data import (
    clean_topics,
    highlight_topics,
    load_full_text,
    period_label,
    period_order,
    word_frequencies,
)

POSITIVE = "#1C8C5E"
NEGATIVE = "#D13438"

STYLE = """
<style>
mark.topic {background:#BFDBFA;border-radius:.33rem;padding:1.5px 3px;color:inherit;}
mark.topic .topic-score {font-size:12px;padding-left:6px;opacity:.5;}
.sentiment-badge {display:inline-block;min-width:100px;color:#fff;font-size:14px;border-radius:4px;
  padding:8px 12px;text-align:center;}
.section-title {color:#0B63CE;margin-top:1.2rem;}
</style>
"""


def sentiment_badge(label):
    color = POSITIVE if label == "POSITIVE" else NEGATIVE
    return f'<span class="sentiment-badge" style="background:{color}">{html.escape(label)}</span>'


def show_section(row, show_topics, show_score, change=None):
    st.markdown(f"<h4 class='section-title'>{html.escape(str(row.Section))}</h4>", unsafe_allow_html=True)
    if show_topics:
        body = highlight_topics(row.Summary, clean_topics(row.Topics), show_score)
    else:
        body = html.escape(row.Summary)
    st.markdown(f"<p style='text-align: justify;'>{body}</p>", unsafe_allow_html=True)
    left, right = st.columns(2)
    left.markdown(sentiment_badge(row.Label), unsafe_allow_html=True)
    right.markdown(f"<h5 style='text-align: right;'>{row.Score:.3f}</h5>", unsafe_allow_html=True)
    if change is not None:
        # Adding 0.0 turns a rounded -0.0 into 0.0, so tiny changes don't show as "-0.00".
        st.caption(f"Signed sentiment change from previous period: {round(change, 2) + 0.0:+.2f}")


def show_grouped(rows, changes, show_topics, show_score):
    """Positive and negative sections side by side, strongest first."""
    groups = [("Positive", "POSITIVE"), ("Negative", "NEGATIVE")]
    for column, (title, label) in zip(st.columns(2), groups):
        with column:
            st.subheader(f"{title} sections")
            group = rows[rows.Label == label].sort_values("Score", ascending=False)
            if group.empty:
                st.caption("None")
            for row in group.itertuples():
                show_section(row, show_topics, show_score, changes.get(row.Section))


def show_mentions(rows, previous, company, year, sections):
    texts = load_full_text()
    now, before = texts.get((company, year)), texts.get((company, year - 1))
    if now is None or before is None:
        st.caption("Mention counts need the full filing text for both years, which is not available here.")
        return
    comparable, skipped = comparable_sections(now, before, sections)
    if skipped:
        st.caption("Left out of the counts because the text is missing or very different in length: "
                   + ", ".join(skipped))
    if not comparable:
        return
    if all(now[s] == before[s] for s in comparable):
        st.warning("The source text for these sections is identical in both years. This may be a data "
                   "extraction error, so don't read it as no change.")
    counts = mention_counts(rows[rows.Section.isin(comparable)], previous[previous.Section.isin(comparable)],
                            now, before, comparable)
    if counts.empty:
        st.caption("No keyword mentions found.")
        return
    st.dataframe(counts, width="stretch", hide_index=True)
    st.caption("Topics are keyword phrases of up to three words from either year's summaries, counted as exact "
               "whole words in the full text. Plurals and synonyms are counted separately.")


def show_changes(rows, previous, company, form, year, quarter, sections):
    previous_period = period_label(*previous_key(year, quarter))
    st.markdown(f"#### Keyword changes vs {previous_period}")
    # Only sections present in both filings, so a missing section does not look like a topic change.
    shared = set(rows.Section) & set(previous.Section)
    new, dropped = keyword_changes(rows[rows.Section.isin(shared)], previous[previous.Section.isin(shared)])
    left, right = st.columns(2)
    for column, title, phrases in [(left, "New in this period", new), (right, "No longer present", dropped)]:
        column.markdown(f"**{title}**")
        column.markdown("\n".join(f"- {p}" for p in phrases) or "None")
    st.caption("Based on keywords from the generated summaries, so wording differences also show up here.")
    if form == "10-K":
        st.markdown(f"#### Topic mentions vs {previous_period}")
        show_mentions(rows, previous, company, year, [s for s in sections if s in shared])


def summary_markdown(rows, company, period, form):
    lines = [f"# {company} - {period} ({form})", ""]
    for row in rows.itertuples():
        lines += [f"## {row.Section}", row.Summary, "", f"Sentiment: {row.Label} ({row.Score:.3f})", ""]
    return "\n".join(lines)


def display_summary(df, sections, company, form, period, show_topics, show_score, grouped=False):
    st.markdown(STYLE, unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    col1.markdown(f"### Company\n##### {company}")
    col2.markdown(f"<div style='text-align:right'><h3>{html.escape(form)}</h3><h5>{html.escape(period)}</h5></div>",
                  unsafe_allow_html=True)

    rows = df[(df.Company == company) & (df.Form == form) & (df.Period == period)
              & (df.Section.isin(sections))].sort_values("Section")
    if rows.empty:
        st.info("No data for this selection.")
        return
    year, quarter = int(rows.Year.iloc[0]), int(rows.Quarter.iloc[0])
    previous = filing_rows(df, company, form, *previous_key(year, quarter))
    previous = previous[previous.Section.isin(sections)]
    changes = sentiment_changes(rows, previous)

    avg = rows.Signed.mean()
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Average sentiment", f"{avg:+.2f}")
    if changes:
        # Compare like with like: only the sections both filings have.
        delta = sum(changes.values()) / len(changes)
        m2.metric("Change vs previous", f"{round(delta, 2) + 0.0:+.2f}",
                  help=f"Mean change over the {len(changes)} section(s) present in both periods.")
    else:
        m2.metric("Change vs previous", "N/A", help="There is no data for the period just before this one.")
    m3.metric("Positive sections", int((rows.Label == "POSITIVE").sum()))
    m4.metric("Negative sections", int((rows.Label == "NEGATIVE").sum()))
    st.download_button("Download summary (Markdown)", summary_markdown(rows, company, period, form),
                       file_name=f"{company}_{form}_{period}_summary.md".replace(" ", "_"))
    if changes:
        with st.expander("Changes from the previous period"):
            show_changes(rows, previous, company, form, year, quarter, sections)
    if grouped:
        st.caption("Each section is grouped by the sentiment model's label for its whole summary. "
                   "These are not individual positive or negative points.")
        show_grouped(rows, changes, show_topics, show_score)
        return
    for row in rows.itertuples():
        show_section(row, show_topics, show_score, changes.get(row.Section))


def sentiment_trend_chart(df, color_field="Company"):
    data = df.groupby([color_field, "Period"], as_index=False).Signed.mean()
    return (alt.Chart(data).mark_line(point=True)
            .encode(x=alt.X("Period:O", sort=period_order(df), title=None),
                    y=alt.Y("Signed:Q", title="Mean signed sentiment", scale=alt.Scale(domain=[-1, 1])),
                    color=color_field, tooltip=[color_field, "Period", alt.Tooltip("Signed:Q", format="+.2f")])
            .properties(height=380))


def sentiment_heatmap(df):
    sections = [c for c in df.Section.cat.categories if c in set(df.Section)]
    data = df[["Section", "Period", "Label", "Score", "Signed"]]  # the Topics lists can't be sent to a chart
    return (alt.Chart(data).mark_rect()
            .encode(x=alt.X("Period:O", sort=period_order(df), title=None),
                    y=alt.Y("Section:N", sort=sections, title=None),
                    color=alt.Color("Signed:Q", title="Signed sentiment",
                                    scale=alt.Scale(domain=[-1, 0, 1], range=[NEGATIVE, "#FFFFFF", POSITIVE])),
                    tooltip=["Section", "Period", "Label", alt.Tooltip("Score:Q", format=".3f")])
            .properties(height=340))


def keyword_bar_chart(df, top_n=15):
    freq = word_frequencies(df, top_n)
    if freq.empty:
        return None
    return (alt.Chart(freq).mark_bar(color="#0B63CE")
            .encode(x=alt.X("Score:Q", title="Summed RAKE score"), y=alt.Y("Phrase:N", sort="-x", title=None),
                    tooltip=["Phrase", alt.Tooltip("Score:Q", format=".1f")])
            .properties(height=24 * len(freq) + 20))
