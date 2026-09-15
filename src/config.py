"""
Central config for the sentiment-to-price dashboard.
Edit TICKERS / LOOKBACK_DAYS here. API keys go in a .env file (see .env.example).
"""
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

# --- Assets to analyze -------------------------------------------------
# Mix of mega-caps (sentiment likely already priced in) and volatile /
# retail-favorite names (sentiment more likely to show up, if it shows
# up anywhere). Swap these for whatever you actually want to test.
TICKERS = ["AAPL", "TSLA", "NVDA", "MSFT", "GOOGL", "AMZN", "META", "PLTR"]

# --- Time window ---------------------------------------------------------
# NewsAPI's free tier only allows headlines from the last ~30 days.
LOOKBACK_DAYS = 29
END_DATE = datetime.utcnow().date()
START_DATE = END_DATE - timedelta(days=LOOKBACK_DAYS)

# --- API keys --------------------------------------------------------------
NEWSAPI_KEY = os.getenv("NEWSAPI_KEY", "")
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID", "")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET", "")
REDDIT_USER_AGENT = os.getenv("REDDIT_USER_AGENT", "sentiment-dashboard/0.1")

# --- Data sources to use -------------------------------------------------
USE_NEWSAPI = bool(NEWSAPI_KEY)
USE_REDDIT = bool(REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET)

# Subreddits to pull from if Reddit is enabled
SUBREDDITS = ["stocks", "wallstreetbets", "investing"]

# --- Output paths ---------------------------------------------------------
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "..", "output")
RAW_SENTIMENT_CSV = os.path.join(OUTPUT_DIR, "raw_sentiment.csv")
DAILY_SENTIMENT_CSV = os.path.join(OUTPUT_DIR, "daily_sentiment.csv")
PRICE_CSV = os.path.join(OUTPUT_DIR, "prices.csv")
MERGED_CSV = os.path.join(OUTPUT_DIR, "merged_sentiment_price.csv")
CORRELATION_CSV = os.path.join(OUTPUT_DIR, "correlation_results.csv")
DASHBOARD_HTML = os.path.join(OUTPUT_DIR, "dashboard.html")
