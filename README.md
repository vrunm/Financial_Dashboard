# Financial Dashboard

**Company research, market data and portfolio analytics in one workspace.**

[**Live app**](https://vrunm-financial-dashboard-app-05vytr.streamlit.app/) · [Features](#features) · [API](#api) · [Running it](#running-it)

![Backtest results for a DAX strategy, compared with an equal-weight holding and the index](dashboard-backtest.png)

<sub>Example: momentum on today's DAX members, 2022 to 2026. Using today's members flatters past results (survivorship bias).</sub>

## **Overview**

Financial Dashboard brings SEC filings, financial statements, market data and risk analysis together, built on public data sources.

| Capability | What it does |
| --- | --- |
| **Company overview** | Shows price, valuation, latest results, a one-year chart and recent filings on one page. |
| **Filing research** | Compares 10-K, 10-Q and 20-F filings across periods and searches them with cited passages. |
| **Full-text filing search** | Finds every SEC filer that mentions a word or phrase. |
| **Financials and valuation** | Presents statements, ratios, peer multiples with high, mean, median and low, and a discounted cash flow model. |
| **Portfolio and risk** | Measures returns, drawdown, value at risk, factor exposure and historical stress scenarios. |
| **Strategy backtesting** | Tests monthly stock-selection rules against benchmarks and 1,000 random portfolios. |
| **Monitoring and reporting** | Tracks a watchlist and exports PDF briefs and Excel workbooks. |

## **Quick start**

```bash
git clone https://github.com/vrunm/Financial_Dashboard.git
cd Financial_Dashboard
pip install -r requirements.txt
SEC_USER_AGENT="Your Name your@email.com" streamlit run app.py
```

## **Contents**
- [At a glance](#at-a-glance)
- [Coverage](#coverage)
- [Features](#features)
- [API](#api)
- [Running it](#running-it)
- [Refreshing the filing data](#refreshing-the-filing-data)
- [Project layout](#project-layout)
- [Limits](#limits)
- [Data](#data), [Sentiment Analysis](#sentiment-analysis), [Summarization](#summarization)

## **At a glance**
| | |
| --- | --- |
| Stack | Python, Streamlit, pandas, Altair. Hugging Face models (DistilBERT, DistilBART) for sentiment and summaries, run offline in a batch step |
| Data | SEC EDGAR and XBRL, FRED, Yahoo Finance (unofficial), Kenneth French data library. No paid feeds. Keys are needed only for the optional paper trading and written answers |
| Design | A web app that reads pre-processed CSVs plus live public data. No database and no user accounts. The only thing it saves is the watchlist file |
| Quality | Lint and automated tests on every push (GitHub Actions); tests run without network access |
| Intended use | Research and prototyping. Not investment advice, and not a replacement for licensed terminal data |

## **Coverage**

| What | Which companies |
| --- | --- |
| 10-K summaries and sentiment | Ten companies (below), fiscal 2017-2021. Alphabet has no 2017 filing |
| 10-Q summaries and sentiment | AbbVie, Merck and Pfizer, 2017 Q1 to 2025 Q3; Alphabet, 2017 Q1 to 2022 Q1 |
| Filing text, changes and search | Any company that files 10-K, 10-Q or 20-F reports, loaded on request |
| Search across all filings | Every SEC filer, filings since 2001 |
| Backtests | The ten companies plus US tickers you add, DAX, FTSE 100, Straits Times and KOSPI 200 |
| Company events, financials, valuation, options, ownership, news, reports | Any US-listed company the data source covers |
| Price history | Any Yahoo Finance symbol, with pickers for the ten companies, 40 DAX, 100 FTSE 100, 30 Straits Times and 200 KOSPI 200 companies |
| Index levels | S&P 500, DAX, FTSE 100, Straits Times, KOSPI |

The ten companies with filing research: AbbVie, Pfizer, Merck (pharmaceutical); Alphabet, Meta, Microsoft (technology); Costco (retail); Mastercard (financial services); Coca-Cola, PepsiCo (food and beverages).

## **Features**
A strip at the top of every page except Company overview shows the ten companies' latest share price and daily change. It refreshes every minute. The sidebar groups pages into Company, Filings, Markets, and Portfolio & strategy. Only the chosen page loads its data.

### Company overview
The landing page. For any US-listed company it shows share price, market cap, P/E and EV/EBITDA, the latest revenue, net income, free cash flow and net margin, a one-year price chart and the most recent filings with links. Each source is named with its date, and one that fails does not hide the others.

### Filing research
Reads the processed CSVs in `datasets/`. Summaries come from `sshleifer/distilbart-cnn-12-6`, sentiment from `distilbert-base-uncased-finetuned-sst-2-english` run on each summary, and keywords from RAKE. It has six tabs:

- **Summaries:** pick a company, 10-K or 10-Q, year and quarter in the sidebar, then all sections or chosen ones.
  - Each section shows its summary, a positive or negative label with the model's score, and the change from the previous period.
  - Headline figures: average signed sentiment (the score, negated when the label is negative), change from the previous period, and counts of positive and negative sections.
  - **Changes from the previous period** lists keyword phrases that are new or gone. For 10-K filings with full text it also counts how often topics are mentioned in each year.
  - Options: highlight important words (with their RAKE scores), group sections into positive and negative columns, and download the summary as Markdown.
- **Sentiment Trends:** average signed sentiment over time by company or sector, filtered by sector, plus a section-by-period heatmap for one company.
- **Compare:** two companies' sentiment over time on one chart, and a table of their averages by section.
- **Keywords:** the highest-scoring keyword phrases for one company or all, and a text search across all summaries.
- **Filing changes:** a word-level redline of one section (risk factors first) between any two periods, with the share of text in common and the number of sentences added and removed.
- **Search:** passages from the stored filing text, matched by words (BM25) and by meaning, each with company, filing, period and section, with your words marked.

### Research any company
For any company that files 10-K, 10-Q or 20-F reports with the SEC (20-F is the annual report of many foreign companies). Pick up to six filings from the last four years and the app reads them from EDGAR.
- **Search & ask:** passages matched by words and by meaning (`minishlab/potion-base-8M`, about 30 MB, downloaded on first use).
- **Changes:** the same period-to-period comparison as under Filing research, over whole sections. Very long sections list the added and removed sentences.
- **Read & tone:** each section's text and its word-list tone score.

Exhibits and financial statements are skipped. A 20-F without standard item headings is read as one document, financial statements included. 40-F filings are not covered, and financials and valuation do not cover 20-F figures. There are no model summaries for these companies. EDGAR refuses filing downloads without a contact in `SEC_USER_AGENT`.

**Written answers (off by default).** Claude can answer a question from the retrieved passages and cite each one. Every question is billed to your Anthropic API key, typically a few US cents. Set these in `.streamlit/secrets.toml` or as environment variables:
```toml
ANSWERS_ENABLED = "true"
ANTHROPIC_API_KEY = "your key"
ANSWERS_PASSWORD = "a long password you choose"
```
The password is what protects your key on a public deployment. A session is limited to 20 questions, but there is no limit on password attempts, so choose a long one and set a spend limit in the Claude Console.

### Search all filings
Finds which filings mention a word or phrase, across every company that files with the SEC. Choose the forms (10-K, 10-Q, 8-K, 20-F, 40-F, 6-K) and the filing dates, and download a page of results as CSV.

It uses the search behind SEC EDGAR, which is not a documented API and can fail or change. Results have no text snippets and include exhibits and amendments. The count stops at 10,000 documents, so a broad term does not list every company.

### Company events
For any US-listed company, from SEC EDGAR:
- Recent filings (8-K, 10-K, 10-Q, S-3, S-8, DEF 14A, Form 4, SC 13D and 13G) with links, and the meaning of each 8-K item number.
- Tone of an earnings release (8-K item 2.02), with its most positive and most negative paragraphs.
- Tone of a call transcript that you upload or paste, scored separately for prepared remarks and questions when the split can be found. Nothing is stored.

Tone is a count of positive and negative words from a fixed list, from -1 to 1. It is not the sentiment model.

### Watchlist & alerts
Add any US-listed company. When the page opens it reports:
- a daily price move of at least the chosen percentage (default 5%),
- new 8-K, 10-K or 10-Q filings since you last marked them as seen,
- a drop in filing sentiment of at least the chosen amount (default 0.3),
- new keyword phrases in the latest risk factors.

The last two work only for companies with filing data. The list is saved in `watchlist.json` (ignored by git). Nothing runs in the background and no messages are sent.

### Price history
- Choose from the ten companies, the DAX, FTSE 100, Straits Times and KOSPI 200 pickers, or type any Yahoo Finance symbols.
- Periods of 1, 3, 5 or 10 years, or all. Prices are adjusted for splits and dividends.
- One series shows price and volume, with optional 50 and 200 day averages. Several are rebased to 100 on their first shared date.
- Compare with any of the five indices, and download the prices as CSV.

**Outside the US:** prices are in local currency with no conversion: euros (DAX), pence (most of London), Singapore dollars and Korean won. A few London and Singapore shares are quoted in US dollars or euros. The DAX counts reinvested dividends and the other four indices do not, so comparisons with it are not like for like. Some histories start late because Yahoo's older data has unit errors, negative prices or unexplained jumps (London starts in 2000 or later). Member lists are a snapshot from 22 December 2026 in `utils/world.py`.

### Financials & valuation
Figures from XBRL data for companies that report under US GAAP tags: up to six fiscal years, the last eight quarters, and the trailing twelve months.
- **Statements:** income statement, balance sheet and cash flow lines, with CSV download.
- **Ratios:** gross, operating, net and free cash flow margins, return on assets and equity, current ratio, debt to equity, interest coverage and revenue growth, with charts.
- **Valuation:** market cap, P/E, EV/EBITDA, price to sales and book, EV to sales and free cash flow yield, using today's market value and the trailing twelve months (the last fiscal year if those are not available). Includes a two-stage discounted cash flow where you set growth, discount rate, terminal growth and years.
- **Peer valuation:** the same multiples side by side for the selected company, any tickers you add and, optionally, the ten companies (up to 20 in all). Companies that cannot be valued say why. High, mean, median and low are shown below the table, leaving out missing and negative multiples (negative free cash flow yields are kept), and the comparison downloads as Excel.

### Portfolio & risk
Pick holdings from the ten companies and enter weights. Shows total and annualized return, volatility, Sharpe and Sortino ratios, monthly hit rate, beta, maximum drawdown, one-day 95% value at risk and expected shortfall, each next to the S&P 500, with a growth chart and a correlation table. Weights are treated as rebalanced daily, with no fees or taxes.

### News & estimates
Yahoo Finance headlines, price targets, recommendation counts, and EPS and revenue estimates.

### Ownership & short interest
Insider purchases and sales, largest institutions (13F) and funds, short interest, and reported EPS against estimates.

### Options
Option chains by expiry near the current price, with Black-Scholes delta, gamma, vega, theta and rho (no dividends). Also put/call ratios, the implied volatility smile and the term structure. You set the risk-free rate.

### Screener
Filter by market cap, P/E, price to sales and book, EV/EBITDA, free cash flow yield, revenue growth, net margin, return on equity and filing sentiment. Add more US tickers and download the results. The first load is slow.

### Macro & calendars
- **Economy (FRED):** federal funds rate, unemployment, CPI and core PCE inflation, real GDP growth, 10-year minus 2-year Treasury spread, VIX, 30-year mortgage rate and jobless claims.
- **Calendar (Yahoo):** next earnings, ex-dividend and dividend payment dates for the ten companies.

### Indices, FX, commodities, crypto
The five index levels, seven currency pairs, seven commodities (front-month futures) and four cryptocurrencies, with the change over the chosen period and a rebased chart. The indices view also shows each index's latest level and daily change. The crypto view does the same for two Bitcoin indices (CoinDesk, S&P) and the CoinDesk XRP benchmark, which Yahoo gives no history for. Green is up and red is down for every market, including Korea, where local screens usually use red for up and blue for down.

### Portfolio lab
Upload a CSV with a `ticker` column and a `weight`, `value` or `shares` column, or pick from the ten companies. No currency conversion is done, so use US-dollar holdings.
```
ticker,shares
PFE,100
MSFT,20
```
- **Factor exposure:** regression on the five Fama-French factors, with alpha, R-squared and t-statistics.
- **Stress tests:** returns over the 2008 crisis, 2011 downgrade, late 2018, the COVID crash and 2022, plus estimated moves for market falls of 10, 20 and 30% using beta.
- **Efficient frontier:** 5,000 random long-only portfolios, marking the highest Sharpe ratio, the lowest volatility and yours.

### Strategy lab
Backtests three monthly rules on the ten companies (plus US tickers you add), DAX, FTSE 100, Straits Times or KOSPI 200 lists:
- **Momentum:** the best returns over the past twelve months, leaving out the latest month.
- **Mean reversion:** the biggest falls in the latest month.
- **Seasonality:** the best average return in the coming calendar month, using earlier years only.

The chosen number of stocks is bought in equal amounts at the close after each month-end signal, with a trading cost you set. Results show return, volatility, Sharpe, Sortino, max drawdown, monthly hit rate, turnover and beta, next to an equal-weight holding of the same list and the market index. The lists are today's members, so results are flattered by survivorship bias.

**Random-portfolio test** compares the rule with 1,000 random portfolios that hold as many stocks over the same months, drawn from the stocks the rule could choose from. It shows the share of them the rule beat, on annualized return before trading costs. Costs are left out because random picks trade far more, which would flatter the rule. It does not look at risk, or correct for survivorship bias or for trying many settings.

### Reports & export
For one company: a PDF brief (price, latest filing sentiment and summaries, key financials, alerts) and an Excel workbook (statements, ratios, filing summaries).

### Bonds & rates
Treasury yields (3 month, 2, 10 and 30 year), corporate credit spreads, and a company's total debt, cash and interest expense. It does not price individual bonds.

### Paper trading
Off by default. Places whole-share market orders for the ten companies in your own [Alpaca](https://alpaca.markets) paper account, and shows the account, positions and recent orders. The endpoint is fixed to paper trading in `utils/paper.py`, so the app cannot place real orders.

Run it locally. Add these to `.streamlit/secrets.toml` (ignored by git) or set them as environment variables:
```toml
ALPACA_PAPER_ENABLED = "true"
ALPACA_API_KEY = "your paper key"
ALPACA_SECRET_KEY = "your paper secret"
PAPER_TRADING_PASSWORD = "a long password you choose"
```
Do not add these to a public deployment. The password page has no limit on login attempts.

### What the measures mean
| Measure | Meaning |
| --- | --- |
| Total and annualized return | The gain over the whole period, and the yearly rate that adds up to it |
| Volatility | How widely returns swing |
| Sharpe ratio | Return above the risk-free rate for each unit of volatility. Higher is better |
| Sortino ratio | Like Sharpe, but only counts downward swings |
| Max drawdown | The biggest fall from a high point before recovering |
| Hit rate | The share of months that ended with a gain |
| Turnover | How much of a strategy's portfolio is replaced each year |
| Beta | How strongly returns move with the index |
| Value at risk and expected shortfall | The loss exceeded on 1 day in 20, and the average loss on those days |

A backtest replays a trading rule over past prices. It shows what would have happened, not what will.

## **API**
A read-only JSON API over the same data:
```
pip install -r requirements-api.txt
uvicorn api:app --port 8000
```

| Endpoint | Returns |
| --- | --- |
| `GET /health` | Status |
| `GET /companies` | The ten companies with ticker, CIK and sector |
| `GET /summaries?company=Pfizer&form=10-K&year=2021` | Section summaries and sentiment (`form`, `year` and `quarter` are optional) |
| `GET /sentiment?company=Pfizer` | Average signed sentiment by period |
| `GET /search?q=tariffs&limit=10` | Ranked passages |
| `GET /financials/PFE` | Annual statements for one of the ten companies |

Set `API_KEY` to require an `X-API-Key` header on every endpoint except `/health`. Interactive docs are at `/docs`.

## **Running it**
```
pip install -r requirements.txt
streamlit run app.py
```
Run the checks with `pip install -r requirements-dev.txt`, then `ruff check .` and `pytest`.

**Settings** (all optional):

| Name | Purpose |
| --- | --- |
| `SEC_USER_AGENT` | Your name and email. The app sends a generic name without it, which the SEC may refuse. On Streamlit add it as a top-level secret |
| `WATCHLIST_PATH` | Where the watchlist is saved |
| `API_KEY` | Protects the API |
| `ALPACA_*`, `PAPER_TRADING_PASSWORD` | Paper trading |

**On Streamlit Community Cloud:**
1. At [share.streamlit.io](https://share.streamlit.io), create an app from this repository, branch `main`, main file `app.py`. Packages are installed from `requirements.txt`.
2. Under the app's **Settings → Secrets**, add your contact line so the SEC accepts filing downloads:
```toml
SEC_USER_AGENT = "Your Name your@email.com"
```
3. Each push to `main` redeploys the app. If a change does not show, choose **Reboot** in the app's menu.

## **Refreshing the filing data**
Install `requirements-pipeline.txt`, then:
```
SEC_USER_AGENT="Your Name your@email.com" python 1.data_extraction.py   # download 10-K and 10-Q items from SEC EDGAR
python 6.process_filings.py                                             # summaries, sentiment, keywords (slow on CPU)
```
Both scripts skip filings already processed, so they can be stopped and run again. `datasets/raw/` already holds more downloaded filings than have been summarized, so the second step alone extends the coverage. It is much faster on a GPU: upload `datasets/` as a Kaggle Dataset, run `kaggle_process_filings.ipynb`, and copy the CSVs it produces into `datasets/final/`.

## **Project layout**
| Path | Contents |
| --- | --- |
| `app.py` | Streamlit entry point and the filing research tabs |
| `api.py` | The JSON API |
| `utils/*_views.py`, `utils/paper_view.py` | The other pages |
| `utils/` (rest) | Data loading, data sources and calculations |
| `utils/world.py` | Member lists and quote currencies outside the US |
| `1.data_extraction.py`, `6.process_filings.py` | The filing data pipeline |
| `2.` to `5.` scripts | Model training and experiments |
| `datasets/` | Raw, labeled and processed CSVs |
| `tests/` | Tests |

## **Limits**
- Yahoo Finance data is unofficial and can be delayed, wrong or rate limited.
- Model outputs (summaries, sentiment, tone) are aids to reading, not audited figures. Summaries can contain statements that are not in the filing, so check anything important against the source.
- Most filing text is cut to 6,000 characters per section, so long sections are summarized, compared and searched in part. Research any company reads whole sections.
- Written answers use Claude Opus 5.6, which needs 30-day data retention on the Anthropic account. Server-side refusal fallbacks are on.
- The non-US price lists have price data and backtests only, apart from 20-F filings under Research any company. Filing research, financials, valuation, the screener, news, ownership and options pages do not have pickers for them.
- Free sources do not provide call transcripts, an economic release calendar, real-time ticks or broker research.
- A hosted app may lose the watchlist on restart.

## **Data**
The filings come from the free SEC EDGAR API and are split into their numbered items: annual 10-K reports and quarterly 10-Q reports for Q1 to Q3 (the fourth quarter is part of the 10-K). For a 10-Q the items are Part I Items 1 to 4 and Part II Items 1 to 6.

The original 2017-2021 10-K text was extracted with the SEC ExtractorAPI. Later 10-Ks and the 10-Qs come from EDGAR through `utils/edgar.py`.

<img src="data_snap.png">

## **Sentiment Analysis**
These are the fine-tuning experiments. The dashboard's stored results come from the off-the-shelf models named under Filing research, so the scores below do not describe the labels shown in the app.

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
