"""Excel workbooks and PDF briefs for download. No Streamlit calls."""
import io

import pandas as pd

REPLACEMENTS = {"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-",
                "•": "-", " ": " "}


def to_excel(sheets):
    """{sheet name: DataFrame} -> .xlsx bytes. Sheet names are cut to Excel's 31 characters."""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, frame in sheets.items():
            frame.to_excel(writer, sheet_name=name[:31], index=not isinstance(frame.index, pd.RangeIndex))
    return buffer.getvalue()


def pdf_safe(text):
    """The built-in PDF fonts cover Latin-1 only, so other characters are replaced."""
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    return text.encode("latin-1", "replace").decode("latin-1")


def to_pdf(title, sections):
    """sections: list of (heading, text or DataFrame) -> PDF bytes. Tables are drawn as rows of text."""
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.multi_cell(0, 9, pdf_safe(title), new_x="LMARGIN", new_y="NEXT")
    for heading, body in sections:
        pdf.ln(3)
        pdf.set_font("Helvetica", "B", 12)
        pdf.multi_cell(0, 7, pdf_safe(heading), new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        if isinstance(body, pd.DataFrame):
            body = body.to_string(max_colwidth=40)
            pdf.set_font("Courier", "", 7)
        pdf.multi_cell(0, 5, pdf_safe(str(body)), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())


def company_brief(company, ticker, quote, summary_rows, statements, alerts):
    """Sections for `to_pdf`: price, latest filing sentiment and summaries, key financials and alerts."""
    sections = []
    if quote:
        change = "n/a" if quote[1] is None else f"{quote[1]:+.2f}%"
        sections.append(("Price", f"{ticker}: ${quote[0]:,.2f} ({change}) as of {quote[2]}. "
                                  "Yahoo Finance, may be delayed."))
    if statements is not None and not statements.empty:
        lines = ["Revenue", "Net income", "Operating cash flow", "Free cash flow", "Total debt"]
        sections.append(("Key financials (USD millions, by fiscal year end)",
                         (statements.loc[lines].astype(float) / 1e6).round(0).fillna(0).astype(int)))
    if summary_rows is not None and not summary_rows.empty:
        first = summary_rows.iloc[0]
        sections.append((f"Latest filing: {first.Form} {first.Period}",
                         f"Mean sentiment {summary_rows.Signed.mean():+.2f} across {len(summary_rows)} sections."))
        for row in summary_rows.itertuples():
            sections.append((f"{row.Section} ({row.Label.title()}, {row.Score:.2f})", row.Summary))
    if alerts:
        sections.append(("Alerts", "\n".join(f"- {m}" for m in alerts)))
    return sections
