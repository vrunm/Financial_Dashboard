"""Annual, quarterly and trailing-twelve-month statements from SEC XBRL, plus ratios, multiples and a simple DCF.

Only the cache decorator uses Streamlit. Companies tag the same line differently, so each line has a list of
tags in priority order and the first tag with a value wins, separately for every fiscal year.
"""
import os
from datetime import date, timedelta

import pandas as pd
import requests
import streamlit as st

FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
DEFAULT_USER_AGENT = "FinancialDashboard research client"
ANNUAL_DAYS = (340, 380)
# Costco and PepsiCo have 12-week quarters and a 16 or 17 week fourth quarter.
QUARTER_DAYS = (75, 125)
FORMS = ("10-K", "10-K/A", "10-Q", "10-Q/A")
# Per-share figures cannot be added or subtracted across periods.
NOT_ADDITIVE = {"Diluted EPS"}

DURATION_TAGS = {
    # Revenues comes first: for some companies the contract-revenue tag leaves out part of total revenue.
    "Revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"],
    "Cost of revenue": ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    "Gross profit": ["GrossProfit"],
    "Operating income": ["OperatingIncomeLoss"],
    "Interest expense": ["InterestExpenseNonoperating", "InterestExpense", "InterestExpenseDebt"],
    "Net income": ["NetIncomeLoss", "ProfitLoss"],
    "Diluted EPS": ["EarningsPerShareDiluted"],
    "D&A": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization",
            "DepreciationAmortizationAndAccretionNet"],
    "Depreciation": ["Depreciation"],
    "Intangible amortization": ["AmortizationOfIntangibleAssets"],
    "Operating cash flow": ["NetCashProvidedByUsedInOperatingActivities"],
    "Capital expenditure": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
}
INSTANT_TAGS = {
    "Total assets": ["Assets"],
    "Current assets": ["AssetsCurrent"],
    "Cash": ["CashAndCashEquivalentsAtCarryingValue"],
    "Total liabilities": ["Liabilities"],
    "Current liabilities": ["LiabilitiesCurrent"],
    "Equity": ["StockholdersEquity"],
    "LT noncurrent": ["LongTermDebtNoncurrent"],
    "LT and leases noncurrent": ["LongTermDebtAndCapitalLeaseObligations"],
    "LT total": ["LongTermDebt"],
    "All current debt": ["DebtCurrent"],
    "LT current": ["LongTermDebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent"],
    "Short-term borrowings": ["ShortTermBorrowings", "CommercialPaper"],
}

STATEMENTS = {
    "Income statement": ["Revenue", "Cost of revenue", "Gross profit", "Operating income", "Interest expense",
                         "Net income", "Diluted EPS"],
    "Balance sheet": ["Total assets", "Current assets", "Cash", "Total liabilities", "Current liabilities",
                      "Total debt", "Equity"],
    "Cash flow": ["Operating cash flow", "Capital expenditure", "Free cash flow", "D&A"],
}


def annual_values(facts, tags):
    """{period end: value} from 10-K facts. The first tag that has a period wins; within a tag the latest
    filing wins, so restated figures replace the originals.

    Periods are keyed by their end date. The XBRL `fy` field is not used: it describes the filing, so prior-year
    comparatives carry the wrong year.
    """
    out = {}
    for tag in tags:
        best = {}
        for values in facts.get(tag, {}).get("units", {}).values():
            for v in values:
                if v.get("form") not in ("10-K", "10-K/A"):
                    continue
                if "start" in v:
                    days = (date.fromisoformat(v["end"]) - date.fromisoformat(v["start"])).days
                    if not ANNUAL_DAYS[0] <= days <= ANNUAL_DAYS[1]:
                        continue
                if v["end"] not in best or v["filed"] > best[v["end"]]["filed"]:
                    best[v["end"]] = v
        for end, v in best.items():
            out.setdefault(end, v["val"])
    return out


def _first(*values):
    return next((v for v in values if v is not None), None)


def _add(a, b):
    return None if a is None or b is None else a + b


def _sub(a, b):
    return None if a is None or b is None else a - b


def total_debt(row):
    """Approximate borrowings. None when no long-term debt figure is tagged."""
    current = row.get("All current debt")
    short = row.get("Short-term borrowings")
    if current is None:
        current = (row.get("LT current") or 0) + (short or 0)
    noncurrent = _first(row.get("LT noncurrent"), row.get("LT and leases noncurrent"))
    if noncurrent is not None:
        return noncurrent + current
    if row.get("LT total") is not None:  # already includes the current part of long-term debt
        return row["LT total"] + (short or 0)
    return None


def _object_frame(columns):
    """A table that keeps None for missing values. pandas would otherwise turn some of them into NaN."""
    frame = pd.DataFrame(columns, dtype=object)
    return frame.where(frame.notna(), None)


def build_statements(facts, years=6):
    """One column per fiscal year end (oldest first), one row per line item. `facts` is the us-gaap block.

    Missing values are None. Nothing is filled with zero, apart from absent current debt in total_debt.
    """
    series = {name: annual_values(facts, tags) for name, tags in {**DURATION_TAGS, **INSTANT_TAGS}.items()}
    return _frame(series, sorted(series["Revenue"])[-years:])


def _frame(series, ends):
    """Statement table for the period ends from {line: {end: value}}, with the derived lines filled in."""
    columns = {}
    for end in ends:
        row = {name: values.get(end) for name, values in series.items()}
        if row["Gross profit"] is None:
            row["Gross profit"] = _sub(row["Revenue"], row["Cost of revenue"])
        if row["D&A"] is None:
            # Depreciation alone would understate D&A, so both parts are required.
            row["D&A"] = _add(row["Depreciation"], row["Intangible amortization"])
        row["Total debt"] = total_debt(row)
        row["Free cash flow"] = _sub(row["Operating cash flow"], row["Capital expenditure"])
        columns[end] = {line: row[line] for lines in STATEMENTS.values() for line in lines}
    return _object_frame(columns)


def _periods(facts, tag):
    """{(start, end): value} of one tag from 10-K and 10-Q facts, the latest filing winning. Instants have no
    start."""
    best = {}
    for values in facts.get(tag, {}).get("units", {}).values():
        for v in values:
            if v.get("form") not in FORMS:
                continue
            start = date.fromisoformat(v["start"]) if "start" in v else None
            key = (start, date.fromisoformat(v["end"]))
            if key not in best or v["filed"] > best[key]["filed"]:
                best[key] = v
    return {key: v["val"] for key, v in best.items()}


def _days(start, end):
    return (end - start).days


def _near(a, b, days=10):
    return abs((a - b).days) <= days


def _quarters(periods, additive=True):
    """{end: value} for single quarters. Cash flows are reported year to date and the fourth quarter is usually
    not reported at all, so missing quarters are the difference of two periods that start on the same day."""
    out = {end: v for (start, end), v in periods.items() if QUARTER_DAYS[0] <= _days(start, end) <= QUARTER_DAYS[1]}
    if not additive:
        return out
    by_start = {}
    for (start, end), value in periods.items():
        by_start.setdefault(start, []).append((end, value))
    for items in by_start.values():
        items.sort()
        for (before, low), (end, high) in zip(items, items[1:]):
            if QUARTER_DAYS[0] <= _days(before, end) <= QUARTER_DAYS[1]:
                out.setdefault(end, high - low)
    return out


def _trailing(periods, end):
    """Twelve months to `end`: the fiscal year ending there, else last fiscal year + this year to date - the
    same stretch a year earlier. None when a part is missing."""
    annual = {e: (s, v) for (s, e), v in periods.items() if ANNUAL_DAYS[0] <= _days(s, e) <= ANNUAL_DAYS[1]}
    if end in annual:
        return annual[end][1]
    last = max((e for e in annual if e < end), default=None)
    if last is None:
        return None
    current = next(((s, v) for (s, e), v in periods.items() if e == end and _near(s, last + timedelta(1))), None)
    if current is None:
        return None
    length = _days(current[0], end)
    prior = next((v for (s, e), v in periods.items()
                  if _near(e, end - timedelta(365)) and abs(_days(s, e) - length) <= 10), None)
    return None if prior is None else annual[last][1] + current[1] - prior


def _instants(facts, tags):
    out = {}
    for tag in tags:
        for (_, end), value in _periods(facts, tag).items():
            out.setdefault(end.isoformat(), value)
    return out


def build_quarterly(facts, quarters=8):
    """One column per quarter end (oldest first). Same lines as the annual statements."""
    series = {name: _instants(facts, tags) for name, tags in INSTANT_TAGS.items()}
    for name, tags in DURATION_TAGS.items():
        values = {}
        for tag in tags:  # each quarter is worked out within one tag, so tags are never mixed in a difference
            periods = {k: v for k, v in _periods(facts, tag).items() if k[0] is not None}
            for end, value in _quarters(periods, name not in NOT_ADDITIVE).items():
                values.setdefault(end.isoformat(), value)
        series[name] = values
    return _frame(series, sorted(series["Revenue"])[-quarters:])


def build_trailing(facts):
    """Trailing twelve months to the latest reported quarter, preceded by the same figure a year earlier when
    available, so revenue growth compares like with like. Balance sheet lines are as of the period end.
    Per-share earnings are left blank because they cannot be summed."""
    duration = {name: [{k: v for k, v in _periods(facts, tag).items() if k[0] is not None} for tag in tags]
                for name, tags in DURATION_TAGS.items()}
    ends = {end for periods in duration["Revenue"] for _, end in periods}
    if not ends:
        return _object_frame({})
    latest = max(ends)
    year_ago = [e for e in ends if _near(e, latest - timedelta(365))]
    series = {name: _instants(facts, tags) for name, tags in INSTANT_TAGS.items()}
    for name in DURATION_TAGS:
        series[name] = {}
    columns = []
    for end in [*year_ago[:1], latest]:
        for name, by_tag in duration.items():
            if name in NOT_ADDITIVE:
                continue
            value = next((v for v in (_trailing(p, end) for p in by_tag) if v is not None), None)
            if value is not None:
                series[name][end.isoformat()] = value
        if end.isoformat() in series["Revenue"]:
            columns.append(end.isoformat())
    return _frame(series, columns) if latest.isoformat() in columns else _object_frame({})


def divide(a, b, positive_denominator=False):
    """a / b, or None if either is missing, b is zero, or b must be positive and is not."""
    if a is None or b is None or b == 0 or (positive_denominator and b < 0):
        return None
    return a / b


def ratios(statements):
    """Ratios per fiscal year. Margins and returns are fractions. Balance sheet figures are year-end values."""
    out = {}
    for end in statements.columns:
        r = statements[end].to_dict()
        out[end] = {
            "Gross margin": divide(r["Gross profit"], r["Revenue"], True),
            "Operating margin": divide(r["Operating income"], r["Revenue"], True),
            "Net margin": divide(r["Net income"], r["Revenue"], True),
            "FCF margin": divide(r["Free cash flow"], r["Revenue"], True),
            "Return on assets": divide(r["Net income"], r["Total assets"], True),
            "Return on equity": divide(r["Net income"], r["Equity"], True),
            "Current ratio": divide(r["Current assets"], r["Current liabilities"], True),
            "Debt / equity": divide(r["Total debt"], r["Equity"], True),
            "Interest coverage": divide(r["Operating income"], r["Interest expense"], True),
        }
    growth = {}
    previous = None
    for end in statements.columns:
        revenue = statements.loc["Revenue", end]
        growth[end] = None if previous is None else divide(_sub(revenue, previous), previous, True)
        previous = revenue
    for end, value in growth.items():
        out[end]["Revenue growth"] = value
    return _object_frame(out)


PERCENT_RATIOS = ["Gross margin", "Operating margin", "Net margin", "FCF margin", "Return on assets",
                  "Return on equity", "Revenue growth"]


def multiples(latest, market_cap):
    """Valuation multiples: today's market cap against one twelve-month column (trailing or fiscal year)."""
    ev = _sub(_add(market_cap, latest.get("Total debt")), latest.get("Cash"))
    ebitda = _add(latest.get("Operating income"), latest.get("D&A"))
    return {
        "P/E": divide(market_cap, latest.get("Net income"), True),
        "Price / sales": divide(market_cap, latest.get("Revenue"), True),
        "Price / book": divide(market_cap, latest.get("Equity"), True),
        "EV / sales": divide(ev, latest.get("Revenue"), True),
        "EV / EBITDA": divide(ev, ebitda, True),
        "FCF yield": divide(latest.get("Free cash flow"), market_cap, True),
    }


def dcf(fcf, growth, discount, terminal_growth, years, debt, cash, shares):
    """Two-stage DCF on free cash flow. Rates are fractions. Returns enterprise, equity and per-share values."""
    if discount <= terminal_growth:
        raise ValueError("The discount rate must be higher than the terminal growth rate.")
    if fcf <= 0:
        raise ValueError("This simple DCF needs positive free cash flow.")
    if shares <= 0 or years < 1:
        raise ValueError("Shares and forecast years must be positive.")
    flows = [fcf * (1 + growth) ** t for t in range(1, years + 1)]
    present = sum(f / (1 + discount) ** t for t, f in enumerate(flows, 1))
    terminal = flows[-1] * (1 + terminal_growth) / (discount - terminal_growth)
    enterprise = present + terminal / (1 + discount) ** years
    equity = enterprise - debt + cash
    return {"enterprise": enterprise, "equity": equity, "per_share": equity / shares}


def user_agent():
    """SEC_USER_AGENT if set, else a generic name. Unlike the pipeline client, the app must not exit without it."""
    return os.environ.get("SEC_USER_AGENT") or DEFAULT_USER_AGENT


@st.cache_data(ttl=6 * 3600, show_spinner=False, max_entries=200)
def fetch_financials(cik):
    """{"annual", "quarterly", "trailing"} tables from one download. Raises on network or HTTP errors, so
    failures are not cached."""
    resp = requests.get(FACTS_URL.format(cik=cik), headers={"User-Agent": user_agent()}, timeout=60)
    resp.raise_for_status()
    facts = resp.json()["facts"]["us-gaap"]
    return {"annual": build_statements(facts), "quarterly": build_quarterly(facts), "trailing": build_trailing(facts)}


def fetch_statements(cik):
    """Annual statements."""
    return fetch_financials(cik)["annual"]


def valuation_basis(financials):
    """(table whose last column valuation should use, short label). Trailing figures when there are any."""
    trailing = financials["trailing"]
    if not trailing.empty:
        return trailing, "twelve months to"
    return financials["annual"], "fiscal year ended"
