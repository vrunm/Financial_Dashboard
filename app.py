import streamlit as st

from utils.backtest_views import backtest_page
from utils.config import TICKERS
from utils.data import load_data, search_summaries
from utils.extra_views import assets_page, macro_page, options_page, portfolio_lab_page, screener_page
from utils.fulltext_view import search_all_page
from utils.functions import display_summary, keyword_bar_chart, sentiment_heatmap, sentiment_trend_chart
from utils.market_views import financials_page, news_page, portfolio_page, prices_page, rates_page
from utils.overview_view import overview_page
from utils.paper_view import paper_page
from utils.prices import fetch_quotes
from utils.research_views import (
    any_company_page,
    changes_tab,
    events_page,
    ownership_page,
    reports_page,
    search_tab,
    watchlist_page,
)
from utils.theme import STYLE

st.set_page_config(page_title="Financial Dashboard", layout="wide")


def load_or_stop():
    try:
        return load_data()
    except FileNotFoundError as err:
        st.error(f"Data file not found: {err.filename}")
        st.stop()


@st.fragment(run_every=60)
def price_strip():
    quotes = fetch_quotes(tuple(TICKERS.values()))
    if not quotes:
        st.caption("Stock prices are unavailable right now.")
        return
    columns = []
    for i, (company, ticker) in enumerate(TICKERS.items()):
        if i % 5 == 0:
            columns = st.columns(5)
        label = f"{company} ({ticker})"
        if ticker not in quotes:
            columns[i % 5].metric(label, "N/A")
            continue
        price, change, day = quotes[ticker]
        delta = None if change is None else f"{round(change, 2) + 0.0:+.2f}%"  # + 0.0 avoids "-0.00%"
        flat = change is not None and round(change, 2) == 0
        columns[i % 5].metric(label, f"${price:,.2f}", delta, delta_color="off" if flat else "normal",
                              help=f"Price date: {day:%d %b %Y}")
    latest = max(day for _, _, day in quotes.values())
    st.caption(f"Yahoo Finance, may be delayed. Latest price date: {latest:%d %b %Y}. "
               "Change is against the previous close. Refreshes every minute.")


def summaries_tab(df):
    company = st.sidebar.selectbox("Company", sorted(df.Company.unique()))
    mine = df[df.Company == company]
    form = st.sidebar.radio("Filing", sorted(mine.Form.unique()), horizontal=True, key="summary_form")
    mine = mine[mine.Form == form]
    year = st.sidebar.selectbox("Year", sorted(mine.Year.unique(), reverse=True))
    mine = mine[mine.Year == year]
    period = mine.Period.iloc[0]
    if form == "10-Q":
        quarter = st.sidebar.selectbox("Quarter", sorted(mine.Quarter.unique()), format_func=lambda q: f"Q{q}")
        period = mine[mine.Quarter == quarter].Period.iloc[0]
        mine = mine[mine.Quarter == quarter]
    sections = [s for s in mine.Section.cat.categories if s in set(mine.Section)]
    scope = st.sidebar.radio("Summary for", ["All Sections", "Section-wise"])
    grouped = st.sidebar.radio("Layout", ["By section", "Positive / Negative"]) == "Positive / Negative"
    show_topics = st.sidebar.checkbox("Show Important Words")
    show_score = show_topics and st.sidebar.checkbox("Show Frequency and Co-occurrence Score")

    chosen = sections
    if scope == "Section-wise":
        chosen = st.multiselect("Sections", sections, default=sections[:1])
    display_summary(df, chosen, company, form, period, show_topics, show_score, grouped)


def pick_form(df, key):
    """Filing type radio; returns the rows of that type."""
    form = st.radio("Filing", sorted(df.Form.unique()), horizontal=True, key=key)
    return df[df.Form == form]


def trends_tab(df):
    df = pick_form(df, "trend_form")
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
    df = pick_form(df, "compare_form")
    companies = sorted(df.Company.unique())
    a, b = st.columns(2)
    first = a.selectbox("Company A", companies, index=0)
    second = b.selectbox("Company B", companies, index=min(1, len(companies) - 1))
    both = df[df.Company.isin([first, second])]
    st.altair_chart(sentiment_trend_chart(both), width="stretch")
    pivot = (both.pivot_table(index="Section", columns="Company", values="Signed", aggfunc="mean", observed=True)
             .round(2))
    st.caption("Mean signed sentiment by section, all periods")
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
        for row in hits.sort_values(["Company", "Form", "Year", "Quarter"]).itertuples():
            with st.expander(f"{row.Company} {row.Form} {row.Period} - {row.Section}"):
                st.write(row.Summary)


def filings_page():
    df = load_or_stop()
    tabs = st.tabs(["Summaries", "Sentiment Trends", "Compare", "Keywords", "Filing changes", "Search"])
    with tabs[0]:
        summaries_tab(df)
    with tabs[1]:
        trends_tab(df)
    with tabs[2]:
        compare_tab(df)
    with tabs[3]:
        keywords_tab(df)
    with tabs[4]:
        changes_tab(df)
    with tabs[5]:
        search_tab(df)


# Only the chosen area runs, so opening the app does not call every data source.
AREAS = {
    "Company overview": overview_page,
    "Filing research": filings_page,
    "Research any company": any_company_page,
    "Search all filings": search_all_page,
    "Company events": events_page,
    "Watchlist & alerts": watchlist_page,
    "Price history": prices_page,
    "Financials & valuation": financials_page,
    "Portfolio & risk": portfolio_page,
    "News & estimates": news_page,
    "Ownership & short interest": ownership_page,
    "Options": options_page,
    "Screener": screener_page,
    "Macro & calendars": macro_page,
    "Indices, FX, commodities, crypto": assets_page,
    "Portfolio lab": portfolio_lab_page,
    "Strategy lab": backtest_page,
    "Reports & export": reports_page,
    "Bonds & rates": rates_page,
    "Paper trading": paper_page,
}


# Menu section -> its pages, in the order shown. The first page of the first section is the landing page.
SECTIONS = {
    "Company": ["Company overview", "Financials & valuation", "News & estimates", "Ownership & short interest",
                "Reports & export"],
    "Filings": ["Filing research", "Research any company", "Search all filings", "Company events"],
    "Markets": ["Price history", "Indices, FX, commodities, crypto", "Macro & calendars", "Bonds & rates", "Options"],
    "Portfolio & strategy": ["Portfolio & risk", "Portfolio lab", "Strategy lab", "Screener", "Watchlist & alerts",
                             "Paper trading"],
}


def app():
    st.markdown(STYLE, unsafe_allow_html=True)
    st.title("Financial Dashboard")
    st.sidebar.title("Menu")
    section = st.sidebar.radio("Section", list(SECTIONS))
    area = st.sidebar.radio("Page", SECTIONS[section], key=f"page_{section}")
    if area != "Company overview":  # it shows its own company's price
        price_strip()
    AREAS[area]()


if __name__ == "__main__":
    app()
