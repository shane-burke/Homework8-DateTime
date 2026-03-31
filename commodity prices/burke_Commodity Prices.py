#!/usr/bin/env python
# coding: utf-8

# # Commodity Prices
#
# Fetches the latest prices for top commodities using Yahoo Finance (yfinance).
# Falls back to sample data when network access is unavailable.
#
# **Commodities covered:**
# - Gold (GC=F)
# - Silver (SI=F)
# - Crude Oil WTI (CL=F)
# - Natural Gas (NG=F)
# - Wheat (ZW=F)
# - Corn (ZC=F)
# - Copper (HG=F)
# - Soybeans (ZS=F)

import pandas as pd
import numpy as np
import yfinance as yf
from datetime import datetime, timedelta

# Commodity tickers and human-readable names
COMMODITIES = {
    "GC=F": "Gold",
    "SI=F": "Silver",
    "CL=F": "Crude Oil (WTI)",
    "NG=F": "Natural Gas",
    "ZW=F": "Wheat",
    "ZC=F": "Corn",
    "HG=F": "Copper",
    "ZS=F": "Soybeans",
}

# Sample prices used as fallback when the network is unavailable
SAMPLE_PRICES = {
    "GC=F":  3085.40,
    "SI=F":    33.92,
    "CL=F":    69.81,
    "NG=F":     4.15,
    "ZW=F":   545.25,
    "ZC=F":   465.50,
    "HG=F":     4.87,
    "ZS=F":  1003.75,
}


# ── Fetch latest prices ────────────────────────────────────────────────────────

def fetch_latest_prices(tickers: dict) -> pd.DataFrame:
    """Download the most recent closing price for each commodity.

    Falls back to sample data if the network is unavailable.
    """
    end = datetime.today()
    start = end - timedelta(days=7)   # grab a week to ensure we get at least one trading day

    rows = []
    for ticker, name in tickers.items():
        try:
            data = yf.download(
                ticker,
                start=start.strftime("%Y-%m-%d"),
                end=end.strftime("%Y-%m-%d"),
                progress=False,
            )

            if data.empty:
                raise ValueError("Empty response")

            # Flatten MultiIndex columns if present
            if isinstance(data.columns, pd.MultiIndex):
                data.columns = data.columns.get_level_values(0)

            latest_price = round(float(data["Close"].dropna().iloc[-1]), 2)
            latest_date = data.index[-1]
            source = "live"

        except Exception:
            # Fall back to sample data
            latest_price = SAMPLE_PRICES.get(ticker)
            latest_date = end.date()
            source = "sample"

        rows.append({
            "Commodity": name,
            "Ticker": ticker,
            "Latest Date": latest_date,
            "Close Price (USD)": latest_price,
            "Source": source,
        })

    df = pd.DataFrame(rows)
    df["Latest Date"] = pd.to_datetime(df["Latest Date"])
    return df


prices_df = fetch_latest_prices(COMMODITIES)

print("\n=== Latest Commodity Prices ===\n")
print(prices_df.to_string(index=False))


# ── Historical trend (last 30 days) ───────────────────────────────────────────

def build_sample_history(tickers: dict, days: int = 30) -> pd.DataFrame:
    """Generate synthetic price history around the sample prices."""
    np.random.seed(42)
    end = datetime.today()
    # Business days only
    dates = pd.bdate_range(end=end, periods=days)

    frames = []
    for ticker, name in tickers.items():
        base = SAMPLE_PRICES.get(ticker, 100.0)
        # Random-walk around the base price
        returns = np.random.normal(0, 0.01, size=len(dates))
        prices = base * np.exp(np.cumsum(returns) - np.sum(returns))  # end at ~base
        frames.append(pd.Series(np.round(prices, 2), index=dates, name=name))

    return pd.concat(frames, axis=1)


def fetch_history(tickers: dict, days: int = 30) -> pd.DataFrame:
    """Download the last `days` days of closing prices. Falls back to sample data."""
    end = datetime.today()
    start = end - timedelta(days=days)

    frames = []
    for ticker, name in tickers.items():
        try:
            data = yf.download(
                ticker,
                start=start.strftime("%Y-%m-%d"),
                end=end.strftime("%Y-%m-%d"),
                progress=False,
            )
            if data.empty:
                raise ValueError("Empty response")

            if isinstance(data.columns, pd.MultiIndex):
                data.columns = data.columns.get_level_values(0)

            frames.append(data["Close"].dropna().rename(name))
        except Exception:
            pass  # will use sample below

    if frames:
        history = pd.concat(frames, axis=1)
        history.index = pd.to_datetime(history.index)
        return history

    # All requests failed — use synthetic data
    return build_sample_history(tickers, days=days)


history_df = fetch_history(COMMODITIES, days=30)

print("\n=== 30-Day Price History — last 10 trading days (Close, USD) ===\n")
print(history_df.tail(10).to_string())

# Resample to weekly frequency and show weekly mean
weekly = history_df.resample("W").mean().round(2)
print("\n=== Weekly Average Prices (last 30 days) ===\n")
print(weekly.to_string())
