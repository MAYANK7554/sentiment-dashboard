# Market Sentiment-to-Price Correlation Dashboard

Does news/social sentiment on a stock actually predict its next-day price move,
or do retail investors just assume it does? This project pulls real headlines,
scores them with VADER, lines them up against real price data, and reports the
correlation honestly — including if it's near zero.

## What it does

1. Pulls recent headlines per ticker from **NewsAPI** (and optionally Reddit
   posts via PRAW).
2. Scores each headline/post with **VADER** (rule-based sentiment, no training
   needed — tuned for short informal text).
3. Aggregates to one sentiment score per (ticker, day).
4. Pulls daily close prices via **yfinance** and computes each day's
   next-day return.
5. Merges sentiment and price on (ticker, date), computes **Pearson
   correlation** between sentiment and next-day return — per ticker and
   pooled — with sample size and p-value so you don't mistake noise for
   signal.
6. Builds an interactive **Plotly** HTML dashboard: scatter plot, per-ticker
   time series, and a correlation bar chart.

## Setup

```bash
cd sentiment-dashboard
pip install -r requirements.txt
cp .env.example .env
```

Edit `.env`:
- **NEWSAPI_KEY** — free at https://newsapi.org/register. Free tier: 100
  requests/day, headlines from the last ~30 days only, dev-use only (not for
  a production/public app).
- **REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET** (optional) — create a "script"
  app at https://www.reddit.com/prefs/apps. Free, no cost, but Reddit's API
  terms restrict commercial use of the data.

You only strictly need NewsAPI to run the pipeline — Reddit is an optional
second source.

## Run it

```bash
cd src
python main.py
```

This writes intermediate CSVs and the final dashboard to `output/`:
- `raw_sentiment.csv` — every headline/post + its VADER score
- `daily_sentiment.csv` — aggregated to one row per (ticker, day)
- `prices.csv` — daily close + next-day return per ticker
- `merged_sentiment_price.csv` — the joined dataset actually used for correlation
- `correlation_results.csv` — Pearson r, n, p-value per ticker + pooled
- `dashboard.html` — **open this in a browser**

## Configuration

Edit `src/config.py` to change:
- `TICKERS` — which 5–10 assets to analyze (defaults to a mix of mega-caps
  and volatile/retail-favorite names, since sentiment effects — if real —
  should show up more in the volatile names)
- `LOOKBACK_DAYS` — capped near 29 by NewsAPI's free-tier 30-day window
- `SUBREDDITS` — which subreddits to scan if Reddit is enabled

## Design decisions worth knowing about

- **Next-day return, not same-day.** Same-day sentiment vs. same-day price
  is contaminated — the news might be *reporting on* the price move, not
  predicting it. Next-day return is a cleaner (though still imperfect) test
  of whether sentiment has predictive value.
- **Correlation includes n and p-value, not just r.** A striking r on 5 data
  points is noise, not a finding. The dashboard and summary text call this
  out explicitly per ticker.
- **VADER limitation.** VADER is a general-purpose lexicon — it doesn't
  reliably score finance-specific phrasing (e.g. "beats earnings" or "guides
  lower" don't register as strongly positive/negative as a finance-tuned
  model would score them). This is a known, honest limitation, not a bug. If
  you want to push this further, swapping in a finance-tuned model (e.g.
  **FinBERT**) as a drop-in replacement for `sentiment.score_text()` is the
  natural next step and would make a good "v2" talking point.
- **The likely honest finding: weak or no correlation.** That's fine — it's
  the actual answer to "does sentiment predict price here," not a failed
  project. A near-zero, non-significant r across most tickers is a
  legitimate result worth writing up.

## Project structure

```
sentiment-dashboard/
├── requirements.txt
├── .env.example
├── README.md
├── output/                       # generated CSVs + dashboard.html
└── src/
    ├── config.py                 # tickers, dates, API keys
    ├── news_fetcher.py           # NewsAPI headlines
    ├── reddit_fetcher.py         # optional Reddit posts (PRAW)
    ├── sentiment.py              # VADER scoring + daily aggregation
    ├── price_fetcher.py          # yfinance prices + returns
    ├── analysis.py               # merge + Pearson correlation + summary
    ├── visualize.py              # Plotly dashboard builder
    └── main.py                   # runs the full pipeline
```

## Extending it

- Swap VADER for FinBERT (`transformers` pipeline) to see if a
  finance-tuned model finds a signal VADER misses.
- Add crypto: yfinance supports tickers like `BTC-USD`, `ETH-USD` directly —
  just add them to `TICKERS`.
- Test different lag windows (same-day, 2-day, 3-day) instead of just
  next-day, to see if the effect (if any) shows up on a different horizon.
- Weight headlines by source credibility or reach instead of a flat mean.
