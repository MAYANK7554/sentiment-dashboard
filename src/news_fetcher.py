"""
Pulls recent headlines per ticker from NewsAPI's /everything endpoint.
Free tier limits: last 30 days, 100 requests/day, dev-only usage.
"""
import time
import requests
import pandas as pd

import config

NEWSAPI_URL = "https://newsapi.org/v2/everything"

# Company name aliases help NewsAPI find relevant articles beyond just
# the raw ticker symbol (searching "AAPL" alone misses a lot of coverage).
TICKER_ALIASES = {
    "AAPL": '"Apple" AND (stock OR shares OR earnings OR AAPL)',
    "TSLA": '"Tesla" AND (stock OR shares OR earnings OR TSLA)',
    "NVDA": '"Nvidia" AND (stock OR shares OR earnings OR NVDA)',
    "MSFT": '"Microsoft" AND (stock OR shares OR earnings OR MSFT)',
    "GOOGL": '("Google" OR "Alphabet") AND (stock OR shares OR earnings)',
    "AMZN": '"Amazon" AND (stock OR shares OR earnings OR AMZN)',
    "META": '"Meta" AND (stock OR shares OR earnings OR META)',
    "PLTR": '"Palantir" AND (stock OR shares OR earnings OR PLTR)',
}

FINANCE_DOMAINS = (
    "reuters.com,bloomberg.com,cnbc.com,marketwatch.com,"
    "finance.yahoo.com,fool.com,seekingalpha.com,investing.com,"
    "wsj.com,barrons.com,benzinga.com"
)

def fetch_headlines_for_ticker(ticker: str, from_date, to_date, page_size: int = 100) -> pd.DataFrame:
    """Fetch headlines mentioning a ticker/company between two dates."""
    if not config.NEWSAPI_KEY:
        raise RuntimeError("NEWSAPI_KEY not set. Add it to your .env file.")

    query = TICKER_ALIASES.get(ticker, ticker)
    params = {
        "q": query,
        "from": str(from_date),
        "to": str(to_date),
        "language": "en",
        "domains": FINANCE_DOMAINS,
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "apiKey": config.NEWSAPI_KEY,
    }

    resp = requests.get(NEWSAPI_URL, params=params, timeout=15)
    if resp.status_code != 200:
        print(f"  [warn] NewsAPI error for {ticker}: {resp.status_code} {resp.text[:200]}")
        return pd.DataFrame(columns=["ticker", "published_at", "headline", "source"])

    articles = resp.json().get("articles", [])
    rows = [
        {
            "ticker": ticker,
            "published_at": a["publishedAt"],
            "headline": a["title"] or "",
            "source": (a.get("source") or {}).get("name", "unknown"),
        }
        for a in articles
        if a.get("title") and a["title"] != "[Removed]"
    ]
    return pd.DataFrame(rows)


def fetch_all_headlines(tickers=None, from_date=None, to_date=None) -> pd.DataFrame:
    tickers = tickers or config.TICKERS
    from_date = from_date or config.START_DATE
    to_date = to_date or config.END_DATE

    frames = []
    for ticker in tickers:
        print(f"Fetching news for {ticker}...")
        df = fetch_headlines_for_ticker(ticker, from_date, to_date)
        print(f"  -> {len(df)} headlines")
        frames.append(df)
        time.sleep(1)  # be polite to the free tier rate limit

    if not frames:
        return pd.DataFrame(columns=["ticker", "published_at", "headline", "source"])
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    df = fetch_all_headlines()
    print(df.head())
    print(f"\nTotal headlines: {len(df)}")
