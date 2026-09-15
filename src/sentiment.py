"""
Scores headlines/posts with VADER (rule-based, lexicon-driven — no
training needed, tuned for short informal text like headlines and
social media, which is exactly what we're feeding it).
"""
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

_analyzer = SentimentIntensityAnalyzer()


def score_text(text: str) -> float:
    """Returns VADER's compound score in [-1, 1]. -1 = most negative, +1 = most positive."""
    if not text or not isinstance(text, str):
        return 0.0
    return _analyzer.polarity_scores(text)["compound"]


def score_dataframe(df: pd.DataFrame, text_col: str = "headline") -> pd.DataFrame:
    """Adds a `sentiment` column to a dataframe of headlines/posts."""
    df = df.copy()
    df["sentiment"] = df[text_col].apply(score_text)
    return df


def aggregate_daily_sentiment(df: pd.DataFrame) -> pd.DataFrame:
    """
    Collapses per-headline sentiment into one row per (ticker, date):
    mean sentiment + headline count, since a single day may have many
    articles and we need one number to line up against one day's price move.
    """
    df = df.copy()
    df["published_at"] = pd.to_datetime(df["published_at"], utc=True, errors="coerce")
    df = df.dropna(subset=["published_at"])
    df["date"] = df["published_at"].dt.date

    daily = (
        df.groupby(["ticker", "date"])
        .agg(
            mean_sentiment=("sentiment", "mean"),
            median_sentiment=("sentiment", "median"),
            headline_count=("sentiment", "count"),
            positive_share=("sentiment", lambda s: (s > 0.05).mean()),
            negative_share=("sentiment", lambda s: (s < -0.05).mean()),
        )
        .reset_index()
    )
    return daily


if __name__ == "__main__":
    samples = [
        "Company beats earnings expectations, stock soars",
        "Massive layoffs announced amid declining revenue",
        "Stock trades flat as investors await guidance",
    ]
    for s in samples:
        print(f"{score_text(s):+.3f}  {s}")
