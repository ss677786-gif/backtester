import pandas as pd
import numpy as np


# ============================================================
# INDIAN BACKTESTER PRO V19
# PROFESSIONAL BACKTEST ENGINE
# ============================================================
#
# Flow:
#
# Strategy Signal
#       ↓
# Next Candle Open Entry
#       ↓
# OPEN POSITION
#       ↓
# ┌──────────────────────────────┐
# │ Stop Loss                    │
# │ Target                       │
# │ Trailing Stop                │
# │ Strategy Exit Signal         │
# └──────────────────────────────┘
#       ↓
# SELL
#       ↓
# Indian transaction costs
#       ↓
# Equity / Drawdown / Metrics
#
# Signal:
#   1 = new BUY event
#   0 = no new BUY event
#
# Exit Signal:
#   1 = strategy wants to exit
#   0 = hold
# ============================================================


# ============================================================
# SAFE NUMBER
# ============================================================

def _safe_float(value, default=0.0):

    try:

        value = float(value)

        if np.isnan(value):
            return default

        return value

    except Exception:

        return default


# ============================================================
# INDIAN TRANSACTION COST MODEL
# ============================================================

def calculate_costs(
    buy_price,
    sell_price,
    quantity,
    brokerage=20.0,
):

    buy_turnover = (
        buy_price * quantity
    )

    sell_turnover = (
        sell_price * quantity
    )

    total_turnover = (
        buy_turnover
        +
        sell_turnover
    )

    # --------------------------------------------------------
    # Brokerage
    # --------------------------------------------------------

    buy_brokerage = min(
        brokerage,
        buy_turnover * 0.0003,
    )

    sell_brokerage = min(
        brokerage,
        sell_turnover * 0.0003,
    )

    brokerage_total = (
        buy_brokerage
        +
        sell_brokerage
    )

    # --------------------------------------------------------
    # STT
    # --------------------------------------------------------

    stt = (
        sell_turnover * 0.001
    )

    # --------------------------------------------------------
    # Exchange transaction charges
    # --------------------------------------------------------

    exchange_charges = (
        total_turnover
        *
        0.0000297
    )

    # --------------------------------------------------------
    # SEBI charges
    # --------------------------------------------------------

    sebi = (
        total_turnover
        *
        0.000001
    )

    # --------------------------------------------------------
    # Stamp duty
    # --------------------------------------------------------

    stamp_duty = (
        buy_turnover
        *
        0.00015
    )

    # --------------------------------------------------------
    # GST
    # --------------------------------------------------------

    gst = (
        brokerage_total
        +
        exchange_charges
    ) * 0.18

    total_cost = (
        brokerage_total
        +
        stt
        +
        exchange_charges
        +
        sebi
        +
        stamp_duty
        +
        gst
    )

    return {

        "Brokerage":
            brokerage_total,

        "STT":
            stt,

        "Exchange Charges":
            exchange_charges,

        "SEBI Charges":
            sebi,

        "Stamp Duty":
            stamp_duty,

        "GST":
            gst,

        "Total Costs":
            total_cost,
    }


# ============================================================
# BACKTEST ENGINE
# ============================================================

def run_backtest(
    data,
    quantity=1,
    capital=100000,
    brokerage=20,
    stop_loss=2,
    target_profit=5,
    trailing_stop=True,
    risk_percent=0,
    slippage_pct=0.02,
):

    # ========================================================
    # VALIDATE DATA
    # ========================================================

    if data is None:

        return pd.DataFrame()

    if len(data) < 2:

        return pd.DataFrame()

    df = data.copy()

    required_columns = [
        "Open",
        "High",
        "Low",
        "Close",
        "Signal",
    ]

    missing = [
        col
        for col in required_columns
        if col not in df.columns
    ]

    if missing:

        raise ValueError(
            "Backtest missing columns: "
            +
            ", ".join(missing)
        )

    # Exit Signal is optional for compatibility,
    # but V19 strategy engine provides it.
    if "Exit Signal" not in df.columns:

        df["Exit Signal"] = 0

    df = df.dropna(
        subset=[
            "Open",
            "High",
            "Low",
            "Close",
            "Signal",
        ]
    ).copy()

    if len(df) < 2:

        return pd.DataFrame()

    # ========================================================
    # PARAMETERS
    # ========================================================

    quantity = max(
        int(quantity),
        1,
    )

    capital = float(
        capital
    )

    brokerage = max(
        float(brokerage),
        0.0,
    )

    stop_loss = max(
        float(stop_loss),
        0.0,
    )

    target_profit = max(
        float(target_profit),
        0.0,
    )

    slippage_pct = max(
        float(slippage_pct),
        0.0,
    )

    # ========================================================
    # STATE
    # ========================================================

    position = False

    entry_price = 0.0
    entry_index = None
    entry_date = None

    highest_price = 0.0

    entry_signal_score = 0.0

    equity = capital

    trades = []

    trade_id = 0

    # ========================================================
    # TRADE CREATION
    # ========================================================

    def close_trade(
        exit_index,
        exit_price,
        exit_reason,
    ):

        nonlocal equity
        nonlocal trade_id

        # ----------------------------------------------------
        # Gross P&L
        # ----------------------------------------------------

        gross_profit = (
            exit_price
            -
            entry_price
        ) * quantity

        # ----------------------------------------------------
        # Transaction costs
        # ----------------------------------------------------

        costs = calculate_costs(
            entry_price,
            exit_price,
            quantity,
            brokerage,
        )

        total_costs = (
            costs["Total Costs"]
        )

        # ----------------------------------------------------
        # Net P&L
        # ----------------------------------------------------

        net_profit = (
            gross_profit
            -
            total_costs
        )

        equity += net_profit

        trade_id += 1

        # ----------------------------------------------------
        # Profit %
        # ----------------------------------------------------

        if entry_price != 0:

            profit_pct = (
                (
                    exit_price
                    -
                    entry_price
                )
                /
                entry_price
                *
                100
            )

        else:

            profit_pct = 0.0

        # ----------------------------------------------------
        # Holding period
        # ----------------------------------------------------

        holding_bars = (
            exit_index
            -
            entry_index
        )

        # ----------------------------------------------------
        # Trade record
        # ----------------------------------------------------

        return {

            "Trade ID":
                trade_id,

            "Entry Index":
                entry_index,

            "Entry Date":
                entry_date,

            "Exit Index":
                exit_index,

            "Exit Date":
                df.index[exit_index],

            "Holding Bars":
                holding_bars,

            "Quantity":
                quantity,

            "Entry Price":
                round(
                    entry_price,
                    2,
                ),

            "Exit Price":
                round(
                    exit_price,
                    2,
                ),

            "Profit %":
                round(
                    profit_pct,
                    2,
                ),

            "Gross Profit":
                round(
                    gross_profit,
                    2,
                ),

            "Brokerage":
                round(
                    costs["Brokerage"],
                    2,
                ),

            "STT":
                round(
                    costs["STT"],
                    2,
                ),

            "Exchange Charges":
                round(
                    costs[
                        "Exchange Charges"
                    ],
                    2,
                ),

            "SEBI Charges":
                round(
                    costs["SEBI Charges"],
                    2,
                ),

            "Stamp Duty":
                round(
                    costs["Stamp Duty"],
                    2,
                ),

            "GST":
                round(
                    costs["GST"],
                    2,
                ),

            "Total Costs":
                round(
                    total_costs,
                    2,
                ),

            "Net Profit":
                round(
                    net_profit,
                    2,
                ),

            "Exit Reason":
                exit_reason,

            "AI Signal Score":
                round(
                    entry_signal_score,
                    2,
                ),

            "Equity":
                round(
                    equity,
                    2,
                ),
        }

    # ========================================================
    # MAIN CANDLE LOOP
    # ========================================================

    for i in range(
        len(df)
    ):

        open_price = _safe_float(
            df["Open"].iloc[i]
        )

        high_price = _safe_float(
            df["High"].iloc[i]
        )

        low_price = _safe_float(
            df["Low"].iloc[i]
        )

        close_price = _safe_float(
            df["Close"].iloc[i]
        )

        signal = int(
            _safe_float(
                df["Signal"].iloc[i]
            )
        )

        exit_signal = int(
            _safe_float(
                df["Exit Signal"].iloc[i]
            )
        )

        # ====================================================
        # POSITION MANAGEMENT
        # ====================================================

        if position:

            # ------------------------------------------------
            # Update highest price
            # ------------------------------------------------

            highest_price = max(
                highest_price,
                high_price,
            )

            # ------------------------------------------------
            # Calculate SL
            # ------------------------------------------------

            stop_price = (
                entry_price
                *
                (
                    1
                    -
                    stop_loss
                    / 100
                )
            )

            # ------------------------------------------------
            # Calculate Target
            # ------------------------------------------------

            target_price = (
                entry_price
                *
                (
                    1
                    +
                    target_profit
                    / 100
                )
            )

            # ------------------------------------------------
            # Trailing Stop
            # ------------------------------------------------

            trailing_price = None

            if trailing_stop:

                trailing_price = (
                    highest_price
                    *
                    (
                        1
                        -
                        stop_loss
                        / 100
                    )
                )

            exit_reason = None
            raw_exit_price = None

            # =================================================
            # EXIT PRIORITY
            # =================================================
            #
            # 1. Stop Loss
            # 2. Target
            # 3. Trailing Stop
            # 4. Strategy Exit
            #
            # If SL and Target both happen in same candle,
            # SL wins because OHLC cannot tell us which event
            # happened first.
            # =================================================

            if (
                low_price
                <=
                stop_price
            ):

                exit_reason = (
                    "Stop Loss"
                )

                raw_exit_price = (
                    stop_price
                )

            elif (
                high_price
                >=
                target_price
            ):

                exit_reason = (
                    "Target"
                )

                raw_exit_price = (
                    target_price
                )

            elif (
                trailing_stop
                and
                trailing_price is not None
                and
                low_price
                <=
                trailing_price
            ):

                exit_reason = (
                    "Trailing Stop"
                )

                raw_exit_price = (
                    trailing_price
                )

            elif (
                exit_signal == 1
            ):

                exit_reason = (
                    "Strategy Exit"
                )

                raw_exit_price = (
                    close_price
                )

            # =================================================
            # EXECUTE SELL
            # =================================================

            if exit_reason is not None:

                # SELL slippage.
                exit_price = (
                    raw_exit_price
                    *
                    (
                        1
                        -
                        slippage_pct
                        / 100
                    )
                )

                trade = close_trade(
                    i,
                    exit_price,
                    exit_reason,
                )

                trades.append(
                    trade
                )

                # Reset position.
                position = False

                entry_price = 0.0
                entry_index = None
                entry_date = None

                highest_price = 0.0

                entry_signal_score = 0.0

                # ------------------------------------------------
                # Important:
                # Same candle cannot open a second trade.
                # ------------------------------------------------

                continue

            # Position remains open.
            continue

        # ====================================================
        # BUY ENTRY
        # ====================================================
        #
        # Signal at candle i is executed at candle i+1 Open.
        # ====================================================

        if (
            not position
            and
            signal == 1
            and
            i + 1 < len(df)
        ):

            next_open = _safe_float(
                df["Open"].iloc[
                    i + 1
                ]
            )

            if next_open <= 0:

                continue

            # ------------------------------------------------
            # BUY slippage
            # ------------------------------------------------

            entry_price = (
                next_open
                *
                (
                    1
                    +
                    slippage_pct
                    / 100
                )
            )

            entry_index = (
                i + 1
            )

            entry_date = (
                df.index[
                    entry_index
                ]
            )

            highest_price = (
                entry_price
            )

            position = True

            # ------------------------------------------------
            # Signal score
            # ------------------------------------------------

            if (
                "Signal Score"
                in df.columns
            ):

                entry_signal_score = (
                    _safe_float(
                        df[
                            "Signal Score"
                        ].iloc[i]
                    )
                )

            else:

                entry_signal_score = 0.0

    # ========================================================
    # FORCE CLOSE AT END OF DATA
    # ========================================================

    if position:

        final_index = (
            len(df) - 1
        )

        final_close = _safe_float(
            df[
                "Close"
            ].iloc[
                final_index
            ]
        )

        final_exit_price = (
            final_close
            *
            (
                1
                -
                slippage_pct
                / 100
            )
        )

        trade = close_trade(
            final_index,
            final_exit_price,
            "End of Data",
        )

        trades.append(
            trade
        )

        position = False

    # ========================================================
    # NO TRADES
    # ========================================================

    if not trades:

        return pd.DataFrame()

    # ========================================================
    # TRADE DATAFRAME
    # ========================================================

    trade_df = pd.DataFrame(
        trades
    )

    # ========================================================
    # EQUITY CURVE
    # ========================================================

    trade_df[
        "Peak Equity"
    ] = (
        trade_df[
            "Equity"
        ]
        .cummax()
    )

    trade_df[
        "Drawdown"
    ] = (
        trade_df[
            "Equity"
        ]
        -
        trade_df[
            "Peak Equity"
        ]
    )

    trade_df[
        "Drawdown %"
    ] = np.where(
        trade_df[
            "Peak Equity"
        ] != 0,

        (
            trade_df[
                "Drawdown"
            ]
            /
            trade_df[
                "Peak Equity"
            ]
            *
            100
        ),

        0.0,
    )

    # ========================================================
    # PERFORMANCE METRICS
    # ========================================================

    profits = trade_df[
        "Net Profit"
    ]

    winning = profits[
        profits > 0
    ]

    losing = profits[
        profits < 0
    ]

    # --------------------------------------------------------
    # Win Rate
    # --------------------------------------------------------

    win_rate = (
        (
            profits > 0
        ).mean()
        *
        100
    )

    # --------------------------------------------------------
    # Gross Profit / Loss
    # --------------------------------------------------------

    gross_profit = float(
        winning.sum()
    )

    gross_loss = abs(
        float(
            losing.sum()
        )
    )

    # --------------------------------------------------------
    # Profit Factor
    # --------------------------------------------------------

    if gross_loss > 0:

        profit_factor = (
            gross_profit
            /
            gross_loss
        )

    elif gross_profit > 0:

        profit_factor = float(
            "inf"
        )

    else:

        profit_factor = 0.0

    # --------------------------------------------------------
    # Expectancy
    # --------------------------------------------------------

    expectancy = float(
        profits.mean()
    )

    # --------------------------------------------------------
    # Sharpe
    # --------------------------------------------------------

    trade_returns = (
        profits
        /
        max(
            capital,
            1,
        )
    )

    if (
        len(trade_returns) > 1
        and
        trade_returns.std(
            ddof=1
        ) > 0
    ):

        sharpe = (
            trade_returns.mean()
            /
            trade_returns.std(
                ddof=1
            )
        ) * np.sqrt(
            len(
                trade_returns
            )
        )

    else:

        sharpe = 0.0

    # --------------------------------------------------------
    # Maximum Drawdown
    # --------------------------------------------------------

    max_drawdown = abs(
        float(
            trade_df[
                "Drawdown %"
            ].min()
        )
    )

    # --------------------------------------------------------
    # Total Net Profit
    # --------------------------------------------------------

    total_net_profit = float(
        profits.sum()
    )

    # ========================================================
    # SUMMARY COLUMNS
    # ========================================================

    trade_df[
        "Win Rate %"
    ] = round(
        win_rate,
        2,
    )

    trade_df[
        "Profit Factor"
    ] = (
        round(
            profit_factor,
            2,
        )
        if np.isfinite(
            profit_factor
        )
        else float("inf")
    )

    trade_df[
        "Expectancy"
    ] = round(
        expectancy,
        2,
    )

    trade_df[
        "Sharpe"
    ] = round(
        sharpe,
        3,
    )

    trade_df[
        "Max Drawdown %"
    ] = round(
        max_drawdown,
        2,
    )

    trade_df[
        "Total Trades"
    ] = len(
        trade_df
    )

    trade_df[
        "Total Net Profit"
    ] = round(
        total_net_profit,
        2,
    )

    trade_df[
        "Final Equity"
    ] = round(
        equity,
        2,
    )

    trade_df[
        "Capital"
    ] = float(
        capital
    )

    return trade_df