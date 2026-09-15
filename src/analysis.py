"""
Merges daily sentiment with price data and computes the actual
sentiment-to-price correlation, per ticker and pooled across all tickers.

This is the part that answers the real question honestly: does sentiment
on day D relate to the price move from D to D+1? A near-zero r is a real,
useful finding, not a failed project.
"""
import numpy as np
import pandas as pd
from scipy import stats

import config


def merge_sentiment_and_price(daily_sentiment: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """Inner-join on (ticker, date). Rows only survive if both a news day
    AND a trading day exist — weekends/holidays with news but no market
    naturally drop out here, which is correct: there's no next-day return
    to test against for a headline published Saturday before a Monday
    that hasn't happened yet at the time of alignment... actually next_day_return
    still exists for the prior trading day, so this is fine."""
    merged = pd.merge(daily_sentiment, prices, on=["ticker", "date"], how="inner")
    merged = merged.dropna(subset=["mean_sentiment", "next_day_return"])
    return merged


def compute_correlations(merged: pd.DataFrame) -> pd.DataFrame:
    """
    Pearson correlation between mean_sentiment and next_day_return,
    per ticker, plus a pooled correlation across all tickers/days.
    Includes n (sample size) and p-value so a stray r=0.6 on 4 data
    points doesn't get mistaken for a real signal.
    """
    results = []

    for ticker, group in merged.groupby("ticker"):
        n = len(group)
        if n < 3:
            results.append({"ticker": ticker, "n": n, "pearson_r": np.nan,
                             "p_value": np.nan, "note": "too few data points"})
            continue
        r, p = stats.pearsonr(group["mean_sentiment"], group["next_day_return"])
        results.append({"ticker": ticker, "n": n, "pearson_r": r, "p_value": p, "note": ""})

    # Pooled across everything
    n_all = len(merged)
    if n_all >= 3:
        r_all, p_all = stats.pearsonr(merged["mean_sentiment"], merged["next_day_return"])
    else:
        r_all, p_all = np.nan, np.nan
    results.append({"ticker": "ALL (pooled)", "n": n_all, "pearson_r": r_all,
                     "p_value": p_all, "note": ""})

    return pd.DataFrame(results)


def summarize(correlations: pd.DataFrame) -> str:
    """Plain-language summary of what the numbers actually show."""
    pooled = correlations[correlations["ticker"] == "ALL (pooled)"].iloc[0]
    lines = []

    r = pooled["pearson_r"]
    p = pooled["p_value"]
    n = pooled["n"]

    if pd.isna(r):
        lines.append("Not enough overlapping sentiment/price data points to draw a conclusion.")
    else:
        strength = (
            "negligible" if abs(r) < 0.1 else
            "weak" if abs(r) < 0.3 else
            "moderate" if abs(r) < 0.5 else
            "strong"
        )
        direction = "positive" if r > 0 else "negative"
        sig = "statistically significant (p < 0.05)" if p < 0.05 else "not statistically significant"
        lines.append(
            f"Pooled across {int(n)} ticker-days: r = {r:.3f} ({strength} {direction} correlation), "
            f"{sig} (p = {p:.3f})."
        )
        if abs(r) < 0.2:
            lines.append(
                "Headline/post sentiment on a given day shows little to no relationship with "
                "next-day price movement in this sample. That's a legitimate finding — it "
                "suggests news sentiment alone isn't a useful short-term trading signal for "
                "these names, at least not on a 1-day horizon with this data source and window."
            )

    per_ticker = correlations[correlations["ticker"] != "ALL (pooled)"].dropna(subset=["pearson_r"])
    if not per_ticker.empty:
        strongest = per_ticker.loc[per_ticker["pearson_r"].abs().idxmax()]
        lines.append(
            f"Strongest per-ticker relationship: {strongest['ticker']} "
            f"(r = {strongest['pearson_r']:.3f}, n = {int(strongest['n'])}, "
            f"p = {strongest['p_value']:.3f}) — treat with caution given the small sample size "
            f"typical of a ~30-day free-tier news window."
        )

    return "\n".join(lines)


if __name__ == "__main__":
    daily_sentiment = pd.read_csv(config.DAILY_SENTIMENT_CSV, parse_dates=["date"])
    daily_sentiment["date"] = daily_sentiment["date"].dt.date
    prices = pd.read_csv(config.PRICE_CSV, parse_dates=["date"])
    prices["date"] = prices["date"].dt.date

    merged = merge_sentiment_and_price(daily_sentiment, prices)
    corr = compute_correlations(merged)
    print(corr)
    print()
    print(summarize(corr))
