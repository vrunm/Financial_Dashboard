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
LAST_YEAR = 2025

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
