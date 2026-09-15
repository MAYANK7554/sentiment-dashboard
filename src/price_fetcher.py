"""
Pulls daily OHLC price data via yfinance and computes daily/next-day returns.
"""
import pandas as pd
import yfinance as yf

import config


def fetch_prices(tickers=None, start=None, end=None) -> pd.DataFrame:
    """
    Returns a long-format dataframe: ticker, date, close, daily_return,
    next_day_return. next_day_return on date D is the return from D's
    close to D+1's close — i.e. "if you traded on sentiment published
    on day D, what did you get by holding one day."
    """
    tickers = tickers or config.TICKERS
    # pad a few extra days so pct_change / shift don't lose edge rows
    start = start or config.START_DATE
    end = end or config.END_DATE

    raw = yf.download(
        tickers,
        start=str(start),
        end=str(end + pd.Timedelta(days=3)),
        progress=False,
        group_by="ticker",
        auto_adjust=True,
    )

    frames = []
    for ticker in tickers:
        try:
            sub = raw[ticker].copy() if len(tickers) > 1 else raw.copy()
        except KeyError:
            print(f"  [warn] no price data returned for {ticker}")
            continue
        sub = sub.dropna(subset=["Close"])
        if sub.empty:
            continue
        sub = sub.reset_index()
        sub["ticker"] = ticker
        sub["date"] = pd.to_datetime(sub["Date"]).dt.date
        sub["daily_return"] = sub["Close"].pct_change()
        # next_day_return: shift(-1) pulls tomorrow's daily_return back onto today's row
        sub["next_day_return"] = sub["daily_return"].shift(-1)
        frames.append(sub[["ticker", "date", "Close", "daily_return", "next_day_return"]]
                       .rename(columns={"Close": "close"}))

    if not frames:
        return pd.DataFrame(columns=["ticker", "date", "close", "daily_return", "next_day_return"])
    return pd.concat(frames, ignore_index=True)


if __name__ == "__main__":
    df = fetch_prices()
    print(df.head(10))
    print(f"\nRows: {len(df)}")
