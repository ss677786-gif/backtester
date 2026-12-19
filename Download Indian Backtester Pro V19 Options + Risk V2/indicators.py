import numpy as np
import pandas as pd

from ta.momentum import RSIIndicator
from ta.trend import EMAIndicator, MACD
from ta.volatility import AverageTrueRange, BollingerBands


def add_ema(data: pd.DataFrame, fast: int = 20, slow: int = 50) -> pd.DataFrame:
    df = data.copy()

    df["EMA Fast"] = EMAIndicator(
        close=df["Close"],
        window=fast,
        fillna=False,
    ).ema_indicator()

    df["EMA Slow"] = EMAIndicator(
        close=df["Close"],
        window=slow,
        fillna=False,
    ).ema_indicator()

    return df


def add_rsi(data: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    df = data.copy()

    df["RSI"] = RSIIndicator(
        close=df["Close"],
        window=period,
        fillna=False,
    ).rsi()

    return df


def add_vwap(data: pd.DataFrame) -> pd.DataFrame:
    df = data.copy()

    # Standard cumulative VWAP for OHLCV data.
    typical_price = (
        df["High"] + df["Low"] + df["Close"]
    ) / 3.0

    volume = pd.to_numeric(
        df["Volume"],
        errors="coerce",
    ).fillna(0)

    cumulative_volume = volume.cumsum()

    df["VWAP"] = (
        (typical_price * volume).cumsum()
        / cumulative_volume.replace(0, np.nan)
    )

    return df


def add_atr(data: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    df = data.copy()

    df["ATR"] = AverageTrueRange(
        high=df["High"],
        low=df["Low"],
        close=df["Close"],
        window=period,
        fillna=False,
    ).average_true_range()

    return df


def add_supertrend(
    data: pd.DataFrame,
    period: int = 10,
    multiplier: float = 3.0,
) -> pd.DataFrame:
    """
    Deterministic Supertrend implementation.

    The current V19 implementation was only a simple
    lower-band approximation. This version calculates
    actual final upper/lower bands and trend direction.
    """

    df = data.copy()

    if "ATR" not in df.columns:
        df = add_atr(df, period)

    high = df["High"].astype(float)
    low = df["Low"].astype(float)
    close = df["Close"].astype(float)
    atr = df["ATR"].astype(float)

    hl2 = (high + low) / 2.0

    basic_upper = hl2 + multiplier * atr
    basic_lower = hl2 - multiplier * atr

    final_upper = basic_upper.copy()
    final_lower = basic_lower.copy()

    direction = pd.Series(
        1,
        index=df.index,
        dtype="int64",
    )

    for i in range(1, len(df)):
        previous = i - 1

        if (
            basic_upper.iloc[i] < final_upper.iloc[previous]
            or close.iloc[previous] > final_upper.iloc[previous]
        ):
            final_upper.iloc[i] = basic_upper.iloc[i]
        else:
            final_upper.iloc[i] = final_upper.iloc[previous]

        if (
            basic_lower.iloc[i] > final_lower.iloc[previous]
            or close.iloc[previous] < final_lower.iloc[previous]
        ):
            final_lower.iloc[i] = basic_lower.iloc[i]
        else:
            final_lower.iloc[i] = final_lower.iloc[previous]

        if direction.iloc[previous] == -1:
            if close.iloc[i] > final_upper.iloc[i]:
                direction.iloc[i] = 1
            else:
                direction.iloc[i] = -1
        else:
            if close.iloc[i] < final_lower.iloc[i]:
                direction.iloc[i] = -1
            else:
                direction.iloc[i] = 1

    supertrend = pd.Series(
        np.nan,
        index=df.index,
        dtype="float64",
    )

    bullish = direction == 1
    bearish = direction == -1

    supertrend.loc[bullish] = final_lower.loc[bullish]
    supertrend.loc[bearish] = final_upper.loc[bearish]

    df["Supertrend Upper"] = final_upper
    df["Supertrend Lower"] = final_lower
    df["Supertrend"] = supertrend
    df["Supertrend Signal"] = direction

    return df


def add_macd(data: pd.DataFrame) -> pd.DataFrame:
    df = data.copy()

    indicator = MACD(
        close=df["Close"],
        window_fast=12,
        window_slow=26,
        window_sign=9,
        fillna=False,
    )

    df["MACD"] = indicator.macd()
    df["MACD Signal"] = indicator.macd_signal()
    df["MACD Histogram"] = indicator.macd_diff()

    return df


def add_bollinger(
    data: pd.DataFrame,
    period: int = 20,
    std_dev: float = 2.0,
) -> pd.DataFrame:
    df = data.copy()

    indicator = BollingerBands(
        close=df["Close"],
        window=period,
        window_dev=std_dev,
        fillna=False,
    )

    df["BB Middle"] = indicator.bollinger_mavg()
    df["BB Upper"] = indicator.bollinger_hband()
    df["BB Lower"] = indicator.bollinger_lband()

    return df


def add_all_indicators(
    data: pd.DataFrame,
    fast: int = 20,
    slow: int = 50,
) -> pd.DataFrame:

    df = data.copy()

    required = [
        "Open",
        "High",
        "Low",
        "Close",
        "Volume",
    ]

    missing = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required market columns: {missing}"
        )

    df = add_ema(df, fast, slow)
    df = add_rsi(df)
    df = add_vwap(df)
    df = add_atr(df)
    df = add_supertrend(df)
    df = add_macd(df)
    df = add_bollinger(df)

    return df