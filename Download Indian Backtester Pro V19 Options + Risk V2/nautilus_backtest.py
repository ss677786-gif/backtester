# ============================================================
# V19 NAUTILUS BACKTEST ENGINE
# SELF-CONTAINED
# NAUTILUS 1.231 COMPATIBLE
# ============================================================

from __future__ import annotations

import pandas as pd

from decimal import Decimal

from nautilus_trader.backtest.engine import (
    BacktestEngine,
)

from nautilus_trader.config import (
    BacktestEngineConfig,
)

from nautilus_trader.model.enums import (
    AccountType,
    OmsType,
    BookType,
)

from nautilus_trader.model.identifiers import (
    Venue,
    InstrumentId,
    Symbol,
)

from nautilus_trader.model.currencies import (
    INR,
)

from nautilus_trader.model.objects import (
    Money,
    Price,
    Quantity,
)

from nautilus_trader.model.instruments import (
    Equity,
)


# ============================================================
# CONFIGURATION
# ============================================================

VENUE_NAME = "NSE"


# ============================================================
# FIRST TIMESTAMP
# ============================================================

def get_first_timestamp(
    df: pd.DataFrame,
):

    if df is None:

        raise ValueError(
            "DataFrame cannot be None."
        )

    if df.empty:

        raise ValueError(
            "DataFrame is empty."
        )

    timestamp = pd.Timestamp(
        df.index[0]
    )

    if timestamp.tzinfo is None:

        timestamp = timestamp.tz_localize(
            "UTC"
        )

    else:

        timestamp = timestamp.tz_convert(
            "UTC"
        )

    return timestamp


# ============================================================
# MARKET DATA PREPARATION
# ============================================================

def prepare_market_data(
    data: pd.DataFrame,
) -> pd.DataFrame:

    if data is None:

        raise ValueError(
            "Market data cannot be None."
        )

    if not isinstance(
        data,
        pd.DataFrame,
    ):

        raise TypeError(
            "Market data must be a pandas DataFrame."
        )

    if data.empty:

        raise ValueError(
            "Market data DataFrame is empty."
        )

    df = data.copy()

    # --------------------------------------------------------
    # FLATTEN MULTIINDEX
    # --------------------------------------------------------

    if isinstance(
        df.columns,
        pd.MultiIndex,
    ):

        df.columns = [
            str(column[-1]).strip()
            for column in df.columns
        ]

    # --------------------------------------------------------
    # NORMALIZE COLUMNS
    # --------------------------------------------------------

    rename_map = {}

    for column in df.columns:

        name = str(
            column
        ).strip()

        lower = name.lower()

        if lower == "open":

            rename_map[column] = "Open"

        elif lower == "high":

            rename_map[column] = "High"

        elif lower == "low":

            rename_map[column] = "Low"

        elif lower == "close":

            rename_map[column] = "Close"

        elif lower == "volume":

            rename_map[column] = "Volume"

    if rename_map:

        df = df.rename(
            columns=rename_map
        )

    # --------------------------------------------------------
    # REQUIRED COLUMNS
    # --------------------------------------------------------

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
            "Market data is missing required columns: "
            + ", ".join(missing)
        )

    # --------------------------------------------------------
    # NUMERIC
    # --------------------------------------------------------

    for column in required:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    # --------------------------------------------------------
    # REMOVE INVALID
    # --------------------------------------------------------

    df = df.dropna(
        subset=required
    )

    if df.empty:

        raise ValueError(
            "No valid OHLCV candles remain."
        )

    # --------------------------------------------------------
    # POSITIVE PRICES
    # --------------------------------------------------------

    df = df[
        (df["Open"] > 0)
        &
        (df["High"] > 0)
        &
        (df["Low"] > 0)
        &
        (df["Close"] > 0)
    ]

    if df.empty:

        raise ValueError(
            "No valid positive-price candles remain."
        )

    # --------------------------------------------------------
    # OHLC STRUCTURE
    # --------------------------------------------------------

    df = df[
        (df["High"] >= df["Low"])
        &
        (df["High"] >= df["Open"])
        &
        (df["High"] >= df["Close"])
        &
        (df["Low"] <= df["Open"])
        &
        (df["Low"] <= df["Close"])
    ]

    if df.empty:

        raise ValueError(
            "No valid OHLC candles remain."
        )

    # --------------------------------------------------------
    # DUPLICATES
    # --------------------------------------------------------

    try:

        df = df[
            ~df.index.duplicated(
                keep="last"
            )
        ]

    except Exception:

        pass

    # --------------------------------------------------------
    # CHRONOLOGICAL ORDER
    # --------------------------------------------------------

    try:

        df = df.sort_index()

    except Exception:

        pass

    return df


# ============================================================
# SAFE REPORT
# ============================================================

def _safe_report(
    name,
    function,
    errors,
):

    try:

        return function()

    except Exception as exc:

        errors[name] = str(
            exc
        )

        return pd.DataFrame()


# ============================================================
# CREATE EQUITY INSTRUMENT
# ============================================================

def create_equity_instrument(
    symbol: str,
    first_timestamp,
):

    clean_symbol = str(
        symbol
    ).strip().upper()

    if not clean_symbol:

        raise ValueError(
            "Symbol cannot be empty."
        )

    instrument_id = InstrumentId(
        symbol=Symbol(
            clean_symbol
        ),
        venue=Venue(
            VENUE_NAME
        ),
    )

    timestamp = pd.Timestamp(
        first_timestamp
    )

    if timestamp.tzinfo is None:

        timestamp = timestamp.tz_localize(
            "UTC"
        )

    else:

        timestamp = timestamp.tz_convert(
            "UTC"
        )

    ts_ns = int(
        timestamp.value
    )

    return Equity(
        instrument_id=instrument_id,

        raw_symbol=Symbol(
            clean_symbol
        ),

        currency=INR,

        price_precision=2,

        price_increment=Price(
            0.01,
            2,
        ),

        lot_size=Quantity(
            1,
            0,
        ),

        ts_event=ts_ns,

        ts_init=ts_ns,
    )


# ============================================================
# CREATE ENGINE
# ============================================================

def create_engine(
    capital: float,
):

    engine = BacktestEngine(
        BacktestEngineConfig()
    )

    venue = Venue(
        VENUE_NAME
    )

    engine.add_venue(
        venue=venue,

        oms_type=OmsType.NETTING,

        account_type=AccountType.CASH,

        starting_balances=[
            Money(
                Decimal(
                    str(capital)
                ),
                INR,
            )
        ],

        base_currency=INR,

        book_type=BookType.L1_MBP,

        bar_execution=True,
    )

    return engine


# ============================================================
# V19 NAUTILUS ENGINE
# ============================================================

def run_engine_test(
    data: pd.DataFrame,
    symbol: str,
    capital: float = 100000,
    quantity: int = 1,
    test_mode: bool = False,
    strategy_name: str = "EMA Crossover",
):

    # ========================================================
    # NORMALIZE INPUTS
    # ========================================================

    clean_symbol = str(
        symbol
    ).strip().upper()

    if not clean_symbol:

        raise ValueError(
            "Symbol cannot be empty."
        )

    clean_strategy_name = str(
        strategy_name
    ).strip()

    if not clean_strategy_name:

        clean_strategy_name = (
            "EMA Crossover"
        )

    clean_quantity = max(
        int(quantity),
        1,
    )

    clean_capital = float(
        capital
    )

    if clean_capital <= 0:

        raise ValueError(
            "Starting capital must be greater than zero."
        )

    # ========================================================
    # PREPARE MARKET DATA
    # ========================================================

    df = prepare_market_data(
        data
    )

    # ========================================================
    # CALCULATE V19 STRATEGY ONCE
    # ========================================================

    from strategy_engine import (
        apply_strategy,
    )

    strategy_data = apply_strategy(
        df.copy(),
        clean_strategy_name,
    )

    if strategy_data is None:

        raise ValueError(
            "V19 strategy returned None: "
            + clean_strategy_name
        )

    if strategy_data.empty:

        raise ValueError(
            "V19 strategy returned empty data: "
            + clean_strategy_name
        )

    # ========================================================
    # REQUIRED SIGNAL COLUMNS
    # ========================================================

    required_signals = [
        "Entry Signal",
        "Exit Signal",
        "Signal Score",
    ]

    missing = [
        column
        for column in required_signals
        if column not in strategy_data.columns
    ]

    if missing:

        raise ValueError(
            "V19 strategy missing signal columns: "
            + ", ".join(missing)
        )

    # ========================================================
    # ALIGN SIGNAL DATA
    # ========================================================

    strategy_data = (
        strategy_data
        .reindex(
            df.index
        )
    )

    # ========================================================
    # BUILD PRECOMPUTED SIGNAL MAP
    #
    # This matches the actual V19NautilusStrategy design.
    #
    # Nautilus strategy expects:
    #
    # signal_map[timestamp_ns] = {
    #     "entry": 0/1,
    #     "exit": 0/1,
    #     "score": float,
    # }
    # ========================================================

    signal_map = {}

    for timestamp, row in strategy_data.iterrows():

        timestamp_value = pd.Timestamp(
            timestamp
        )

        if timestamp_value.tzinfo is None:

            timestamp_value = (
                timestamp_value.tz_localize(
                    "UTC"
                )
            )

        else:

            timestamp_value = (
                timestamp_value.tz_convert(
                    "UTC"
                )
            )

        timestamp_ns = int(
            timestamp_value.value
        )

        try:

            entry_signal = int(
                pd.to_numeric(
                    row["Entry Signal"],
                    errors="coerce",
                )
            )

        except Exception:

            entry_signal = 0

        try:

            exit_signal = int(
                pd.to_numeric(
                    row["Exit Signal"],
                    errors="coerce",
                )
            )

        except Exception:

            exit_signal = 0

        try:

            signal_score = float(
                pd.to_numeric(
                    row["Signal Score"],
                    errors="coerce",
                )
            )

        except Exception:

            signal_score = 0.0

        signal_map[
            timestamp_ns
        ] = {

            "entry":
                entry_signal,

            "exit":
                exit_signal,

            "score":
                signal_score,
        }

    if not signal_map:

        raise ValueError(
            "V19 precomputed signal map is empty."
        )

    # ========================================================
    # FIRST TIMESTAMP
    # ========================================================

    first_timestamp = (
        get_first_timestamp(
            df
        )
    )

    # ========================================================
    # CREATE INSTRUMENT
    # ========================================================

    instrument = create_equity_instrument(
        symbol=clean_symbol,
        first_timestamp=first_timestamp,
    )

    # ========================================================
    # CREATE ENGINE
    # ========================================================

    engine = create_engine(
        capital=clean_capital
    )

    try:

        # ====================================================
        # REGISTER INSTRUMENT
        # ====================================================

        engine.add_instrument(
            instrument
        )

        # ====================================================
        # CONVERT MARKET DATA
        # ====================================================

        from nautilus_adapter import (
            convert_market_data,
        )

        converted = convert_market_data(
            df,
            clean_symbol,
        )

        if isinstance(
            converted,
            dict,
        ):

            bars = converted.get(
                "bars"
            )

        else:

            bars = converted

        if not bars:

            raise ValueError(
                "Nautilus adapter returned zero bars."
            )

        # ====================================================
        # VERIFY INSTRUMENT IDENTITY
        # ====================================================

        first_bar = bars[0]

        bar_type = (
            first_bar.bar_type
        )

        if (
            bar_type.instrument_id
            != instrument.id
        ):

            raise ValueError(
                "Instrument mismatch.\n"
                f"Instrument: {instrument.id}\n"
                f"Bars: {bar_type.instrument_id}"
            )

        # ====================================================
        # ADD MARKET DATA
        # ====================================================

        engine.add_data(
            bars
        )

        # ====================================================
        # CREATE V19 NAUTILUS STRATEGY
        # ====================================================

        from nautilus_strategy import (
            NautilusStrategyConfig,
            V19NautilusStrategy,
        )

        strategy_config = (
            NautilusStrategyConfig(
                instrument_id=(
                    instrument.id
                ),

                bar_type=(
                    bar_type
                ),

                quantity=(
                    clean_quantity
                ),

                test_mode=(
                    bool(test_mode)
                ),

                strategy_name=(
                    clean_strategy_name
                ),
            )
        )

        strategy = (
            V19NautilusStrategy(
                config=strategy_config
            )
        )

        # ====================================================
        # INJECT PRECOMPUTED V19 SIGNALS
        #
        # IMPORTANT:
        # This is the actual API exposed by
        # nautilus_strategy.py.
        # ====================================================

        strategy.signal_map = (
            signal_map
        )

        # ====================================================
        # ADD STRATEGY
        # ====================================================

        engine.add_strategy(
            strategy
        )

        # ====================================================
        # RUN NAUTILUS
        # ====================================================

        engine.run()

        # ====================================================
        # REPORTS
        # ====================================================

        report_errors = {}

        account_report = _safe_report(
            "account_report",
            lambda:
                engine.trader.generate_account_report(
                    Venue(VENUE_NAME)
                ),
            report_errors,
        )

        positions_report = _safe_report(
            "positions_report",
            lambda:
                engine.trader.generate_positions_report(),
            report_errors,
        )

        fills_report = _safe_report(
            "fills_report",
            lambda:
                engine.trader.generate_order_fills_report(),
            report_errors,
        )

        detailed_fills_report = _safe_report(
            "detailed_fills_report",
            lambda:
                engine.trader.generate_fills_report(),
            report_errors,
        )

        # ====================================================
        # NORMALIZE REPORTS
        # ====================================================

        def _normalize_report(report):

            if report is None:
                return pd.DataFrame()

            if isinstance(report, pd.DataFrame):
                return report

            try:
                return pd.DataFrame(report)
            except Exception:
                return pd.DataFrame()

        account_report = _normalize_report(
            account_report
        )

        positions_report = _normalize_report(
            positions_report
        )

        fills_report = _normalize_report(
            fills_report
        )

        detailed_fills_report = _normalize_report(
            detailed_fills_report
        )

        # ====================================================
        # CACHE / EXECUTION DIAGNOSTICS
        # ====================================================

        try:

            cache_orders_count = len(
                engine.cache.orders()
            )

        except Exception:

            cache_orders_count = 0


        # ====================================================
        # CACHE / EXECUTION DIAGNOSTICS
        # ====================================================

        try:

            cache_orders_count = int(
                engine.cache.orders_total_count()
            )

        except Exception:

            try:
                cache_orders_count = len(
                    engine.cache.orders()
                )
            except Exception:
                cache_orders_count = 0


        # ====================================================
        # CURRENT OPEN POSITIONS
        # ====================================================

        try:

            cache_positions_count = int(
                engine.cache.positions_open_count()
            )

        except Exception:

            try:

                open_positions = (
                    engine.cache.positions_open()
                )

                cache_positions_count = len(
                    open_positions
                    if open_positions is not None
                    else []
                )

            except Exception:

                cache_positions_count = 0


        # ====================================================
        # CLOSED POSITIONS
        # ====================================================

        try:

            cache_closed_positions_count = int(
                engine.cache.positions_closed_count()
            )

        except Exception:

            try:

                closed_positions = (
                    engine.cache.positions_closed()
                )

                cache_closed_positions_count = len(
                    closed_positions
                    if closed_positions is not None
                    else []
                )

            except Exception:

                cache_closed_positions_count = 0


        # ====================================================
        # TOTAL POSITIONS
        # ====================================================

        try:

            cache_total_positions_count = int(
                engine.cache.positions_total_count()
            )

        except Exception:

            try:

                all_positions = (
                    engine.cache.positions()
                )

                cache_total_positions_count = len(
                    all_positions
                    if all_positions is not None
                    else []
                )

            except Exception:

                cache_total_positions_count = 0


        # ====================================================
        # POSITION SNAPSHOTS
        # ====================================================

        try:

            cache_position_snapshots_count = len(
                engine.cache.position_snapshots()
            )

        except Exception:

            cache_position_snapshots_count = 0


        # ====================================================
        # FILLS
        # ====================================================

        try:

            fills_count = int(
                len(fills_report)
            )

        except Exception:

            fills_count = 0


        # ====================================================
        # EXECUTION DIAGNOSTICS
        # ====================================================

        execution_diagnostics = {

            "orders":
                int(cache_orders_count),

            "open_positions":
                int(cache_positions_count),

            "closed_positions":
                int(cache_closed_positions_count),

            "total_positions":
                int(cache_total_positions_count),

            "position_snapshots":
                int(cache_position_snapshots_count),

            "fills":
                int(fills_count),
        }

        # ====================================================
        # RESULT
        # ====================================================

        return {

            "status":
                "SUCCESS",

            "engine":
                "NautilusTrader",

            "symbol":
                clean_symbol,

            "instrument":
                str(
                    instrument.id
                ),

            "venue":
                VENUE_NAME,

            "capital":
                clean_capital,

            "quantity":
                clean_quantity,

            "candles":
                int(
                    len(df)
                ),

            "nautilus_bars":
                int(
                    len(bars)
                ),

            "strategy":
                str(
                    strategy.strategy_name
                ),

            "requested_strategy":
                clean_strategy_name,

            "test_mode":
                bool(test_mode),

            "bar_type":
                str(
                    bar_type
                ),

            "first_date":
                str(
                    df.index[0]
                ),

            "last_date":
                str(
                    df.index[-1]
                ),

            "strategy_entries":
                int(
                    strategy.strategy_entries
                ),

            "strategy_exits":
                int(
                    strategy.strategy_exits
                ),

            "bars_processed":
                int(
                    strategy.bars_processed
                ),

            "last_signal":
                int(
                    strategy.last_signal
                ),

            "last_exit_signal":
                int(
                    strategy.last_exit_signal
                ),

            "last_signal_score":
                float(
                    strategy.last_signal_score
                ),

            "precomputed_signals":
                int(
                    len(signal_map)
                ),

            "account_report":
                account_report,

            "positions_report":
                positions_report,

            "fills_report":
                fills_report,

            "detailed_fills_report":
                detailed_fills_report,

            "account_report_rows":
                len(account_report)
                if isinstance(
                    account_report,
                    pd.DataFrame,
                )
                else 0,

            "positions_report_rows":
                len(positions_report)
                if isinstance(
                    positions_report,
                    pd.DataFrame,
                )
                else 0,

            "fills_report_rows":
                len(fills_report)
                if isinstance(
                    fills_report,
                    pd.DataFrame,
                )
                else 0,

            "detailed_fills_rows":
                len(detailed_fills_report)
                if isinstance(
                    detailed_fills_report,
                    pd.DataFrame,
                )
                else 0,

            "cache_orders_count":
                int(
                    cache_orders_count
                ),

            "cache_positions_count":
                int(
                    cache_positions_count
                ),

            "cache_closed_positions_count":
                int(
                    cache_closed_positions_count
                ),

            "cache_position_snapshots_count":
                int(
                    cache_position_snapshots_count
                ),

            "report_errors":
                report_errors,
        }

    finally:

        try:

            engine.dispose()

        except Exception:

            pass