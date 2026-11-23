import streamlit as st

from utils.data import load_data, search_summaries
from utils.functions import display_summary, keyword_bar_chart, sentiment_heatmap, sentiment_trend_chart

st.set_page_config(page_title="Financial Dashboard", layout="wide")


def load_or_stop():
    try:
        return load_data()
    except FileNotFoundError as err:
        st.error(f"Data file not found: {err.filename}")
        st.stop()


def summaries_tab(df, sections):
    company = st.sidebar.selectbox("Company", sorted(df.Company.unique()))
    years = sorted(df[df.Company == company].Year.unique(), reverse=True)
    year = st.sidebar.selectbox("Year", years)
    scope = st.sidebar.radio("Summary for", ["All Sections", "Section-wise"])
    show_topics = st.sidebar.checkbox("Show Important Words")
    show_score = show_topics and st.sidebar.checkbox("Show Frequency and Co-occurrence Score")

    chosen = sections
    if scope == "Section-wise":
        chosen = st.multiselect("Sections", sections, default=sections[:1])
    display_summary(df, chosen, company, year, show_topics, show_score)


def trends_tab(df):
    sectors = sorted(df.Sector.unique())
    picked = st.multiselect("Sectors", sectors, default=sectors)
    sub = df[df.Sector.isin(picked)]
    if sub.empty:
        st.info("Pick at least one sector.")
        return
    view = st.radio("Group by", ["Company", "Sector"], horizontal=True)
    st.altair_chart(sentiment_trend_chart(sub, view), width="stretch")
    company = st.selectbox("Section heatmap for", sorted(sub.Company.unique()))
    st.altair_chart(sentiment_heatmap(sub[sub.Company == company]), width="stretch")


def compare_tab(df):
    companies = sorted(df.Company.unique())
    a, b = st.columns(2)
    first = a.selectbox("Company A", companies, index=0)
    second = b.selectbox("Company B", companies, index=min(1, len(companies) - 1))
    both = df[df.Company.isin([first, second])]
    st.altair_chart(sentiment_trend_chart(both), width="stretch")
    pivot = (both.pivot_table(index="Section", columns="Company", values="Signed", aggfunc="mean", observed=True)
             .round(2))
    st.caption("Mean signed sentiment by section, all years")
    st.dataframe(pivot, width="stretch")


def keywords_tab(df):
    company = st.selectbox("Company", ["All"] + sorted(df.Company.unique()), key="kw_company")
    sub = df if company == "All" else df[df.Company == company]
    chart = keyword_bar_chart(sub)
    if chart is not None:
        st.altair_chart(chart, width="stretch")
    query = st.text_input("Search all summaries")
    hits = search_summaries(df, query)
    if query:
        st.write(f"{len(hits)} matching section(s)")
        for row in hits.sort_values(["Company", "Year"]).itertuples():
            with st.expander(f"{row.Company} {row.Year} - {row.Section}"):
                st.write(row.Summary)


def app():
    df = load_or_stop()
    sections = list(df.Section.cat.categories)
    st.markdown("<h1 style='text-align: center;'>Financial Dashboard</h1>", unsafe_allow_html=True)
    st.sidebar.title("Menu")

    tabs = st.tabs(["Summaries", "Sentiment Trends", "Compare", "Keywords"])
    with tabs[0]:
        summaries_tab(df, sections)
    with tabs[1]:
        trends_tab(df)
    with tabs[2]:
        compare_tab(df)
    with tabs[3]:
        keywords_tab(df)


if __name__ == "__main__":
    app()
