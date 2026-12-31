import os
from datetime import date

SUMMARIZED_CSV = "./datasets/final/summarized_dataframe_sshleifer_distilbart-cnn-12-6.csv"
CLASSIFIED_CSV = "./datasets/final/classification_distilbert-base-uncased-finetuned-sst-2-english.csv"
TOPIC_EXTRACTED_CSV = "./datasets/final/topic_extraction_rakeNLTK.csv"
# Full 10-K item text, one column per item number.
FULL_TEXT_CSV = "./datasets/final/final_combined_dataset.csv"

SECTORS = {
    "AbbVie": "Pharmaceutical",
    "Pfizer": "Pharmaceutical",
    "Merck & Co.": "Pharmaceutical",
    "Alphabet Inc.": "Technology",
    "Meta": "Technology",
    "Microsoft Corporation": "Technology",
    "Mastercard": "Financial Services",
    "Costco": "Retail",
    "Coca-Cola": "Food and Beverages",
    "PepsiCo": "Food and Beverages",
}

SUMMARIZED_10Q_CSV = "./datasets/final/summarized_10q.csv"
CLASSIFIED_10Q_CSV = "./datasets/final/classification_10q.csv"
TOPIC_EXTRACTED_10Q_CSV = "./datasets/final/topic_extraction_10q.csv"

RAW_10K_CSV = "./datasets/raw/edgar_10k.csv"
RAW_10Q_CSV = "./datasets/raw/edgar_10q.csv"

# Dashboard company name -> SEC CIK. The names match the Company column of the final CSVs.
COMPANIES = {
    "AbbVie": 1551152,
    "Pfizer": 78003,
    "Merck & Co.": 310158,
    "Alphabet Inc.": 1652044,
    "Meta": 1326801,
    "Microsoft Corporation": 789019,
    "Mastercard": 1141391,
    "Costco": 909832,
    "Coca-Cola": 21344,
    "PepsiCo": 77476,
}

# Dashboard company name -> stock ticker. Alphabet uses GOOGL (class A shares).
TICKERS = {
    "AbbVie": "ABBV",
    "Pfizer": "PFE",
    "Merck & Co.": "MRK",
    "Alphabet Inc.": "GOOGL",
    "Meta": "META",
    "Microsoft Corporation": "MSFT",
    "Mastercard": "MA",
    "Costco": "COST",
    "Coca-Cola": "KO",
    "PepsiCo": "PEP",
}

FIRST_YEAR = 2017
# Follows the calendar, so 2026 filings are picked up without editing this file.
LAST_YEAR = date.today().year

# Section column name -> 10-K item number. Same names and order as the original dataset.
TENK_ITEMS = {
    "Business": "1",
    "Risk Factor": "1A",
    "Unresolved Staff Comments": "1B",
    "Properties": "2",
    "Legal Proceedings": "3",
    "Market for Registrant’s Common Equity, Related Stockholder Matters and Issuer Purchases of Equity Securities": "5",
    "Management’s Discussion and Analysis of Financial Condition and Results of Operations": "7",
    "Quantitative and Qualitative Disclosures About Market Risk": "7A",
    "Financial Statements and Supplementary Data": "8",
    "Controls and Procedures": "9A",
}

# Section name -> 20-F item number. Names shared with the 10-K are reused on purpose.
TWENTYF_ITEMS = {
    "Risk Factor": "3",
    "Business": "4",
    "Management’s Discussion and Analysis of Financial Condition and Results of Operations": "5",
    "Directors, Senior Management and Employees": "6",
    "Major Shareholders and Related Party Transactions": "7",
    "Financial Information and Legal Proceedings": "8",
    "Quantitative and Qualitative Disclosures About Market Risk": "11",
    "Controls and Procedures": "15",
}

# Section column name -> (part, item) for 10-Q. Names shared with the 10-K are reused on purpose.
TENQ_ITEMS = {
    "Financial Statements": ("I", "1"),
    "Management’s Discussion and Analysis of Financial Condition and Results of Operations": ("I", "2"),
    "Quantitative and Qualitative Disclosures About Market Risk": ("I", "3"),
    "Controls and Procedures": ("I", "4"),
    "Legal Proceedings": ("II", "1"),
    "Risk Factor": ("II", "1A"),
    "Unregistered Sales of Equity Securities and Use of Proceeds": ("II", "2"),
    "Defaults Upon Senior Securities": ("II", "3"),
    "Mine Safety Disclosures": ("II", "4"),
    "Other Information": ("II", "5"),
    "Exhibits": ("II", "6"),
}

WATCHLIST_PATH = os.environ.get("WATCHLIST_PATH", "./watchlist.json")

# Display name -> Yahoo Finance symbol.
FX_PAIRS = {"EUR/USD": "EURUSD=X", "GBP/USD": "GBPUSD=X", "USD/JPY": "JPY=X", "USD/INR": "INR=X",
            "USD/CNY": "CNY=X", "USD/CAD": "CAD=X", "USD/CHF": "CHF=X"}
COMMODITIES = {"Gold": "GC=F", "Silver": "SI=F", "Copper": "HG=F", "WTI crude oil": "CL=F",
               "Brent crude oil": "BZ=F", "Natural gas": "NG=F", "Wheat": "ZW=F"}
CRYPTO = {"Bitcoin": "BTC-USD", "Ethereum": "ETH-USD", "Solana": "SOL-USD", "XRP": "XRP-USD"}

# Crypto index name -> Yahoo Finance symbol. Yahoo has no usable history for these, only the latest quote.
CRYPTO_INDICES = {"CoinDesk Bitcoin Price Index": "^CDIXBX", "S&P Bitcoin Index": "^SPBTC",
                  "CoinDesk XRP Benchmark": "^CXRPR"}

# Index name -> Yahoo Finance symbol. Levels are in points. The DAX counts reinvested dividends; the others do not.
INDICES = {"S&P 500": "^GSPC", "DAX": "^GDAXI", "FTSE 100": "^FTSE",
           "Straits Times": "^STI", "KOSPI": "^KS11"}

# FRED series for the macro page: name -> (series id, transform). "yoy" is the percent change over 12 months,
# "level" is shown as published.
MACRO_SERIES = {
    "Federal funds rate (%)": ("FEDFUNDS", "level"),
    "Unemployment rate (%)": ("UNRATE", "level"),
    "CPI inflation, year on year (%)": ("CPIAUCSL", "yoy"),
    "Core PCE inflation, year on year (%)": ("PCEPILFE", "yoy"),
    "Real GDP growth, quarterly annualized (%)": ("A191RL1Q225SBEA", "level"),
    "10-year minus 2-year Treasury (pp)": ("T10Y2Y", "level"),
    "VIX volatility index": ("VIXCLS", "level"),
    "30-year mortgage rate (%)": ("MORTGAGE30US", "level"),
    "Initial jobless claims": ("ICSA", "level"),
}

# Historical stress windows: name -> (start, end). The portfolio return is measured from the first date's close
# to the last date's close.
STRESS_WINDOWS = {
    "2008 financial crisis (12 Sep 2008 to 9 Mar 2009)": ("2008-09-12", "2009-03-09"),
    "2011 US downgrade (29 Jul to 3 Oct 2011)": ("2011-07-29", "2011-10-03"),
    "2018 Q4 sell-off (28 Sep to 24 Dec 2018)": ("2018-09-28", "2018-12-24"),
    "COVID crash (19 Feb to 23 Mar 2020)": ("2020-02-19", "2020-03-23"),
    "2022 rate shock (3 Jan to 12 Oct 2022)": ("2022-01-03", "2022-10-12"),
}
