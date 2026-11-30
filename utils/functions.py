import html

import altair as alt
import streamlit as st

from utils.data import clean_topics, highlight_topics, period_order, word_frequencies

POSITIVE = "#1C6758"
NEGATIVE = "#AE431E"

STYLE = """
<style>
mark.topic {background:#EAEA7F;border-radius:.33rem;padding:1.5px;color:inherit;}
mark.topic .topic-score {font-size:12px;padding-left:6px;opacity:.5;}
.sentiment-badge {display:inline-block;min-width:100px;color:#fff;font-size:14px;border-radius:4px;
  padding:8px 12px;text-align:center;}
.section-title {color:#9F8772;margin-top:1.2rem;}
</style>
"""


def sentiment_badge(label):
    color = POSITIVE if label == "POSITIVE" else NEGATIVE
    return f'<span class="sentiment-badge" style="background:{color}">{html.escape(label)}</span>'


def show_section(row, show_topics, show_score):
    st.markdown(f"<h4 class='section-title'>{html.escape(str(row.Section))}</h4>", unsafe_allow_html=True)
    if show_topics:
        body = highlight_topics(row.Summary, clean_topics(row.Topics), show_score)
    else:
        body = html.escape(row.Summary)
    st.markdown(f"<p style='text-align: justify;'>{body}</p>", unsafe_allow_html=True)
    left, right = st.columns(2)
    left.markdown(sentiment_badge(row.Label), unsafe_allow_html=True)
    right.markdown(f"<h5 style='text-align: right;'>{row.Score:.3f}</h5>", unsafe_allow_html=True)


def summary_markdown(rows, company, period, form):
    lines = [f"# {company} - {period} ({form})", ""]
    for row in rows.itertuples():
        lines += [f"## {row.Section}", row.Summary, "", f"Sentiment: {row.Label} ({row.Score:.3f})", ""]
    return "\n".join(lines)


def display_summary(df, sections, company, form, period, show_topics, show_score):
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
    avg = rows.Signed.mean()
    m1, m2, m3 = st.columns(3)
    m1.metric("Average sentiment", f"{avg:+.2f}")
    m2.metric("Positive sections", int((rows.Label == "POSITIVE").sum()))
    m3.metric("Negative sections", int((rows.Label == "NEGATIVE").sum()))
    st.download_button("Download summary (Markdown)", summary_markdown(rows, company, period, form),
                       file_name=f"{company}_{form}_{period}_summary.md".replace(" ", "_"))
    for row in rows.itertuples():
        show_section(row, show_topics, show_score)


def sentiment_trend_chart(df, color_field="Company"):
    data = df.groupby([color_field, "Period"], as_index=False).Signed.mean()
    return (alt.Chart(data).mark_line(point=True)
            .encode(x=alt.X("Period:O", sort=period_order(df), title=None),
                    y=alt.Y("Signed:Q", title="Mean signed sentiment", scale=alt.Scale(domain=[-1, 1])),
                    color=color_field, tooltip=[color_field, "Period", alt.Tooltip("Signed:Q", format="+.2f")])
            .properties(height=380))


def sentiment_heatmap(df):
    sections = [c for c in df.Section.cat.categories if c in set(df.Section)]
    return (alt.Chart(df).mark_rect()
            .encode(x=alt.X("Period:O", sort=period_order(df), title=None),
                    y=alt.Y("Section:N", sort=sections, title=None),
                    color=alt.Color("Signed:Q", title="Signed sentiment",
                                    scale=alt.Scale(domain=[-1, 0, 1], range=[NEGATIVE, "#F2F2F2", POSITIVE])),
                    tooltip=["Section", "Period", "Label", alt.Tooltip("Score:Q", format=".3f")])
            .properties(height=340))


def keyword_bar_chart(df, top_n=15):
    freq = word_frequencies(df, top_n)
    if freq.empty:
        return None
    return (alt.Chart(freq).mark_bar(color="#9F8772")
            .encode(x=alt.X("Score:Q", title="Summed RAKE score"), y=alt.Y("Phrase:N", sort="-x", title=None),
                    tooltip=["Phrase", alt.Tooltip("Score:Q", format=".1f")])
            .properties(height=24 * len(freq) + 20))
