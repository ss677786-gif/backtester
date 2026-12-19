import pandas as pd
import numpy as np

from indicators import add_all_indicators


# ============================================================
# INDIAN BACKTESTER PRO V19
# STRATEGY ENGINE
# ============================================================

STRATEGIES = [
    "EMA Crossover",
    "RSI Strategy",
    "VWAP Strategy",
    "Supertrend Strategy",
    "MACD Strategy",
    "Bollinger Band Strategy",
]


# ============================================================
# REQUIRED INDICATORS
# ============================================================

STRATEGY_INDICATORS = {
    "EMA Crossover": [
        "EMA Fast",
        "EMA Slow",
    ],

    "RSI Strategy": [
        "RSI",
    ],

    "VWAP Strategy": [
        "VWAP",
    ],

    "Supertrend Strategy": [
        "Supertrend",
    ],

    "MACD Strategy": [
        "MACD",
        "MACD Signal",
    ],

    "Bollinger Band Strategy": [
        "BB Middle",
        "BB Upper",
        "BB Lower",
    ],
}


# ============================================================
# HELPERS
# ============================================================

def _bool_series(value, index):
    return (
        pd.Series(
            value,
            index=index,
        )
        .fillna(False)
        .astype(bool)
    )


def _cross_above(a, b):

    return (
        (a > b)
        &
        (a.shift(1) <= b.shift(1))
    ).fillna(False)


def _cross_below(a, b):

    return (
        (a < b)
        &
        (a.shift(1) >= b.shift(1))
    ).fillna(False)


def _score_from_conditions(conditions):

    if not conditions:

        return pd.Series(
            dtype=float,
        )

    total = len(
        conditions
    )

    score = sum(
        condition.astype(float)
        for condition in conditions
    )

    return (
        score
        /
        total
        *
        100
    ).clip(
        0,
        100,
    )


# ============================================================
# ENSURE INDICATORS
# ============================================================

def _ensure_indicators(
    data: pd.DataFrame,
    strategy: str,
) -> pd.DataFrame:

    if not isinstance(
        data,
        pd.DataFrame,
    ):

        raise TypeError(
            "data must be a pandas DataFrame."
        )

    required = [
        "Open",
        "High",
        "Low",
        "Close",
        "Volume",
    ]

    missing_ohlcv = [
        column
        for column in required
        if column not in data.columns
    ]

    if missing_ohlcv:

        raise ValueError(
            "Missing required market columns: "
            +
            ", ".join(
                missing_ohlcv
            )
        )

    if strategy not in STRATEGY_INDICATORS:

        raise ValueError(
            f"Unknown strategy: {strategy}"
        )

    df = data.copy()

    required_indicators = (
        STRATEGY_INDICATORS[
            strategy
        ]
    )

    missing_indicators = [
        column
        for column in required_indicators
        if column not in df.columns
    ]

    # --------------------------------------------------------
    # IMPORTANT V19 FIX
    #
    # Raw market data may arrive without indicators.
    #
    # Strategy Engine is now responsible for ensuring that
    # the required indicators exist.
    # --------------------------------------------------------

    if missing_indicators:

        try:

            df = add_all_indicators(
                df
            )

        except Exception as error:

            raise RuntimeError(
                "Failed to calculate indicators "
                f"for {strategy}: {error}"
            ) from error

    # --------------------------------------------------------
    # Verify after calculation
    # --------------------------------------------------------

    still_missing = [
        column
        for column in required_indicators
        if column not in df.columns
    ]

    if still_missing:

        raise ValueError(
            f"Indicators missing for {strategy}: "
            +
            ", ".join(
                still_missing
            )
        )

    return df


# ============================================================
# EMA CROSSOVER
# ============================================================

def ema_strategy(df):

    fast = df["EMA Fast"]
    slow = df["EMA Slow"]

    entry = _cross_above(
        fast,
        slow,
    )

    exit_signal = _cross_below(
        fast,
        slow,
    )

    trend = (
        fast
        >
        slow
    )

    score = (
        trend.astype(float)
        *
        70
        +
        entry.astype(float)
        *
        30
    ).clip(
        0,
        100,
    )

    return (
        entry,
        exit_signal,
        score,
    )


# ============================================================
# RSI
# ============================================================

def rsi_strategy(df):

    rsi = df["RSI"]

    oversold_level = pd.Series(
        30.0,
        index=df.index,
    )

    overbought_level = pd.Series(
        70.0,
        index=df.index,
    )

    entry = _cross_above(
        rsi,
        oversold_level,
    )

    exit_signal = (
        _cross_below(
            rsi,
            overbought_level,
        )
        |
        (
            rsi > 70
        )
    )

    oversold_strength = (
        (
            30
            -
            rsi
        )
        .clip(
            lower=0,
        )
        .clip(
            upper=30,
        )
        /
        30
        *
        100
    )

    score = oversold_strength.clip(
        0,
        100,
    )

    return (
        entry,
        exit_signal,
        score,
    )


# ============================================================
# VWAP
# ============================================================

def vwap_strategy(df):

    close = df["Close"]
    vwap = df["VWAP"]

    entry = _cross_above(
        close,
        vwap,
    )

    exit_signal = _cross_below(
        close,
        vwap,
    )

    distance = (
        (
            close
            -
            vwap
        )
        /
        vwap
        *
        100
    )

    score = (
        50
        +
        distance.clip(
            -5,
            5,
        )
        *
        10
    ).clip(
        0,
        100,
    )

    return (
        entry,
        exit_signal,
        score,
    )


# ============================================================
# SUPERTREND
# ============================================================

def supertrend_strategy(df):

    close = df["Close"]
    supertrend = df["Supertrend"]

    entry = _cross_above(
        close,
        supertrend,
    )

    exit_signal = _cross_below(
        close,
        supertrend,
    )

    bullish = (
        close
        >
        supertrend
    )

    score = (
        bullish.astype(float)
        *
        80
        +
        entry.astype(float)
        *
        20
    ).clip(
        0,
        100,
    )

    return (
        entry,
        exit_signal,
        score,
    )


# ============================================================
# MACD
# ============================================================

def macd_strategy(df):

    macd = df["MACD"]
    signal = df["MACD Signal"]

    entry = _cross_above(
        macd,
        signal,
    )

    exit_signal = _cross_below(
        macd,
        signal,
    )

    bullish = (
        macd
        >
        signal
    )

    score = (
        bullish.astype(float)
        *
        70
        +
        entry.astype(float)
        *
        30
    ).clip(
        0,
        100,
    )

    return (
        entry,
        exit_signal,
        score,
    )


# ============================================================
# BOLLINGER BANDS
# ============================================================

def bollinger_strategy(df):

    close = df["Close"]

    lower = df["BB Lower"]
    middle = df["BB Middle"]
    upper = df["BB Upper"]

    # --------------------------------------------------------
    # Entry:
    # Price crosses back above lower band while still below
    # the middle band.
    # --------------------------------------------------------

    entry = (
        _cross_above(
            close,
            lower,
        )
        &
        (
            close
            <
            middle
        )
    )

    # --------------------------------------------------------
    # Exit:
    # Price reaches middle band or upper band.
    # --------------------------------------------------------

    exit_signal = (
        _cross_above(
            close,
            middle,
        )
        |
        (
            close
            >=
            upper
        )
    )

    band_width = (
        upper
        -
        lower
    )

    position = (
        (
            close
            -
            lower
        )
        /
        band_width.replace(
            0,
            np.nan,
        )
    )

    score = (
        (
            1
            -
            position.clip(
                0,
                1,
            )
        )
        *
        100
    ).fillna(
        0
    ).clip(
        0,
        100,
    )

    return (
        entry,
        exit_signal,
        score,
    )


# ============================================================
# STRATEGY DISPATCHER
# ============================================================

def _generate_strategy_signals(
    data,
    strategy,
):

    df = _ensure_indicators(
        data,
        strategy,
    )

    if strategy == "EMA Crossover":

        return ema_strategy(
            df
        )

    if strategy == "RSI Strategy":

        return rsi_strategy(
            df
        )

    if strategy == "VWAP Strategy":

        return vwap_strategy(
            df
        )

    if strategy == "Supertrend Strategy":

        return supertrend_strategy(
            df
        )

    if strategy == "MACD Strategy":

        return macd_strategy(
            df
        )

    if strategy == "Bollinger Band Strategy":

        return bollinger_strategy(
            df
        )

    raise ValueError(
        f"Unknown strategy: {strategy}"
    )


# ============================================================
# APPLY STRATEGY
# ============================================================

def apply_strategy(
    data: pd.DataFrame,
    strategy: str,
) -> pd.DataFrame:

    # --------------------------------------------------------
    # V19 FIX:
    # Indicator preparation is handled internally.
    # --------------------------------------------------------

    df = _ensure_indicators(
        data,
        strategy,
    )

    entry, exit_signal, score = (
        _generate_strategy_signals(
            df,
            strategy,
        )
    )

    # --------------------------------------------------------
    # Standard V19 signal columns
    # --------------------------------------------------------

    df["Entry Signal"] = (
        pd.Series(
            entry,
            index=df.index,
        )
        .fillna(False)
        .astype(int)
    )

    df["Exit Signal"] = (
        pd.Series(
            exit_signal,
            index=df.index,
        )
        .fillna(False)
        .astype(int)
    )

    df["Signal Score"] = (
        pd.to_numeric(
            score,
            errors="coerce",
        )
        .fillna(0)
        .clip(
            0,
            100,
        )
    )

    # --------------------------------------------------------
    # Backtest compatibility
    #
    # Signal:
    #   1 = entry event
    #   0 = no entry event
    #
    # Exit Signal remains independent.
    # --------------------------------------------------------

    df["Signal"] = (
        df["Entry Signal"]
    )

    return df


# ============================================================
# STRATEGY BATTLE
# ============================================================

def battle(
    data,
    run_backtest,
    capital=100000,
    quantity=1,
    brokerage=20,
    stop_loss=2,
    target_profit=5,
):

    rows = []

    # --------------------------------------------------------
    # Calculate indicators ONCE for the battle.
    #
    # This avoids recalculating the same indicators six times.
    # --------------------------------------------------------

    try:

        prepared_data = (
            add_all_indicators(
                data.copy()
            )
        )

    except Exception as error:

        return pd.DataFrame(
            [
                {
                    "Strategy": strategy,
                    "Trades": 0,
                    "Win Rate %": 0.0,
                    "Net Profit": 0.0,
                    "Max Drawdown %": 0.0,
                    "Profit Factor": 0.0,
                    "Expectancy": 0.0,
                    "Score": 0.0,
                    "Status": (
                        f"INDICATOR ERROR: {error}"
                    ),
                }

                for strategy in STRATEGIES
            ]
        )

    # --------------------------------------------------------
    # Run every strategy
    # --------------------------------------------------------

    for strategy in STRATEGIES:

        try:

            strategy_data = (
                apply_strategy(
                    prepared_data,
                    strategy,
                )
                .dropna(
                    subset=[
                        "Close"
                    ]
                )
                .copy()
            )

            trades = run_backtest(
                strategy_data,
                quantity=quantity,
                capital=capital,
                brokerage=brokerage,
                stop_loss=stop_loss,
                target_profit=target_profit,
            )

        except Exception as error:

            rows.append(
                {
                    "Strategy": strategy,
                    "Trades": 0,
                    "Win Rate %": 0.0,
                    "Net Profit": 0.0,
                    "Max Drawdown %": 0.0,
                    "Profit Factor": 0.0,
                    "Expectancy": 0.0,
                    "Score": 0.0,
                    "Status": (
                        f"ERROR: {error}"
                    ),
                }
            )

            continue

        # ----------------------------------------------------
        # No trades
        # ----------------------------------------------------

        if (
            trades is None
            or
            trades.empty
        ):

            rows.append(
                {
                    "Strategy": strategy,
                    "Trades": 0,
                    "Win Rate %": 0.0,
                    "Net Profit": 0.0,
                    "Max Drawdown %": 0.0,
                    "Profit Factor": 0.0,
                    "Expectancy": 0.0,
                    "Score": 0.0,
                    "Status": "NO TRADES",
                }
            )

            continue

        # ----------------------------------------------------
        # Basic metrics
        # ----------------------------------------------------

        if "Net Profit" not in trades.columns:

            rows.append(
                {
                    "Strategy": strategy,
                    "Trades": len(trades),
                    "Win Rate %": 0.0,
                    "Net Profit": 0.0,
                    "Max Drawdown %": 0.0,
                    "Profit Factor": 0.0,
                    "Expectancy": 0.0,
                    "Score": 0.0,
                    "Status": (
                        "ERROR: Missing Net Profit column"
                    ),
                }
            )

            continue

        trade_count = len(
            trades
        )

        net_profit = float(
            pd.to_numeric(
                trades["Net Profit"],
                errors="coerce",
            )
            .fillna(0)
            .sum()
        )

        win_rate = float(
            (
                trades["Net Profit"]
                >
                0
            ).mean()
            *
            100
        )

        # ----------------------------------------------------
        # Drawdown
        # ----------------------------------------------------

        if "Drawdown %" in trades.columns:

            drawdown_series = pd.to_numeric(
                trades["Drawdown %"],
                errors="coerce",
            ).fillna(0)

            max_drawdown = abs(
                float(
                    drawdown_series.min()
                )
            )

        else:

            max_drawdown = 0.0

        # ----------------------------------------------------
        # Profit factor
        # ----------------------------------------------------

        profit_series = pd.to_numeric(
            trades["Net Profit"],
            errors="coerce",
        ).fillna(0)

        gross_profit = float(
            profit_series[
                profit_series > 0
            ].sum()
        )

        gross_loss = abs(
            float(
                profit_series[
                    profit_series < 0
                ].sum()
            )
        )

        if gross_loss > 0:

            profit_factor = (
                gross_profit
                /
                gross_loss
            )

        elif gross_profit > 0:

            profit_factor = 10.0

        else:

            profit_factor = 0.0

        # ----------------------------------------------------
        # Expectancy
        # ----------------------------------------------------

        expectancy = (
            net_profit
            /
            max(
                trade_count,
                1,
            )
        )

        # ----------------------------------------------------
        # Return / capital
        # ----------------------------------------------------

        return_pct = (
            net_profit
            /
            max(
                float(capital),
                1.0,
            )
            *
            100
        )

        # ----------------------------------------------------
        # Trade quality
        # ----------------------------------------------------

        trade_factor = (
            min(
                trade_count,
                20,
            )
            /
            20
            *
            10
        )

        # ----------------------------------------------------
        # Score
        #
        # 35% profitability
        # 30% win rate
        # 20% profit factor
        # 10% drawdown
        # 5% trade activity
        # ----------------------------------------------------

        profit_component = (
            np.tanh(
                return_pct / 10
            )
            *
            35
        )

        win_component = (
            win_rate
            *
            0.30
        )

        pf_component = (
            min(
                profit_factor,
                3,
            )
            /
            3
            *
            20
        )

        drawdown_penalty = (
            min(
                max_drawdown,
                20,
            )
            *
            0.50
        )

        score = (
            profit_component
            +
            win_component
            +
            pf_component
            -
            drawdown_penalty
            +
            trade_factor
        )

        score = max(
            0.0,
            min(
                100.0,
                score,
            ),
        )

        # ----------------------------------------------------
        # Result row
        # ----------------------------------------------------

        rows.append(
            {
                "Strategy": strategy,
                "Trades": trade_count,
                "Win Rate %": round(
                    win_rate,
                    2,
                ),
                "Net Profit": round(
                    net_profit,
                    2,
                ),
                "Max Drawdown %": round(
                    max_drawdown,
                    2,
                ),
                "Profit Factor": round(
                    profit_factor,
                    2,
                ),
                "Expectancy": round(
                    expectancy,
                    2,
                ),
                "Score": round(
                    score,
                    2,
                ),
                "Status": "OK",
            }
        )

    # ========================================================
    # FINAL BATTLE TABLE
    # ========================================================

    result = pd.DataFrame(
        rows
    )

    if result.empty:

        return result

    return (
        result
        .sort_values(
            [
                "Score",
                "Net Profit",
            ],
            ascending=False,
        )
        .reset_index(
            drop=True
        )
    )