from utils import config
from utils.edgar import FULL_DOCUMENT, Filing, assign_periods, clean, html_to_text, sections_20f, split_items


def filing(form, date):
    return Filing(form, date, "")


def test_assign_periods_calendar_year():
    out = assign_periods([filing("10-K", "2021-12-31"), filing("10-Q", "2022-03-31"), filing("10-Q", "2022-06-30"),
                          filing("10-Q", "2022-09-30"), filing("10-K", "2022-12-31")])
    assert [(f.form, f.year, f.quarter) for f in out] == [
        ("10-K", 2021, 0), ("10-Q", 2022, 1), ("10-Q", 2022, 2), ("10-Q", 2022, 3), ("10-K", 2022, 0)]


def test_assign_periods_june_year_end_belongs_to_next_annual_report():
    out = assign_periods([filing("10-K", "2021-06-30"), filing("10-Q", "2021-09-30"), filing("10-Q", "2021-12-31"),
                          filing("10-Q", "2022-03-31"), filing("10-K", "2022-06-30")])
    assert [(f.year, f.quarter) for f in out if f.form == "10-Q"] == [(2022, 1), (2022, 2), (2022, 3)]


def test_assign_periods_quarters_after_the_latest_annual_report():
    out = assign_periods([filing("10-K", "2024-12-31"), filing("10-Q", "2025-03-31"), filing("10-Q", "2025-06-30")])
    assert [(f.year, f.quarter) for f in out if f.form == "10-Q"] == [(2025, 1), (2025, 2)]


def test_html_to_text_keeps_headings_on_their_own_line_and_drops_hidden_xbrl():
    markup = ("<html><body><ix:header>HIDDEN</ix:header><div>Item 1.</div><div>Business text</div>"
              "<table><tr><td>Item 1A.</td><td>Risk Factors</td></tr></table><p style='display:none'>X</p>"
              "</body></html>")
    text = html_to_text(markup)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    assert lines == ["Item 1.", "Business text", "Item 1A. Risk Factors"]


def test_split_items_prefers_the_longest_candidate_over_the_table_of_contents():
    text = ("Item 1. Business\nItem 1A. Risk Factors\n"
            "Item 1. Business\n" + "We sell things. " * 10 + "\nItem 1A. Risk Factors\nRisks. Item 7 is elsewhere.\n")
    sections = split_items(text)
    assert sections[("I", "1")].startswith("Item 1. Business\nWe sell things.")
    assert sections[("I", "1A")].endswith("Item 7 is elsewhere.\n")


def test_split_items_tracks_parts_in_a_10q():
    text = ("PART I\nItem 1. Financial Statements\nnumbers numbers\nItem 2. MD&A\nresults\n"
            "PART II\nItem 1. Legal Proceedings\nnone\nItem 1A. Risk Factors\nsome risk\n")
    sections = split_items(text)
    assert "numbers" in sections[("I", "1")]
    assert "none" in sections[("II", "1")]
    assert "some risk" in sections[("II", "1A")]


def test_clean_collapses_whitespace_and_truncates():
    assert clean("a \n\n b\t c", 100) == "a b c"
    assert clean("abcdef", 3) == "abc"


def test_assign_periods_treats_a_20f_as_an_annual_report():
    out = assign_periods([filing("20-F", "2024-12-31"), filing("20-F", "2025-12-31")])
    assert [(f.year, f.quarter) for f in out] == [(2024, 0), (2025, 0)]


def twenty_f(business):
    return ("Item 3. Key Information\nItem 4. Information on the Company\nItem 5. Operating Review\n"
            "Item 3. Key Information\nA. Reserved\nD. Risk Factors\n" + "Risk. " * 2000 + "\n" + business +
            "\nItem 5.A Operating Results\n" + "Results. " * 800 + "\nItem 5.B Liquidity\n" + "Cash. " * 800 +
            "\nItem 6. Directors\nnames\n")


def test_20f_sub_items_stay_in_their_item_and_risk_factors_start_at_3d():
    business = "Item 4A History\n" + "Old. " * 700 + "\nItem 4B Business Overview\n" + "We sell. " * 700
    sections = sections_20f(twenty_f(business), config.TWENTYF_ITEMS, 200_000, 600_000)
    assert sections["Risk Factor"].startswith("D. Risk Factors Risk.")
    assert "Old." in sections["Business"] and "We sell." in sections["Business"]
    mda = sections["Management’s Discussion and Analysis of Financial Condition and Results of Operations"]
    assert "Results." in mda and "Cash." in mda


def test_a_20f_missing_one_main_item_is_read_whole_however_long_the_rest_is():
    assert list(sections_20f(twenty_f(""), config.TWENTYF_ITEMS, 200_000, 600_000)) == [FULL_DOCUMENT]


def test_a_20f_with_only_an_index_of_items_is_read_whole():
    text = "Item 3. Key information see page 4\nItem 4. see page 9\n" + "Our annual report. " * 50
    assert list(sections_20f(text, config.TWENTYF_ITEMS, 200_000, 600_000)) == [FULL_DOCUMENT]
