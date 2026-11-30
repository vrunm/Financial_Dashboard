"""Download 10-K and 10-Q filings from SEC EDGAR and extract their items.

Writes datasets/raw/edgar_10k.csv and datasets/raw/edgar_10q.csv. Filings already present in either the raw CSV
or the final summarized CSV are skipped, so the script can be stopped and re-run.

    SEC_USER_AGENT="Your Name your@email.com" python 1.data_extraction.py
"""
import os

import pandas as pd

import utils.config as config
from utils.edgar import EdgarClient, extract_filing


def known_keys(*paths):
    keys = set()
    for path in paths:
        if os.path.exists(path):
            df = pd.read_csv(path)
            quarter = df["Quarter"] if "Quarter" in df else 0
            keys |= set(zip(df["Company"], df["Year"].astype(int), quarter if "Quarter" in df else [0] * len(df)))
    return keys


def append_row(path, row):
    pd.DataFrame([row]).to_csv(path, mode="a", header=not os.path.exists(path), index=False)


def main():
    client = EdgarClient()
    done = {
        "10-K": known_keys(config.RAW_10K_CSV, config.SUMMARIZED_CSV),
        "10-Q": known_keys(config.RAW_10Q_CSV, config.SUMMARIZED_10Q_CSV),
    }
    for company, cik in config.COMPANIES.items():
        for filing in client.list_filings(cik):
            if not config.FIRST_YEAR <= filing.year <= config.LAST_YEAR:
                continue
            if filing.form == "10-Q" and not 1 <= filing.quarter <= 3:
                continue
            key = (company, filing.year, filing.quarter)
            if key in done[filing.form]:
                continue
            columns = config.TENK_ITEMS if filing.form == "10-K" else config.TENQ_ITEMS
            row = {"Company": company, "Year": filing.year}
            if filing.form == "10-Q":
                row["Quarter"] = filing.quarter
            row.update(extract_filing(client, filing, columns))
            append_row(config.RAW_10K_CSV if filing.form == "10-K" else config.RAW_10Q_CSV, row)
            print(f"{company} {filing.form} {filing.year} Q{filing.quarter}", flush=True)


if __name__ == "__main__":
    main()
