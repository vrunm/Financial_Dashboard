# Financial Dashboard

A dashboard for researching public companies, built on free data. It reads SEC filings (10-K, 10-Q and 8-K) and adds market data, risk tools and portfolio analysis.

- **Filing research:** summaries of each filing section, a sentiment score by period, key topics and keywords, redlines between periods, and search that cites its sources.
- **Market tools:** prices, financials and valuation, options, ownership, a screener, macro data and portfolio risk.
- **Outputs:** a watchlist with alerts, PDF and Excel reports, and a small read-only API.

Live app: [Financial Dashboard](https://vrunm-financial-dashboard-app-05vytr.streamlit.app/)

## **At a glance**
| | |
| --- | --- |
| Stack | Python, Streamlit, pandas, Altair. Hugging Face models (DistilBERT, DistilBART) for sentiment and summaries, run offline in a batch step |
| Data | SEC EDGAR and XBRL, FRED, Yahoo Finance (unofficial), Kenneth French data library. No paid feeds and no API keys |
| Design | A web app that reads pre-processed CSVs plus live public data. No database, no user accounts, no stored personal data |
| Quality | Lint and about 80 automated tests on every push (GitHub Actions); tests run without network access |
| Intended use | Research and prototyping. Not investment advice, and not a replacement for licensed terminal data |

**Limits to know about:** Yahoo Finance data is unofficial and can be delayed or rate limited. Filing summaries and sentiment cover ten companies; other pages work for any US-listed ticker. Model outputs (summaries, sentiment, tone) are aids to reading, not audited figures, so check important numbers against the filing. The password page for paper trading has no attempt limit, so keep that feature off public deployments. Alerts run only while a page is open.

## **Dashboard**
A strip at the top of every page shows each company's latest share price and daily change from Yahoo Finance (unofficial and possibly delayed). It refreshes every minute.

Pick an area in the sidebar:

| Area | What it shows | Source |
| --- | --- | --- |
| Filing research | Summaries, sentiment, comparisons, keyword search, redlines between periods and ranked search with citations (described below) | CSVs in `datasets/` |
| Company events | Recent 8-K, 10-K, 10-Q and other filings for any US-listed company, 8-K item meanings, tone of earnings releases and of a transcript you upload | SEC EDGAR |
| Watchlist & alerts | Saved watchlist with alerts for daily price moves, new filings, sentiment drops and new risk-factor phrases | Yahoo Finance, SEC EDGAR, CSVs |
| Price history | Adjusted prices, moving averages, volume, DAX and FTSE 100 companies, comparison with the S&P 500, DAX or FTSE 100, any extra ticker, CSV download | Yahoo Finance |
| Financials & valuation | Annual statements (up to six years), ratios, multiples, peer table and a simple DCF with editable assumptions, for any US-listed company | SEC XBRL; Yahoo Finance for market value |
| Portfolio & risk | Return, volatility, Sharpe ratio, beta, drawdown, historical value at risk, expected shortfall and correlations | Yahoo Finance |
| News & estimates | Headlines, price targets, recommendation counts, EPS and revenue estimates | Yahoo Finance |
| Ownership & short interest | Insider transactions, 13F institutional and fund holders, short interest, earnings surprise history | Yahoo Finance |
| Options | Chains, implied volatility smile and term structure, put/call ratios, Black-Scholes Greeks | Yahoo Finance |
| Screener | Filter companies by valuation, growth, margins and filing sentiment; add any ticker | SEC XBRL, Yahoo Finance, CSVs |
| Macro & calendars | Fed funds rate, inflation, unemployment, GDP growth, yield curve, VIX, mortgage rates, jobless claims; earnings and dividend dates | FRED; Yahoo Finance |
| Indices, FX, commodities, crypto | S&P 500, DAX and FTSE 100 levels, seven currency pairs, seven commodities and four cryptocurrencies, rebased for comparison | Yahoo Finance |
| Portfolio lab | Upload holdings (CSV), Fama-French five-factor exposure, historical stress tests, market shock estimates and a sampled efficient frontier | Yahoo Finance; Kenneth French data library |
| Reports & export | PDF company brief and Excel workbook | All of the above |
| Bonds & rates | Treasury yields, corporate credit spreads and company debt | FRED; SEC XBRL |
| Paper trading | Simulated market orders. Off by default | Alpaca paper account |

None of the data sources needs an API key.

### What is and is not included
- **2026 data.** The market pages already show data up to today. For filings, `LAST_YEAR` in `utils/config.py` now follows the calendar year, so running the data steps below picks up 2026 10-Q and 10-K filings as the SEC publishes them. The processed CSVs in the repository stop at fiscal 2025 until you run them.
- **German and UK companies.** DAX and FTSE 100 members are on the Price history page, and the three indices are also on the Indices page. Prices are in local currency (London shares mostly in pence) with no conversion. Filing research, financials, valuation, the screener, news, ownership and options do not cover these listings. London history starts in 2000 or later, because Yahoo's older data has unit errors. The member lists are a snapshot from 22 December 2026 in `utils/europe.py`.
- **Any company.** Event, ownership, options, financial and price pages accept any US-listed ticker or name, found through the SEC ticker list. Filing summaries and sentiment exist only for the ten companies below.
- **Earnings call transcripts** are not published by free sources. Upload or paste one you may use and it is scored with a word list. Earnings release (8-K item 2.02) text is scored the same way. This is a rough signal, not the fine-tuned model.
- **Alerts** are checked when the Watchlist page opens. The app runs nothing in the background and sends no messages. The list is saved in `watchlist.json` (ignored by git), which a hosted app may lose on restart.
- **Economic release calendar** is not included, because no free source offers one without a key. Earnings and dividend dates are included.
- **Not available for free:** real-time tick data, premium broker research and transcripts, messaging and terminal networks. Yahoo Finance is unofficial and may be delayed or rate limited.
- **Efficient frontier** is a sample of 5,000 random long-only portfolios, not an exact optimization, and uses past returns.

### API
A small read-only JSON API serves the companies, summaries, sentiment, passage search and financials:
```
pip install -r requirements-api.txt
uvicorn api:app --port 8000
```
Set `API_KEY` to require an `X-API-Key` header on every endpoint except `/health`. Interactive docs are at `/docs`. Paper trading needs a free Alpaca paper account.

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
The filing research area has six tabs. The processed data in the repository currently covers 10-K filings for fiscal years 2017-2021. Newer 10-K and 10-Q filings appear after running the processing step below.
- **Summaries**: section summaries for a company, filing type (10-K or 10-Q), year and quarter, with sentiment badges, optional keyword highlighting and a Markdown download. Each filing also shows the sentiment change and keyword changes from the previous period, topic mention counts (10-K filings with full text, currently 2017-2021), and an optional positive/negative grouping of sections.
- **Sentiment Trends**: signed sentiment (positive score, or minus the negative score) by company or sector over the years, and a section-by-year heatmap.
- **Compare**: two companies side by side.
- **Keywords**: top keyword phrases and a search across all summaries.
- **Filing changes**: a word-level redline of one section (for example risk factors) between two periods, with the share of text in common and the sentences added and removed.
- **Search**: passages from all stored filing text ranked by BM25, each result naming its company, filing, period and section. It matches words, not meaning, so related ideas in other words are not found.

Run it locally:
```
pip install -r requirements.txt
streamlit run app.py
```
Run the checks with `pip install -r requirements-dev.txt`, then `ruff check .` and `pytest`.
Pages that read the SEC site (company lookup, earnings releases) need `SEC_USER_AGENT` set to your name and email, or the SEC may refuse the request.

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




