from utils import fundamentals as f


def fact(start, end, val, filed="2026-01-01", form="10-Q"):
    out = {"end": end, "val": val, "filed": filed, "form": form}
    if start:
        out["start"] = start
    return out


def gaap(**tags):
    return {tag: {"units": {"USD": values}} for tag, values in tags.items()}


# A fiscal year of 12, 12, 12 and 16 week quarters, followed by the next first quarter.
YEAR = [fact("2024-09-02", "2024-11-24", 10), fact("2024-09-02", "2025-02-16", 22),
        fact("2024-09-02", "2025-05-11", 36), fact("2024-09-02", "2025-08-31", 60, form="10-K")]
NEXT = fact("2025-09-01", "2025-11-23", 13)


def test_quarters_come_from_year_to_date_differences():
    table = f.build_quarterly(gaap(Revenues=YEAR + [NEXT]))
    assert list(table.loc["Revenue"]) == [10, 12, 14, 24, 13]


def test_trailing_adds_this_year_to_date_and_drops_last_years():
    table = f.build_trailing(gaap(Revenues=YEAR + [NEXT]))
    assert table.columns[-1] == "2025-11-23"
    assert table.loc["Revenue"].iloc[-1] == 60 + 13 - 10


def test_trailing_equals_the_fiscal_year_right_after_a_10k():
    table = f.build_trailing(gaap(Revenues=YEAR))
    assert list(table.columns) == ["2025-08-31"] and table.loc["Revenue", "2025-08-31"] == 60


def test_trailing_never_mixes_tags():
    facts = gaap(Revenues=YEAR, SalesRevenueNet=[NEXT])
    table = f.build_trailing(facts)
    assert table.empty  # the latest quarter exists only under a tag with no history, so there is no honest total


def test_no_per_share_sums_and_balance_sheet_is_the_latest():
    facts = gaap(Revenues=YEAR + [NEXT], EarningsPerShareDiluted=YEAR,
                 Assets=[fact(None, "2025-08-31", 5), fact(None, "2025-11-23", 7)])
    table = f.build_trailing(facts)
    assert table.loc["Diluted EPS"].iloc[-1] is None and table.loc["Total assets"].iloc[-1] == 7
    assert list(f.build_quarterly(facts).loc["Diluted EPS"]) == [10, None, None, None, None]
