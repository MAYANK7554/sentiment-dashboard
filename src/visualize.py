"""
Builds an interactive HTML dashboard:
1. Scatter plot: sentiment vs next-day return, per ticker (colored), with
   a pooled trendline.
2. Per-ticker time series: sentiment score vs price, dual-axis, over time.
3. Correlation bar chart across tickers.
"""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

import config


def scatter_sentiment_vs_return(merged: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    for ticker, group in merged.groupby("ticker"):
        fig.add_trace(go.Scatter(
            x=group["mean_sentiment"],
            y=group["next_day_return"] * 100,
            mode="markers",
            name=ticker,
            text=[f"{ticker} — {d}" for d in group["date"]],
            hovertemplate="%{text}<br>sentiment=%{x:.3f}<br>next-day return=%{y:.2f}%<extra></extra>",
            marker=dict(size=9, opacity=0.75),
        ))

    # Pooled OLS trendline
    if len(merged) >= 2:
        x = merged["mean_sentiment"].values
        y = (merged["next_day_return"] * 100).values
        coeffs = np.polyfit(x, y, 1)
        x_line = np.linspace(x.min(), x.max(), 50)
        y_line = coeffs[0] * x_line + coeffs[1]
        fig.add_trace(go.Scatter(
            x=x_line, y=y_line, mode="lines", name="pooled trend",
            line=dict(dash="dash", color="gray"),
        ))

    fig.update_layout(
        title="Sentiment (day D) vs. Next-Day Price Return",
        xaxis_title="Mean sentiment score (VADER compound, -1 to +1)",
        yaxis_title="Next-day return (%)",
        template="plotly_white",
        height=500,
    )
    return fig


def timeseries_per_ticker(merged: pd.DataFrame, ticker: str) -> go.Figure:
    group = merged[merged["ticker"] == ticker].sort_values("date")
    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Scatter(x=group["date"], y=group["mean_sentiment"], name="Mean sentiment",
                    mode="lines+markers", line=dict(color="#1f77b4")),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(x=group["date"], y=group["close"], name="Close price",
                    mode="lines+markers", line=dict(color="#ff7f0e")),
        secondary_y=True,
    )

    fig.update_layout(title=f"{ticker}: Sentiment vs. Price Over Time",
                       template="plotly_white", height=400)
    fig.update_yaxes(title_text="Sentiment score", secondary_y=False)
    fig.update_yaxes(title_text="Close price ($)", secondary_y=True)
    return fig


def correlation_bar_chart(correlations: pd.DataFrame) -> go.Figure:
    df = correlations.dropna(subset=["pearson_r"]).copy()
    colors = ["#d62728" if r < 0 else "#2ca02c" for r in df["pearson_r"]]
    fig = go.Figure(go.Bar(
        x=df["ticker"], y=df["pearson_r"],
        marker_color=colors,
        text=[f"n={int(n)}, p={p:.3f}" for n, p in zip(df["n"], df["p_value"])],
        textposition="outside",
    ))
    fig.update_layout(
        title="Sentiment-to-Next-Day-Return Correlation by Ticker",
        yaxis_title="Pearson r",
        template="plotly_white",
        height=450,
        shapes=[dict(type="line", x0=-0.5, x1=len(df) - 0.5, y0=0, y1=0,
                     line=dict(color="black", width=1))],
    )
    return fig


def build_dashboard_html(merged: pd.DataFrame, correlations: pd.DataFrame, summary_text: str,
                          output_path: str = None) -> str:
    output_path = output_path or config.DASHBOARD_HTML

    scatter_fig = scatter_sentiment_vs_return(merged)
    bar_fig = correlation_bar_chart(correlations)
    ticker_figs = [timeseries_per_ticker(merged, t) for t in sorted(merged["ticker"].unique())]

    parts = [
        "<html><head><meta charset='utf-8'><title>Sentiment vs Price Dashboard</title>",
        "<style>body{font-family:-apple-system,Arial,sans-serif;max-width:1100px;margin:30px auto;padding:0 20px;}",
        "h1{margin-bottom:0;} .summary{background:#f5f5f7;border-radius:8px;padding:16px 20px;",
        "white-space:pre-line;line-height:1.5;margin:20px 0;} table{border-collapse:collapse;width:100%;}",
        "th,td{border:1px solid #ddd;padding:8px;text-align:left;} th{background:#f0f0f0;}</style></head><body>",
        "<h1>Market Sentiment-to-Price Correlation Dashboard</h1>",
        f"<p style='color:#666'>Tickers: {', '.join(sorted(merged['ticker'].unique()))} &nbsp;|&nbsp; "
        f"Window: {config.START_DATE} to {config.END_DATE}</p>",
        "<h2>Honest Finding</h2>",
        f"<div class='summary'>{summary_text}</div>",
        "<h2>Correlation Table</h2>",
        correlations.round(4).to_html(index=False, border=0),
        "<h2>Sentiment vs Next-Day Return (all tickers)</h2>",
        scatter_fig.to_html(full_html=False, include_plotlyjs="cdn"),
        "<h2>Correlation by Ticker</h2>",
        bar_fig.to_html(full_html=False, include_plotlyjs=False),
        "<h2>Per-Ticker Sentiment vs Price Over Time</h2>",
    ]
    for fig in ticker_figs:
        parts.append(fig.to_html(full_html=False, include_plotlyjs=False))

    parts.append("</body></html>")

    html = "\n".join(parts)
    with open(output_path, "w") as f:
        f.write(html)
    return output_path


if __name__ == "__main__":
    merged = pd.read_csv(config.MERGED_CSV, parse_dates=["date"])
    merged["date"] = merged["date"].dt.date
    correlations = pd.read_csv(config.CORRELATION_CSV)
    from analysis import summarize
    summary = summarize(correlations)
    path = build_dashboard_html(merged, correlations, summary)
    print(f"Dashboard written to {path}")
