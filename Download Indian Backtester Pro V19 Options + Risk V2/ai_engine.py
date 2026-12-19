import math
import pandas as pd


# ============================================================
# V19 AI ENGINE
# ============================================================

DECISION_THRESHOLDS = {
    "STRONG BUY": 80.0,
    "BUY": 65.0,
    "WATCH": 50.0,
}


def _safe_float(value, default=0.0):
    try:
        if value is None:
            return default

        value = float(value)

        if not math.isfinite(value):
            return default

        return value

    except (TypeError, ValueError):
        return default


def _clamp(value, minimum=0.0, maximum=100.0):
    return max(
        minimum,
        min(maximum, value),
    )


# ============================================================
# MARKET REGIME
# ============================================================

def detect_market_regime(data):
    """
    Detects a simple market regime from available indicators.

    Returns:
        BULLISH
        BEARISH
        SIDEWAYS
    """

    if data is None or len(data) == 0:
        return "UNKNOWN"

    latest = data.iloc[-1]

    close = _safe_float(
        latest.get("Close")
    )

    ema_fast = _safe_float(
        latest.get("EMA Fast")
    )

    ema_slow = _safe_float(
        latest.get("EMA Slow")
    )

    rsi = _safe_float(
        latest.get("RSI"),
        50.0,
    )

    macd = _safe_float(
        latest.get("MACD")
    )

    macd_signal = _safe_float(
        latest.get("MACD Signal")
    )

    bullish_points = 0
    bearish_points = 0

    if close > 0 and ema_fast > 0 and ema_slow > 0:

        if close > ema_fast:
            bullish_points += 1

        else:
            bearish_points += 1

        if ema_fast > ema_slow:
            bullish_points += 1

        else:
            bearish_points += 1

    if rsi >= 55:
        bullish_points += 1

    elif rsi <= 45:
        bearish_points += 1

    if macd > macd_signal:
        bullish_points += 1

    elif macd < macd_signal:
        bearish_points += 1

    if bullish_points >= 3:
        return "BULLISH"

    if bearish_points >= 3:
        return "BEARISH"

    return "SIDEWAYS"


# ============================================================
# STRATEGY ANALYSIS
# ============================================================

def _strategy_row_score(row):
    """
    Converts battle statistics into a normalized AI score.
    """

    score = _safe_float(
        row.get("Score")
    )

    win_rate = _safe_float(
        row.get("Win Rate %")
    )

    net_profit = _safe_float(
        row.get("Net Profit")
    )

    drawdown = abs(
        _safe_float(
            row.get("Max Drawdown %")
        )
    )

    profit_factor = _safe_float(
        row.get("Profit Factor")
    )

    trades = int(
        _safe_float(
            row.get("Trades")
        )
    )

    # Existing strategy-battle score
    battle_component = _clamp(
        score
    )

    # Win-rate component
    win_component = _clamp(
        win_rate
    )

    # Profit component
    profit_component = 0.0

    if net_profit > 0:
        profit_component = min(
            100.0,
            net_profit / 1000.0,
        )

    # Profit factor
    if profit_factor > 0:
        pf_component = min(
            100.0,
            profit_factor * 25.0,
        )

    else:
        pf_component = 0.0

    # Drawdown
    drawdown_component = _clamp(
        100.0 - drawdown * 5.0
    )

    # Sample-size confidence
    sample_component = min(
        100.0,
        trades / 20.0 * 100.0,
    )

    ai_score = (
        battle_component * 0.35
        + win_component * 0.20
        + profit_component * 0.10
        + pf_component * 0.15
        + drawdown_component * 0.10
        + sample_component * 0.10
    )

    return _clamp(
        ai_score
    )


# ============================================================
# AI STRATEGY SELECTION
# ============================================================

def select_strategy(battle_df):
    """
    Selects the strongest strategy from Strategy Battle.
    """

    if battle_df is None:
        return None

    if not isinstance(
        battle_df,
        pd.DataFrame,
    ):
        return None

    if battle_df.empty:
        return None

    df = battle_df.copy()

    if "Strategy" not in df.columns:
        return None

    df["AI Score"] = df.apply(
        _strategy_row_score,
        axis=1,
    )

    df = df.sort_values(
        ["AI Score", "Score"],
        ascending=False,
    ).reset_index(drop=True)

    return df.iloc[0]


# ============================================================
# CONFIDENCE
# ============================================================

def calculate_confidence(
    strategy_score,
    market_regime,
    win_rate,
    drawdown,
    profit_factor,
):
    """
    Calculates AI confidence from multiple independent factors.
    """

    strategy_score = _clamp(
        strategy_score
    )

    win_rate = _clamp(
        win_rate
    )

    drawdown = max(
        0.0,
        drawdown,
    )

    profit_factor = max(
        0.0,
        profit_factor,
    )

    # Risk-adjusted drawdown score
    risk_score = _clamp(
        100.0 - drawdown * 5.0
    )

    # Profit factor score
    pf_score = min(
        100.0,
        profit_factor * 25.0,
    )

    # Market regime adjustment
    regime_score = 50.0

    if market_regime == "BULLISH":
        regime_score = 90.0

    elif market_regime == "SIDEWAYS":
        regime_score = 55.0

    elif market_regime == "BEARISH":
        regime_score = 25.0

    confidence = (
        strategy_score * 0.35
        + win_rate * 0.20
        + risk_score * 0.15
        + pf_score * 0.15
        + regime_score * 0.15
    )

    return _clamp(
        confidence
    )


# ============================================================
# ENTRY PROBABILITY
# ============================================================

def calculate_entry_probability(
    strategy_score,
    confidence,
    market_score,
    risk_reward_score,
):
    """
    V19 entry probability.

    Strategy quality
    + AI confidence
    + market condition
    + risk/reward
    """

    probability = (
        strategy_score * 0.30
        + confidence * 0.35
        + market_score * 0.20
        + risk_reward_score * 0.15
    )

    return _clamp(
        probability
    )


# ============================================================
# MARKET SCORE
# ============================================================

def calculate_market_score(
    data,
):
    """
    Calculates current market condition score.
    """

    regime = detect_market_regime(
        data
    )

    if regime == "BULLISH":
        return 85.0

    if regime == "SIDEWAYS":
        return 55.0

    if regime == "BEARISH":
        return 25.0

    return 50.0


# ============================================================
# RISK / REWARD
# ============================================================

def calculate_risk_reward_score(
    stop_loss_pct,
    target_pct,
):
    stop_loss_pct = max(
        0.01,
        _safe_float(
            stop_loss_pct,
            2.0,
        ),
    )

    target_pct = max(
        0.01,
        _safe_float(
            target_pct,
            5.0,
        ),
    )

    risk_reward = (
        target_pct
        / stop_loss_pct
    )

    # 1:2 RR = strong
    score = min(
        100.0,
        risk_reward / 2.0 * 100.0,
    )

    return _clamp(
        score
    )


# ============================================================
# MAIN AI DECISION
# ============================================================

def ai_decision(
    battle_df,
    current_price,
    stop_loss_pct=2.0,
    target_pct=5.0,
    data=None,
):
    """
    Main V19 AI decision function.

    Returns a dictionary consumed directly by app.py.
    """

    current_price = _safe_float(
        current_price
    )

    stop_loss_pct = max(
        0.01,
        _safe_float(
            stop_loss_pct,
            2.0,
        ),
    )

    target_pct = max(
        0.01,
        _safe_float(
            target_pct,
            5.0,
        ),
    )

    selected = select_strategy(
        battle_df
    )

    # --------------------------------------------------------
    # No strategy available
    # --------------------------------------------------------

    if selected is None:

        return {
            "decision": "WAIT",
            "strategy": "-",
            "confidence": 0.0,
            "entry_probability": 0.0,
            "market_regime": "UNKNOWN",
            "entry": current_price,
            "stop_loss": current_price
            * (1 - stop_loss_pct / 100),
            "target": current_price
            * (1 + target_pct / 100),
            "strategy_score": 0.0,
            "risk_reward": 0.0,
        }

    # --------------------------------------------------------
    # Selected strategy statistics
    # --------------------------------------------------------

    strategy_name = str(
        selected.get(
            "Strategy",
            "-",
        )
    )

    strategy_score = _strategy_row_score(
        selected
    )

    win_rate = _safe_float(
        selected.get(
            "Win Rate %",
            0,
        )
    )

    drawdown = abs(
        _safe_float(
            selected.get(
                "Max Drawdown %",
                0,
            )
        )
    )

    profit_factor = _safe_float(
        selected.get(
            "Profit Factor",
            0,
        )
    )

    # --------------------------------------------------------
    # Market
    # --------------------------------------------------------

    market_regime = "UNKNOWN"

    if data is not None:

        market_regime = detect_market_regime(
            data
        )

        market_score = calculate_market_score(
            data
        )

    else:

        market_score = 50.0

    # --------------------------------------------------------
    # Risk / Reward
    # --------------------------------------------------------

    risk_reward = (
        target_pct
        / stop_loss_pct
    )

    risk_reward_score = (
        calculate_risk_reward_score(
            stop_loss_pct,
            target_pct,
        )
    )

    # --------------------------------------------------------
    # Confidence
    # --------------------------------------------------------

    confidence = calculate_confidence(
        strategy_score,
        market_regime,
        win_rate,
        drawdown,
        profit_factor,
    )

    # --------------------------------------------------------
    # Entry Probability
    # --------------------------------------------------------

    entry_probability = (
        calculate_entry_probability(
            strategy_score,
            confidence,
            market_score,
            risk_reward_score,
        )
    )

    # --------------------------------------------------------
    # Decision
    # --------------------------------------------------------

    if (
        entry_probability
        >= DECISION_THRESHOLDS[
            "STRONG BUY"
        ]
    ):

        decision = "STRONG BUY"

    elif (
        entry_probability
        >= DECISION_THRESHOLDS[
            "BUY"
        ]
    ):

        decision = "BUY"

    elif (
        entry_probability
        >= DECISION_THRESHOLDS[
            "WATCH"
        ]
    ):

        decision = "WATCH"

    else:

        decision = "WAIT"

    # --------------------------------------------------------
    # Entry / SL / Target
    # --------------------------------------------------------

    entry = current_price

    stop_loss = (
        entry
        * (1 - stop_loss_pct / 100)
    )

    target = (
        entry
        * (1 + target_pct / 100)
    )

    # --------------------------------------------------------
    # Bearish market protection
    # --------------------------------------------------------

    if market_regime == "BEARISH":

        if decision == "STRONG BUY":
            decision = "BUY"

        elif decision == "BUY":
            decision = "WATCH"

    # --------------------------------------------------------
    # Final result
    # --------------------------------------------------------

    return {
        "decision": decision,

        "strategy": strategy_name,

        "confidence": round(
            confidence,
            2,
        ),

        "entry_probability": round(
            entry_probability,
            2,
        ),

        "market_regime": market_regime,

        "market_score": round(
            market_score,
            2,
        ),

        "strategy_score": round(
            strategy_score,
            2,
        ),

        "win_rate": round(
            win_rate,
            2,
        ),

        "drawdown": round(
            drawdown,
            2,
        ),

        "profit_factor": round(
            profit_factor,
            2,
        ),

        "risk_reward": round(
            risk_reward,
            2,
        ),

        "risk_reward_score": round(
            risk_reward_score,
            2,
        ),

        "entry": round(
            entry,
            2,
        ),

        "stop_loss": round(
            stop_loss,
            2,
        ),

        "target": round(
            target,
            2,
        ),
    }