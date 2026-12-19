"""V19 market-regime filter for low-screen-time NIFTY option selling."""
from __future__ import annotations

import math
import pandas as pd


def classify_market_regime(data: pd.DataFrame, lookback: int = 20) -> dict:
    """Classify the latest market state using only completed OHLCV indicators.

    This is a conservative filter, not a prediction engine.  It returns
    SIDEWAYS, MILD TREND, STRONG TREND, or HIGH VOLATILITY.
    """
    if data is None or len(data) < max(30, lookback + 5):
        return {"regime": "INSUFFICIENT DATA", "ic_allowed": False, "reason": "Not enough candles for regime analysis."}

    df = data.copy()
    close = pd.to_numeric(df["Close"], errors="coerce")
    high = pd.to_numeric(df["High"], errors="coerce")
    low = pd.to_numeric(df["Low"], errors="coerce")
    if "ATR" in df:
        atr = pd.to_numeric(df["ATR"], errors="coerce")
    else:
        prev_close = close.shift(1)
        tr = pd.concat([(high-low), (high-prev_close).abs(), (low-prev_close).abs()], axis=1).max(axis=1)
        atr = tr.rolling(14).mean()

    latest = float(close.iloc[-1])
    atr_pct = float(atr.iloc[-1] / latest * 100.0) if latest > 0 and math.isfinite(float(atr.iloc[-1])) else float("nan")

    ema_fast = pd.to_numeric(df.get("EMA Fast", close.ewm(span=20, adjust=False).mean()), errors="coerce")
    ema_slow = pd.to_numeric(df.get("EMA Slow", close.ewm(span=50, adjust=False).mean()), errors="coerce")
    trend_gap_pct = abs(float(ema_fast.iloc[-1] - ema_slow.iloc[-1])) / latest * 100.0 if latest > 0 else 99.0

    # Recent normalized move: useful for distinguishing a quiet range from a trend.
    recent_return = float(close.iloc[-1] / close.iloc[-lookback] - 1.0) * 100.0
    if "BB Upper" in df.columns and "BB Lower" in df.columns:
        upper = float(pd.to_numeric(df["BB Upper"], errors="coerce").iloc[-1])
        lower = float(pd.to_numeric(df["BB Lower"], errors="coerce").iloc[-1])
        bb_width_pct = (upper - lower) / latest * 100.0 if latest > 0 else float("nan")
    else:
        bb_width_pct = float("nan")

    # Conservative thresholds.  They are intentionally explainable and can be tuned later.
    high_vol = math.isfinite(atr_pct) and atr_pct >= 2.5
    strong_trend = trend_gap_pct >= 1.25 or abs(recent_return) >= 4.0
    mild_trend = trend_gap_pct >= 0.50 or abs(recent_return) >= 2.0

    if high_vol:
        regime = "HIGH VOLATILITY"
        allowed = False
        reason = f"ATR is {atr_pct:.2f}% of spot; option-selling risk is elevated."
    elif strong_trend:
        regime = "STRONG TREND"
        allowed = False
        reason = f"EMA separation {trend_gap_pct:.2f}% / recent move {recent_return:.2f}% indicates directional risk."
    elif mild_trend:
        regime = "MILD TREND"
        allowed = False
        reason = f"Market has moderate direction (EMA gap {trend_gap_pct:.2f}%, {lookback}-bar move {recent_return:.2f}%)."
    else:
        regime = "SIDEWAYS"
        allowed = True
        reason = "Trend and volatility are within the conservative Iron Condor filter range."

    return {
        "regime": regime,
        "ic_allowed": allowed,
        "reason": reason,
        "spot": latest,
        "atr_pct": atr_pct,
        "ema_gap_pct": trend_gap_pct,
        "recent_return_pct": recent_return,
        "bb_width_pct": bb_width_pct,
    }
