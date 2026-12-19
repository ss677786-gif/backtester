from __future__ import annotations

import pandas as pd

from nautilus_trader.model.data import Bar, BarType
from nautilus_trader.model.identifiers import (
    InstrumentId,
    Symbol,
    Venue,
)
from nautilus_trader.model.objects import Price, Quantity


# ============================================================
# V19 NAUTILUS MARKET DATA ADAPTER
# ============================================================
#
# Architecture:
#
# Yahoo / CSV
#      ↓
# pandas DataFrame
#      ↓
# OHLCV validation
#      ↓
# Nautilus Bar
#      ↓
# RELIANCE.NS.NSE InstrumentId
#      ↓
# Nautilus BacktestEngine
#
# IMPORTANT:
# The InstrumentId MUST exactly match the instrument registered
# inside nautilus_backtest.py.
#
# Registered instrument:
#
#     RELIANCE.NS.NSE
#
# Therefore bars MUST also use:
#
#     RELIANCE.NS.NSE
#
# ============================================================


DEFAULT_SYMBOL = "RELIANCE.NS"
DEFAULT_VENUE = "NSE"


# ============================================================
# NORMALIZE SYMBOL
# ============================================================

def normalize_symbol(symbol: str) -> str:
    """
    Normalize the external Yahoo/CSV symbol.

    Example:
        RELIANCE.NS
        → RELIANCE.NS
    """

    clean_symbol = str(symbol).strip().upper()

    if not clean_symbol:
        raise ValueError(
            "Symbol cannot be empty."
        )

    return clean_symbol


# ============================================================
# CREATE INSTRUMENT ID
# ============================================================

def create_instrument_id(
    symbol: str = DEFAULT_SYMBOL,
) -> InstrumentId:
    """
    Create the SAME InstrumentId used by
    nautilus_backtest.py.

    Example:

        RELIANCE.NS
              ↓
        RELIANCE.NS.NSE
    """

    clean_symbol = normalize_symbol(symbol)

    symbol_obj = Symbol(
        clean_symbol
    )

    venue_obj = Venue(
        DEFAULT_VENUE
    )

    return InstrumentId(
        symbol=symbol_obj,
        venue=venue_obj,
    )


# ============================================================
# VALIDATE OHLCV
# ============================================================

def validate_ohlcv(
    data: pd.DataFrame,
) -> pd.DataFrame:
    """
    Validate and normalize OHLCV market data.
    """

    if not isinstance(
        data,
        pd.DataFrame,
    ):
        raise TypeError(
            "data must be a pandas DataFrame"
        )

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
        if column not in data.columns
    ]

    if missing:

        raise ValueError(
            "Missing OHLCV columns: "
            + ", ".join(missing)
        )

    df = data.copy()

    # --------------------------------------------------------
    # Detect datetime column if index is not datetime
    # --------------------------------------------------------

    if not isinstance(
        df.index,
        pd.DatetimeIndex,
    ):

        datetime_columns = [
            "Date",
            "Datetime",
            "date",
            "datetime",
        ]

        found_datetime = False

        for column in datetime_columns:

            if column in df.columns:

                df[column] = pd.to_datetime(
                    df[column],
                    errors="coerce",
                )

                df = df.set_index(
                    column
                )

                found_datetime = True
                break

        if not found_datetime:

            raise ValueError(
                "Data requires a DatetimeIndex "
                "or a Date/Datetime column."
            )

    # --------------------------------------------------------
    # Convert OHLCV to numeric
    # --------------------------------------------------------

    for column in required:

        df[column] = pd.to_numeric(
            df[column],
            errors="coerce",
        )

    # --------------------------------------------------------
    # Remove invalid rows
    # --------------------------------------------------------

    df = df.dropna(
        subset=required
    )

    # --------------------------------------------------------
    # Remove duplicate timestamps
    # --------------------------------------------------------

    df = df[
        ~df.index.duplicated(
            keep="last"
        )
    ]

    # --------------------------------------------------------
    # Sort chronologically
    # --------------------------------------------------------

    df = df.sort_index()

    if df.empty:

        raise ValueError(
            "No valid OHLCV data available."
        )

    # --------------------------------------------------------
    # UTC normalization
    # --------------------------------------------------------

    if df.index.tz is None:

        df.index = df.index.tz_localize(
            "UTC"
        )

    else:

        df.index = df.index.tz_convert(
            "UTC"
        )

    return df


# ============================================================
# CREATE BAR TYPE
# ============================================================

def create_bar_type(
    symbol: str = DEFAULT_SYMBOL,
) -> BarType:
    """
    Create the Nautilus BarType using the EXACT registered
    InstrumentId.

    IMPORTANT:

        Wrong:
            RELIANCE.NS

        Correct:
            RELIANCE.NS.NSE
    """

    instrument_id = create_instrument_id(
        symbol
    )

    return BarType.from_str(
        f"{instrument_id}-1-DAY-LAST-EXTERNAL"
    )


# ============================================================
# CREATE SINGLE BAR
# ============================================================

def create_bar(
    bar_type: BarType,
    timestamp,
    open_price: float,
    high_price: float,
    low_price: float,
    close_price: float,
    volume: float,
) -> Bar:
    """
    Convert one OHLCV row into a Nautilus Bar.
    """

    ts = pd.Timestamp(
        timestamp
    )

    if ts.tzinfo is None:

        ts = ts.tz_localize(
            "UTC"
        )

    else:

        ts = ts.tz_convert(
            "UTC"
        )

    ts_ns = int(
        ts.value
    )

    return Bar(
        bar_type=bar_type,

        open=Price.from_str(
            f"{float(open_price):.2f}"
        ),

        high=Price.from_str(
            f"{float(high_price):.2f}"
        ),

        low=Price.from_str(
            f"{float(low_price):.2f}"
        ),

        close=Price.from_str(
            f"{float(close_price):.2f}"
        ),

        volume=Quantity.from_int(
            max(
                0,
                int(volume),
            )
        ),

        ts_event=ts_ns,
        ts_init=ts_ns,
    )


# ============================================================
# DATAFRAME → BARS
# ============================================================

def dataframe_to_bars(
    data: pd.DataFrame,
    symbol: str = DEFAULT_SYMBOL,
) -> list[Bar]:
    """
    Convert complete OHLCV DataFrame into Nautilus Bars.
    """

    df = validate_ohlcv(
        data
    )

    bar_type = create_bar_type(
        symbol
    )

    bars: list[Bar] = []

    for timestamp, row in df.iterrows():

        bar = create_bar(
            bar_type=bar_type,
            timestamp=timestamp,

            open_price=float(
                row["Open"]
            ),

            high_price=float(
                row["High"]
            ),

            low_price=float(
                row["Low"]
            ),

            close_price=float(
                row["Close"]
            ),

            volume=float(
                row["Volume"]
            ),
        )

        bars.append(
            bar
        )

    return bars


# ============================================================
# PUBLIC MARKET DATA CONVERTER
# ============================================================

def convert_market_data(
    data: pd.DataFrame,
    symbol: str = DEFAULT_SYMBOL,
) -> dict:
    """
    Public V19 market-data conversion API.
    """

    clean_symbol = normalize_symbol(
        symbol
    )

    bars = dataframe_to_bars(
        data=data,
        symbol=clean_symbol,
    )

    return {
        "status": "OK",

        "symbol": clean_symbol,

        "instrument_id": str(
            create_instrument_id(
                clean_symbol
            )
        ),

        "bar_type": str(
            bars[0].bar_type
        ) if bars else None,

        "bars": bars,

        "count": len(
            bars
        ),

        "first_bar": bars[0]
        if bars
        else None,

        "last_bar": bars[-1]
        if bars
        else None,
    }


# ============================================================
# SIMPLE TEST HELPER
# ============================================================

def validate_adapter_identity(
    symbol: str = DEFAULT_SYMBOL,
) -> dict:
    """
    Verify the exact InstrumentId and BarType identity.
    """

    instrument_id = create_instrument_id(
        symbol
    )

    bar_type = create_bar_type(
        symbol
    )

    return {
        "symbol": normalize_symbol(
            symbol
        ),

        "instrument_id": str(
            instrument_id
        ),

        "bar_type": str(
            bar_type
        ),

        "status": "OK",
    }