# Financial Dashboard For Annual 10K Reports

A financial dashboard that consolidates all of a business's critical observations in one place using the information obtained from the annual 10K Filings of the companies.
The financial dashboard contains:
- **Insights and summaries** for different sections from annual corporate filings.
- **Sentiment-based score** that measures the company's performance over a certain time period.
- Identification of **Important topics** and **Frequently occuring** words mentioned in the report. 

The Financial Dashboard for Market Intelligence has been deployed on Streamlit.

The app can be viewed here: [Financial Dashboard](https://vrunm-financial-dashboard-app-05vytr.streamlit.app/)

## **Dashboard**
A strip at the top of every page shows each company's latest share price and daily change from Yahoo Finance (unofficial and possibly delayed). It refreshes every minute.

Pick an area in the sidebar:

| Area | What it shows | Source |
| --- | --- | --- |
| Filing research | Summaries, sentiment, comparisons and keyword search (described below) | CSVs in `datasets/final/` |
| Price history | Adjusted prices, moving averages, volume, comparison with the S&P 500, CSV download | Yahoo Finance |
| Financials & valuation | Annual statements (up to six years), ratios, multiples, peer table and a simple DCF with editable assumptions | SEC XBRL; Yahoo Finance for market value |
| Portfolio & risk | Return, volatility, Sharpe ratio, beta, drawdown, historical value at risk, expected shortfall and correlations | Yahoo Finance |
| News & estimates | Headlines, price targets, recommendation counts, EPS and revenue estimates | Yahoo Finance |
| Bonds & rates | Treasury yields, corporate credit spreads and company debt | FRED; SEC XBRL |
| Paper trading | Simulated market orders. Off by default | Alpaca paper account |

None of the data sources needs an API key. Paper trading needs a free Alpaca paper account.

### Limits
- This is not a replacement for a Bloomberg or AlphaSense terminal.
- It does not have prices or yields of individual company bonds.
- Multiples use today's market value and the **last fiscal year**, not the trailing twelve months, so P/E can differ widely from other sites. The valuation page shows Yahoo's trailing P/E next to it.
- Total debt is approximate and leaves out most leases.
- A figure that is not found under the standard XBRL tags shows as N/A. For example, EV/EBITDA is not available for Pfizer, Merck or Alphabet.
- Yahoo Finance access is unofficial and can break or be rate limited.
- FRED offers only about three years of the ICE BofA spread series.
- Before relying on or sharing this data in a public app, check each provider's terms. This includes Yahoo, ICE and Moody's.
- Nothing here is investment advice.

### SEC contact
SEC asks automated clients to identify themselves. The app sends a generic name unless the `SEC_USER_AGENT` environment variable is set. On Streamlit, add it as a top-level secret, which Streamlit also exposes as an environment variable.

### Paper trading
Orders go only to Alpaca's paper endpoint, which is fixed in `utils/paper.py`; the app cannot place real orders. Run it locally. Add these to `.streamlit/secrets.toml` (ignored by git) or set them as environment variables:
```toml
ALPACA_PAPER_ENABLED = "true"
ALPACA_API_KEY = "your paper key"
ALPACA_SECRET_KEY = "your paper secret"
PAPER_TRADING_PASSWORD = "a long password you choose"
```
Do not add these to a public deployment. The password page has no limit on login attempts.

## **Filing research**
The filing research area has four tabs. The processed data in the repository currently covers 10-K filings for fiscal years 2017-2021. Newer 10-K and 10-Q filings appear after running the processing step below.
- **Summaries**: section summaries for a company, filing type (10-K or 10-Q), year and quarter, with sentiment badges, optional keyword highlighting and a Markdown download. Each filing also shows the sentiment change and keyword changes from the previous period, topic mention counts (10-K filings with full text, currently 2017-2021), and an optional positive/negative grouping of sections.
- **Sentiment Trends**: signed sentiment (positive score, or minus the negative score) by company or sector over the years, and a section-by-year heatmap.
- **Compare**: two companies side by side.
- **Keywords**: top keyword phrases and a search across all summaries.

Run it locally:
```
pip install -r requirements.txt
streamlit run app.py
```
Run the checks with `pip install -r requirements-dev.txt`, then `ruff check .` and `pytest`.

To refresh the data, install `requirements-pipeline.txt` and run:
```
SEC_USER_AGENT="Your Name your@email.com" python 1.data_extraction.py   # download 10-K and 10-Q items from SEC EDGAR
python 6.process_filings.py                                             # summaries, sentiment, topics (slow on CPU)
```
EDGAR needs a name and contact email in the User-Agent, so the extraction script reads it from `SEC_USER_AGENT`.
Step 2 is much faster on a GPU: upload the `datasets/` folder as a Kaggle Dataset, run `kaggle_process_filings.ipynb`
there, and copy the CSVs it produces into `datasets/final/`.

## **Data**
To extract the text from the SEC filing, the SEC’s ExtractorAPI was used. The API can extract any text section from 10-Q, 10-K, and 8-K SEC filings, and returns the extracted content in cleaned and standardized text or HTML format.
The filings come from the free SEC EDGAR API. They cover fiscal years 2017 to 2025: the annual 10-K and the quarterly 10-Q reports for Q1 to Q3 (the fourth quarter is part of the 10-K). For a 10-Q the items are Part I Items 1 to 4 and Part II Items 1 to 6. The ten companies are listed below, organized by sector:
1. Pharmaceutical:
Abbvie, Pfizer, Merck
2. Technology:
Alphabet, Meta, Microsoft
3. Retail:
Costco
4. Financial Services:
Mastercard
5. Food and Beverages:
Coca Cola, Pepsico

The can be viewed as
<img src="data_snap.png"> 

## **Sentiment Analysis**
A local cross validation split was created by randomly sampling rows from the records of the companies across sectors like Technology, Finance, Retail and Pharma.

<a href="https://github.com/vrunm/Financial_Dashboard/blob/main/meta_10K.pdf" class="image fit" > A sample 10k report for Meta can be viewed here</a>

The RoBERTa, FinBERT and DistilBERT models were fine-tuned for sentiment analysis. The best results were obtained using the fine-tuned **DistilBERT** model. It achieved an Accuracy of 91.11% and an ROC-AUC Score of 0.972.


| Model | Accuracy | F1 | AUC |
| ----- | ------ | -------- | ------------------ | 
| Roberta | 0.662 | 0.656 | 0.628 |
| FinBERT | 0.746 | 0.682 | 0.721 | 
| DistilBERT | 0.911 | 0.914 | 0.972 |

## **Summarization**

For the summarization task, the data of Pfizer, Costco and Meta was labeled and used. A local cross validation split was created by randomly sampling rows from the records of these companies.
Text summarization was carried out using these three transformers models:

The T5, DistilPEGASUS and DistilBART models were fine-tuned for summarization. The best results were obtained using the fine-tuned **DistilBART** model. It achieved an ROUGE-L Score of 67.7%.


| Model | ROUGUE-1 | ROUGUE-2 | ROUGUE-L | ROUGUE-LSUM
| ----- | ------ | -------- | ------------------ | ------------------|
| T5| 32.22 | 28.5 | 31.5| 31.5 |
| DistilPEGASUS | 48.32 | 34.48 |43.51| 31.50 |
| DistilBART | 72.28 | 61.15 | 67.70 | 71 |



## **Identifying Important Keywords**

RAKE NLTK was used to identify important keywords from the generated summaries.




