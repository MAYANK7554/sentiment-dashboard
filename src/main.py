"""
Runs the full pipeline end-to-end:
  1. Pull news headlines (NewsAPI) and optionally Reddit posts
  2. Score sentiment with VADER
  3. Aggregate to daily sentiment per ticker
  4. Pull price data (yfinance) and compute next-day returns
  5. Merge sentiment + price, compute correlation
  6. Build an interactive HTML dashboard

Usage:
    python src/main.py
"""
import os
import sys

import pandas as pd

import config
import news_fetcher
import reddit_fetcher
import sentiment
import price_fetcher
import analysis
import visualize


def run():
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)

    if not config.USE_NEWSAPI and not config.USE_REDDIT:
        print(
            "No data source configured. Set NEWSAPI_KEY (and/or REDDIT_CLIENT_ID/"
            "REDDIT_CLIENT_SECRET) in a .env file — see .env.example.",
            file=sys.stderr,
        )
        sys.exit(1)

    # 1. Collect raw text data
    print("=== Step 1: Fetching headlines / posts ===")
    frames = []
    if config.USE_NEWSAPI:
        frames.append(news_fetcher.fetch_all_headlines())
    else:
        print("NEWSAPI_KEY not set — skipping NewsAPI.")
    if config.USE_REDDIT:
        frames.append(reddit_fetcher.fetch_all_reddit_posts())

    raw = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if raw.empty:
        print("No headlines/posts were fetched. Check your API keys and try again.", file=sys.stderr)
        sys.exit(1)
    raw.to_csv(config.RAW_SENTIMENT_CSV, index=False)
    print(f"Saved {len(raw)} raw items -> {config.RAW_SENTIMENT_CSV}")

    # 2. Score sentiment
    print("\n=== Step 2: Scoring sentiment (VADER) ===")
    scored = sentiment.score_dataframe(raw)

    # 3. Aggregate daily
    print("\n=== Step 3: Aggregating to daily sentiment per ticker ===")
    daily = sentiment.aggregate_daily_sentiment(scored)
    daily.to_csv(config.DAILY_SENTIMENT_CSV, index=False)
    print(f"Saved daily sentiment ({len(daily)} ticker-days) -> {config.DAILY_SENTIMENT_CSV}")

    # 4. Fetch prices
    print("\n=== Step 4: Fetching price data (yfinance) ===")
    prices = price_fetcher.fetch_prices()
    prices.to_csv(config.PRICE_CSV, index=False)
    print(f"Saved price data ({len(prices)} rows) -> {config.PRICE_CSV}")

    # 5. Merge + correlate
    print("\n=== Step 5: Merging and computing correlation ===")
    merged = analysis.merge_sentiment_and_price(daily, prices)
    if merged.empty:
        print(
            "No overlapping (ticker, date) rows between sentiment and price data — "
            "can't compute correlation. This can happen if headlines only cover "
            "weekends/holidays with no matching trading day.",
            file=sys.stderr,
        )
        sys.exit(1)
    merged.to_csv(config.MERGED_CSV, index=False)

    correlations = analysis.compute_correlations(merged)
    correlations.to_csv(config.CORRELATION_CSV, index=False)
    print(correlations.to_string(index=False))

    summary_text = analysis.summarize(correlations)
    print(f"\n{summary_text}")

    # 6. Build dashboard
    print("\n=== Step 6: Building dashboard ===")
    path = visualize.build_dashboard_html(merged, correlations, summary_text)
    print(f"Dashboard written to {path}")


if __name__ == "__main__":
    run()
