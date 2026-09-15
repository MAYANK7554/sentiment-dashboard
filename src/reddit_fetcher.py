"""
Optional secondary sentiment source: pulls recent Reddit posts mentioning
each ticker from a set of investing-focused subreddits, via PRAW.
Only runs if REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET are set in .env.
"""
import re
import time
from datetime import datetime, timezone

import pandas as pd
import praw

import config


def get_reddit_client():
    return praw.Reddit(
        client_id=config.REDDIT_CLIENT_ID,
        client_secret=config.REDDIT_CLIENT_SECRET,
        user_agent=config.REDDIT_USER_AGENT,
    )


def _mentions_ticker(text: str, ticker: str) -> bool:
    # Word-boundary match so "AI" doesn't match inside "SAID", etc.
    pattern = r"\b" + re.escape(ticker) + r"\b"
    return re.search(pattern, text, flags=re.IGNORECASE) is not None


def fetch_posts_for_ticker(reddit, ticker: str, limit_per_subreddit: int = 100) -> pd.DataFrame:
    cutoff = datetime.combine(config.START_DATE, datetime.min.time(), tzinfo=timezone.utc)
    rows = []

    for sub_name in config.SUBREDDITS:
        subreddit = reddit.subreddit(sub_name)
        for post in subreddit.new(limit=limit_per_subreddit):
            created = datetime.fromtimestamp(post.created_utc, tz=timezone.utc)
            if created < cutoff:
                continue
            title_and_body = f"{post.title} {post.selftext or ''}"
            if _mentions_ticker(title_and_body, ticker):
                rows.append(
                    {
                        "ticker": ticker,
                        "published_at": created.isoformat(),
                        "headline": post.title,
                        "source": f"reddit:{sub_name}",
                    }
                )
    return pd.DataFrame(rows)


def fetch_all_reddit_posts(tickers=None) -> pd.DataFrame:
    if not config.USE_REDDIT:
        print("Reddit credentials not set — skipping Reddit source.")
        return pd.DataFrame(columns=["ticker", "published_at", "headline", "source"])

    tickers = tickers or config.TICKERS
    reddit = get_reddit_client()

    frames = []
    for ticker in tickers:
        print(f"Fetching Reddit posts mentioning {ticker}...")
        df = fetch_posts_for_ticker(reddit, ticker)
        print(f"  -> {len(df)} posts")
        frames.append(df)
        time.sleep(0.5)

    if not frames:
        return pd.DataFrame(columns=["ticker", "published_at", "headline", "source"])
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    df = fetch_all_reddit_posts()
    print(df.head())
    print(f"\nTotal posts: {len(df)}")
