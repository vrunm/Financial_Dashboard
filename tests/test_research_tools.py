"""Filing events, text search, watchlist, options, screener, portfolio tools and export. No network."""
import json

import numpy as np
import pandas as pd
import pytest

from utils import events, export, market, options, portfolio_tools, rates, screener, textsearch, universe, watchlist


def test_parse_filings_keeps_listed_forms_newest_first_and_splits_items():
    block = {"form": ["8-K", "10-Q", "CORRESP", "8-K"],
             "filingDate": ["2026-01-05", "2026-02-01", "2026-02-02", "2026-03-01"],
             "accessionNumber": ["a-1", "a-2", "a-3", "a-4"], "primaryDocument": ["x.htm", "y.htm", "z.htm", "w.htm"],
             "items": ["2.02,9.01", "", "", ""]}
    out = events.parse_filings(block)
    assert [f["accession"] for f in out] == ["a-4", "a-2", "a-1"]
    assert out[2]["items"] == ["2.02", "9.01"]
    assert events.describe_items(["2.02", "9.99"]) == "2.02 Results of operations (earnings release); 9.99 Other"


def test_filing_url_removes_dashes_from_the_accession():
    filing = {"accession": "0001-26-7", "document": "d.htm"}
    assert events.filing_url(5, filing) == "https://www.sec.gov/Archives/edgar/data/5/0001267/d.htm"


def test_tone_counts_words_and_scores_between_minus_one_and_one():
    assert events.tone("Record growth and strong results")["score"] == 1.0
    assert events.tone("Losses and weak demand, a decline")["score"] == -1.0
    assert events.tone("record loss")["score"] == 0.0
    assert events.tone("nothing here")["score"] is None


def test_split_call_separates_prepared_remarks_from_questions():
    prepared, questions = events.split_call("Hello all.\nStrong quarter.\nQuestion-and-Answer Session\nAnalyst asks.")
    assert prepared.strip() == "Hello all.\nStrong quarter."
    assert questions.startswith("Question-and-Answer")
    assert events.split_call("no marker") == ("no marker", "")


def test_bm25_ranks_the_passage_with_the_rare_matching_words_first_and_cites_it():
    frame = pd.DataFrame([
        ("Pfizer", "10-K", 2020, 0, "2020", "Risk Factor", "Tariffs on imports could raise our costs. We sell drugs."),
        ("Costco", "10-K", 2020, 0, "2020", "Business", "We operate warehouses. Members shop for groceries and gas."),
    ], columns=textsearch.FILING_COLUMNS)
    results = textsearch.Index(frame).search("tariffs on imports")
    assert len(results) == 1
    assert (results[0]["Company"], results[0]["Section"]) == ("Pfizer", "Risk Factor")
    assert textsearch.Index(frame).search("zebra") == []


def test_diff_and_redline_show_what_changed():
    old = "We sell drugs. Competition is strong. We rely on one supplier."
    new = "We sell drugs. Competition is intense. We rely on one supplier."
    added, removed, similarity = textsearch.diff_sentences(old, new)
    assert added == ["Competition is intense."] and removed == ["Competition is strong."]
    assert 0.5 < similarity < 1
    html = textsearch.redline_html(old, new)
    assert "<del" in html and "strong." in html and "<ins" in html and "intense." in html
    assert textsearch.diff_sentences(old, old)[2] == 1.0


def test_highlight_escapes_html_before_marking():
    assert textsearch.highlight("A <b>tariff</b> rise", "tariff") == "A &lt;b&gt;<mark>tariff</mark>&lt;/b&gt; rise"


def sentiment_frame(rows):
    return pd.DataFrame(rows, columns=["Company", "Form", "Year", "Quarter", "Period", "Section", "Signed", "Topics"])


def test_watchlist_round_trip_and_alert_rules(tmp_path):
    path = str(tmp_path / "w.json")
    assert watchlist.load(path)["items"] == {}
    data = watchlist.add(watchlist.load(path), "pfe", "Pfizer", 78003)
    data["items"]["PFE"]["last_seen"] = "2026-01-01"
    watchlist.save(data, path)
    assert json.load(open(path))["items"]["PFE"]["name"] == "Pfizer"
    data = watchlist.load(path)

    df = sentiment_frame([
        ("Pfizer", "10-K", 2024, 0, "2024", "Risk Factor", 0.9, [(5.0, "old risk")]),
        ("Pfizer", "10-K", 2025, 0, "2025", "Risk Factor", 0.2, [(5.0, "old risk"), (4.0, "new tariff exposure")]),
    ])
    filings = {"PFE": [{"form": "8-K", "date": "2026-02-01", "items": ["2.02"]},
                       {"form": "4", "date": "2026-02-02", "items": []},
                       {"form": "10-Q", "date": "2025-12-01", "items": []}]}
    messages = [m for _, m in watchlist.evaluate(data, {"PFE": (30.0, -6.2, None)}, filings, df)]
    assert any("moved -6.2%" in m for m in messages)
    assert any("8-K on 2026-02-01" in m and "2.02" in m for m in messages)
    assert not any("10-Q" in m or "filed a 4" in m for m in messages)
    assert any("fell -0.70" in m for m in messages)
    assert any("new tariff exposure" in m for m in messages)
    assert watchlist.evaluate(data, {"PFE": (30.0, 1.0, None)}, {}, df.iloc[:1]) == []


def test_black_scholes_matches_textbook_values_and_parity():
    call = options.price("call", 100, 100, 1, 0.05, 0.2)
    put = options.price("put", 100, 100, 1, 0.05, 0.2)
    assert call == pytest.approx(10.4506, abs=1e-4)
    assert put == pytest.approx(5.5735, abs=1e-4)
    assert call - put == pytest.approx(100 - 100 * np.exp(-0.05), abs=1e-9)
    g = options.greeks("call", 100, 100, 1, 0.05, 0.2)
    assert g["Delta"] == pytest.approx(0.6368, abs=1e-4)
    assert g["Gamma"] == pytest.approx(0.01876, abs=1e-5)
    assert g["Vega"] == pytest.approx(0.3752, abs=1e-4)
    assert options.greeks("put", 100, 100, 1, 0.05, 0.2)["Delta"] == pytest.approx(g["Delta"] - 1)
    assert options.greeks("call", 100, 100, 0, 0.05, 0.2) is None


def test_implied_vol_recovers_the_input_and_rejects_impossible_prices():
    market_price = options.price("call", 100, 110, 0.5, 0.03, 0.35)
    assert options.implied_vol("call", market_price, 100, 110, 0.5, 0.03) == pytest.approx(0.35, abs=1e-6)
    assert options.implied_vol("call", 150, 100, 110, 0.5, 0.03) is None
    assert options.implied_vol("call", 0, 100, 110, 0.5, 0.03) is None


def test_row_vol_replaces_a_stale_yahoo_value_with_one_solved_from_the_quote():
    quote = options.price("call", 100, 100, 0.5, 0.04, 0.3)
    chain = pd.DataFrame({"strike": [100.0], "bid": [quote - 0.05], "ask": [quote + 0.05], "lastPrice": [quote],
                          "impliedVolatility": [0.00001]})
    table = options.add_greeks(chain, "call", 100, 0.5, 0.04)
    assert table.Vol.iloc[0] == pytest.approx(0.3, abs=1e-3)
    assert 0.5 < table.Delta.iloc[0] < 0.7
    good = chain.assign(impliedVolatility=0.42)
    assert options.add_greeks(good, "call", 100, 0.5, 0.04).Vol.iloc[0] == 0.42


def test_put_call_ratio():
    calls, puts = pd.DataFrame({"openInterest": [100, 100]}), pd.DataFrame({"openInterest": [50, 100]})
    assert options.put_call_ratio(calls, puts) == 0.75
    assert options.put_call_ratio(pd.DataFrame({"openInterest": [0]}), puts) is None


def test_insider_summary_counts_purchases_and_sales_only():
    frame = pd.DataFrame({"Text": ["Sale at price 400", "Stock Gift", "Purchase at price 1", None, "Sale at 5"]})
    assert market.insider_summary(frame) == (1, 2)
    assert market.insider_summary(None) == (0, 0)


def test_surprise_table_keeps_reported_quarters_newest_first():
    history = pd.DataFrame({"EPS Estimate": [1.0, 1.1, 1.2], "Reported EPS": [1.1, None, 1.0],
                            "Surprise(%)": [10.0, None, -16.7]},
                           index=pd.to_datetime(["2026-01-01", "2026-06-01", "2025-06-01"]))
    table = market.surprise_table(history)
    assert list(table.index) == list(pd.to_datetime(["2026-01-01", "2025-06-01"]))
    assert list(table.columns) == ["Estimate", "Reported", "Surprise %"]


def test_universe_parse_and_search_put_exact_ticker_first():
    table = universe.parse_tickers({"0": {"cik_str": 1, "ticker": "ab", "title": "Alpha Bank"},
                                    "1": {"cik_str": 2, "ticker": "XYZ", "title": "Ab Industries"}})
    assert list(universe.search(table, "ab").ticker) == ["AB", "XYZ"]
    assert universe.search(table, " ").empty


def test_macro_yoy_transform():
    series = pd.Series(np.arange(100.0, 125.0), index=pd.date_range("2024-01-01", periods=25, freq="MS"))
    out = rates.transform(series, "yoy")
    assert len(out) == 13 and out.iloc[0] == pytest.approx(12.0)
    assert rates.transform(series, "level") is series


def test_screener_filters_and_missing_values_fail_a_rule():
    table = pd.DataFrame({"P/E": [10.0, 30.0, None], "Net margin %": [5.0, 20.0, 50.0]}, index=["A", "B", "C"])
    assert list(screener.apply_filters(table, [("P/E", None, 20.0)]).index) == ["A"]
    assert list(screener.apply_filters(table, [("P/E", 5.0, 40.0), ("Net margin %", 10.0, None)]).index) == ["B"]
    assert len(screener.apply_filters(table, [])) == 3


def test_latest_sentiment_uses_the_latest_filing_only():
    df = sentiment_frame([("A", "10-K", 2024, 0, "2024", "S", 1.0, []), ("A", "10-K", 2025, 0, "2025", "S", -0.5, []),
                          ("A", "10-K", 2025, 0, "2025", "T", -0.3, [])])
    assert screener.latest_sentiment(df, "A") == pytest.approx(-0.4)
    assert screener.latest_sentiment(df, "B") is None


def test_parse_holdings_accepts_weights_values_and_shares_and_rejects_bad_files():
    assert portfolio_tools.parse_holdings("Ticker,Weight\nmsft,3\nPFE,1\n") == ({"MSFT": 0.75, "PFE": 0.25}, None)
    assert portfolio_tools.parse_holdings("ticker,value\nA,10\nB,30")[0] == {"A": 0.25, "B": 0.75}
    assert portfolio_tools.parse_holdings("ticker,shares\nA,2\nB,3") == (None, {"A": 2, "B": 3})
    assert portfolio_tools.weights_from_shares({"A": 2, "B": 1}, {"A": 10.0, "B": 20.0}) == {"A": 0.5, "B": 0.5}
    for bad in ("symbol,weight\nA,1", "ticker,weight\nA,1\nA,2", "ticker,weight\nA,-1", "ticker,name\nA,x"):
        with pytest.raises(ValueError):
            portfolio_tools.parse_holdings(bad)


FACTOR_TEXT = """This file was created by CMPT_ME_BETA_RETS using the 202509 CRSP database.

,Mkt-RF,SMB,HML,RMW,CMA,RF
20240102,  0.50, -0.10,  0.20,  0.00,  0.10,  0.01
20240103, -1.00,  0.30,  0.00,  0.20, -0.10,  0.01

Copyright 2025 Kenneth R. French
"""


def test_parse_factors_reads_percent_rows_until_the_blank_line():
    frame = portfolio_tools.parse_factors(FACTOR_TEXT)
    assert len(frame) == 2
    assert frame.loc["2024-01-02", "Mkt-RF"] == pytest.approx(0.005)
    assert list(frame.columns) == portfolio_tools.FACTORS + ["RF"]


def test_factor_exposure_recovers_known_betas():
    rng = np.random.default_rng(1)
    dates = pd.bdate_range("2023-01-02", periods=400)
    factors = pd.DataFrame(rng.normal(0, 0.01, (400, 5)), index=dates, columns=portfolio_tools.FACTORS)
    factors["RF"] = 0.0001
    returns = 1.2 * factors["Mkt-RF"] - 0.5 * factors["HML"] + factors["RF"] + rng.normal(0, 0.0005, 400)
    table, fit = portfolio_tools.factor_exposure(returns, factors)
    assert table.loc["Mkt-RF", "Beta"] == pytest.approx(1.2, abs=0.05)
    assert table.loc["HML", "Beta"] == pytest.approx(-0.5, abs=0.05)
    assert abs(table.loc["SMB", "Beta"]) < 0.1
    assert fit["r_squared"] > 0.95 and fit["days"] == 400
    with pytest.raises(ValueError):
        portfolio_tools.factor_exposure(returns.iloc[:30], factors)


def test_stress_window_measures_close_to_close_and_rescales_over_missing_holdings():
    dates = pd.bdate_range("2020-02-03", periods=40)
    close = pd.DataFrame({"A": np.linspace(100, 60, 40), "B": np.linspace(50, 40, 40)}, index=dates)
    close.loc[:dates[20], "B"] = np.nan  # B did not exist at the start
    start, end = str(dates[10].date()), str(dates[30].date())
    both = portfolio_tools.stress_window(close, {"A": 0.5, "B": 0.5}, start, end)
    only_a = (close.loc[dates[30], "A"] / close.loc[dates[10], "A"]) - 1
    assert both == (pytest.approx(only_a), 0.5)
    assert portfolio_tools.stress_window(close, {"A": 1.0}, "2000-01-01", "2000-02-01") is None
    assert portfolio_tools.market_shock(1.5, -0.2) == pytest.approx(-0.3)


def test_frontier_samples_valid_portfolios_and_picks_the_best_ones():
    rng = np.random.default_rng(2)
    returns = pd.DataFrame(rng.normal(0.0005, 0.01, (500, 3)), columns=list("ABC"))
    returns["C"] *= 3
    cloud, best, lowest = portfolio_tools.frontier(returns, samples=500)
    assert np.allclose(cloud[list("ABC")].sum(axis=1), 1)
    assert cloud.Sharpe.idxmax() == best and cloud.Volatility.idxmin() == lowest
    assert cloud.loc[lowest, "C"] < 0.3  # the noisy asset gets little weight in the minimum-variance mix


def test_excel_and_pdf_exports_are_real_files():
    xlsx = export.to_excel({"Data": pd.DataFrame({"a": [1, 2]}), "x" * 40: pd.DataFrame({"b": [3]})})
    assert xlsx[:2] == b"PK"
    pdf = export.to_pdf("Brief — test", [("Price", "It’s up"), ("Table", pd.DataFrame({"a": [1]}))])
    assert pdf[:4] == b"%PDF"
    assert export.pdf_safe("“quoted” — 中") == '"quoted" - ?'


def test_company_brief_has_price_financials_and_filing_sections():
    statements = pd.DataFrame({"2025-12-31": [1e9, 2e8, 3e8, 1e8, 5e8]},
                              index=["Revenue", "Net income", "Operating cash flow", "Free cash flow", "Total debt"])
    rows = sentiment_frame([("A", "10-K", 2025, 0, "2025", "Risk Factor", 0.5, [])]).assign(
        Label="POSITIVE", Score=0.5, Summary="All good.")
    sections = export.company_brief("A", "AAA", (10.0, 1.5, "2026-12-15"), rows, statements, ["alert one"])
    assert [h for h, _ in sections][:2] == ["Price", "Key financials (USD millions, by fiscal year end)"]
    assert any("Risk Factor" in h for h, _ in sections) and sections[-1][0] == "Alerts"


def test_typed_tickers_are_looked_up_once_and_one_company_is_listed_once():
    table = universe.parse_tickers({"0": {"cik_str": 1, "ticker": "AAA", "title": "Alpha Inc"},
                                    "1": {"cik_str": 1, "ticker": "AAAB", "title": "Alpha Inc"},
                                    "2": {"cik_str": 2, "ticker": "BBB", "title": "Beta Corp"}})
    found, missing = universe.find_tickers(table, " bbb, AAA,aaa, nope ,")
    assert found == [("Beta Corp", "BBB", 2), ("Alpha Inc", "AAA", 1)]
    assert missing == ["NOPE"]
    assert universe.unique_companies([("Alpha", "AAAB", 1), *found]) == [("Alpha", "AAAB", 1), ("Beta Corp", "BBB", 2)]


def test_peer_table_keeps_a_company_it_cannot_value_and_says_why(monkeypatch):
    year = pd.DataFrame({"2025-12-31": {"Revenue": 50.0, "Net income": 10.0, "Operating income": 12.0, "D&A": 3.0,
                                        "Total debt": 20.0, "Cash": 5.0, "Equity": 40.0, "Free cash flow": 8.0}})

    def financials(cik):
        if cik == 2:
            raise KeyError("us-gaap")
        return {"annual": year, "trailing": pd.DataFrame()}

    monkeypatch.setattr(screener.fundamentals, "fetch_financials", financials)
    monkeypatch.setattr(screener.market, "fetch_market_cap", lambda ticker: {"market_cap": 200.0})
    table = screener.peer_table([("Good", "GOOD", 1), ("Foreign", "FRGN", 2)])
    assert table.loc["Good", "P/E"] == 20.0 and table.loc["Good", "FCF yield %"] == 4.0
    assert table.loc["Good", "Note"] == ""
    assert pd.isna(table.loc["Foreign", "P/E"]) and table.loc["Foreign", "Note"] == screener.NO_FIGURES
