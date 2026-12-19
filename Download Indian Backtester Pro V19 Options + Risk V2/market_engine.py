import io
import pandas as pd
import numpy as np
import yfinance as yf


# ============================================================
# INDIAN BACKTESTER PRO V19
# MARKET DATA ENGINE
# ============================================================


STANDARD_COLUMNS = [
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
]


# ============================================================
# COLUMN NORMALIZER
# ============================================================

def _normalize_column_name(column):

    name = str(column).strip()

    name_lower = (
        name.lower()
        .replace("_", " ")
        .replace("-", " ")
    )

    mapping = {
        "open": "Open",
        "opening": "Open",

        "high": "High",
        "highest": "High",

        "low": "Low",
        "lowest": "Low",

        "close": "Close",
        "closing": "Close",

        "adj close": "Adj Close",
        "adjusted close": "Adj Close",

        "volume": "Volume",
        "vol": "Volume",

        "date": "Date",
        "datetime": "Datetime",
        "timestamp": "Datetime",
        "time": "Datetime",
    }

    return mapping.get(
        name_lower,
        name,
    )


# ============================================================
# FLATTEN MULTI-INDEX COLUMNS
# ============================================================

def _flatten_columns(df):

    df = df.copy()

    if isinstance(
        df.columns,
        pd.MultiIndex,
    ):

        flattened = []

        for column in df.columns:

            parts = [
                str(x)
                for x in column
                if str(x) != "nan"
            ]

            flattened.append(
                parts[0]
                if parts
                else ""
            )

        df.columns = flattened

    return df


# ============================================================
# NORMALIZE COLUMNS
# ============================================================

def _normalize_columns(df):

    df = _flatten_columns(df)

    renamed = {}

    for column in df.columns:

        renamed[column] = (
            _normalize_column_name(
                column
            )
        )

    return df.rename(
        columns=renamed
    )


# ============================================================
# FIND DATE COLUMN
# ============================================================

def _find_date_column(df):

    candidates = [
        "Datetime",
        "Date",
        "date",
        "datetime",
        "Timestamp",
        "timestamp",
    ]

    for column in candidates:

        if column in df.columns:
            return column

    return None


# ============================================================
# CREATE DATETIME INDEX
# ============================================================

def _set_datetime_index(df):

    df = df.copy()

    date_column = _find_date_column(df)

    if date_column is not None:

        parsed = pd.to_datetime(
            df[date_column],
            errors="coerce",
        )

        df[date_column] = parsed

        df = df.dropna(
            subset=[date_column]
        )

        df = df.set_index(
            date_column
        )

    else:

        if not isinstance(
            df.index,
            pd.DatetimeIndex,
        ):

            df.index = pd.to_datetime(
                df.index,
                errors="coerce",
            )

    return df


# ============================================================
# NUMERIC CONVERSION
# ============================================================

def _convert_numeric(df):

    df = df.copy()

    for column in [
        "Open",
        "High",
        "Low",
        "Close",
        "Volume",
    ]:

        if column in df.columns:

            df[column] = pd.to_numeric(
                df[column],
                errors="coerce",
            )

    return df


# ============================================================
# VOLUME HANDLER
# ============================================================

def _ensure_volume(df):

    df = df.copy()

    if "Volume" in df.columns:

        df["Volume"] = pd.to_numeric(
            df["Volume"],
            errors="coerce",
        )

        df.loc[
            df["Volume"] < 0,
            "Volume"
        ] = np.nan

        df["Volume"] = (
            df["Volume"]
            .fillna(0)
        )

    else:

        df["Volume"] = 0.0

    return df


# ============================================================
# OHLC VALIDATION
# ============================================================

def _validate_ohlc(df):

    required = [
        "Open",
        "High",
        "Low",
        "Close",
    ]

    missing = [
        column
        for column in required
        if column not in df.columns
    ]

    if missing:

        raise ValueError(
            "Missing required market columns: "
            + ", ".join(missing)
        )

    df = df.dropna(
        subset=required
    )

    if df.empty:

        raise ValueError(
            "No valid OHLC market data found."
        )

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
            "No valid positive OHLC prices found."
        )

    invalid_high = (
        df["High"]
        <
        df[
            [
                "Open",
                "Close",
            ]
        ].max(axis=1)
    )

    invalid_low = (
        df["Low"]
        >
        df[
            [
                "Open",
                "Close",
            ]
        ].min(axis=1)
    )

    df = df[
        ~(invalid_high | invalid_low)
    ]

    if df.empty:

        raise ValueError(
            "OHLC data failed price consistency validation."
        )

    return df


# ============================================================
# FINAL NORMALIZATION
# ============================================================

def normalize(df):

    if df is None:

        raise ValueError(
            "No market data supplied."
        )

    df = df.copy()

    if df.empty:

        raise ValueError(
            "Market data is empty."
        )

    df = _normalize_columns(
        df
    )

    df = _set_datetime_index(
        df
    )

    df = _convert_numeric(
        df
    )

    df = _ensure_volume(
        df
    )

    df = _validate_ohlc(
        df
    )

    if isinstance(
        df.index,
        pd.DatetimeIndex,
    ):

        df = df[
            ~df.index.isna()
        ]

    df = df.sort_index()

    if df.index.has_duplicates:

        df = df[
            ~df.index.duplicated(
                keep="last"
            )
        ]

    ordered = []

    for column in STANDARD_COLUMNS:

        if column in df.columns:

            ordered.append(
                column
            )

    remaining = [
        column
        for column in df.columns
        if column not in ordered
    ]

    df = df[
        ordered + remaining
    ]

    if len(df) == 0:

        raise ValueError(
            "Market data contains zero usable candles."
        )

    return df


# ============================================================
# CSV LOADER
# ============================================================

def load_csv(file):

    if file is None:

        raise ValueError(
            "No CSV file supplied."
        )

    try:

        if hasattr(
            file,
            "read",
        ):

            file.seek(0)

            raw = file.read()

            if isinstance(
                raw,
                bytes,
            ):

                df = pd.read_csv(
                    io.BytesIO(raw)
                )

            else:

                file.seek(0)

                df = pd.read_csv(
                    file
                )

        else:

            df = pd.read_csv(
                file
            )

    except Exception as exc:

        raise ValueError(
            f"Unable to read CSV: {exc}"
        )

    if df.empty:

        raise ValueError(
            "CSV file contains no rows."
        )

    return normalize(
        df
    )


# ============================================================
# YFINANCE DOWNLOAD
# ============================================================

def download(
    symbol,
    period,
):

    symbol = str(
        symbol
    ).strip()

    if not symbol:

        raise ValueError(
            "Stock symbol cannot be empty."
        )

    try:

        df = yf.download(
            symbol,
            period=period,
            progress=False,
            auto_adjust=False,
            threads=False,
        )

    except Exception as exc:

        raise ValueError(
            f"Yahoo Finance download failed: {exc}"
        )

    if df is None or df.empty:

        raise ValueError(
            f"No market data returned for {symbol}."
        )

    return normalize(
        df.reset_index()
    )


# ============================================================
# MARKET SUMMARY
# ============================================================

def market_summary(df):

    if df is None or df.empty:

        return {
            "candles": 0,
            "latest_close": None,
            "first_date": None,
            "last_date": None,
            "has_real_volume": False,
        }

    return {
        "candles": int(
            len(df)
        ),

        "latest_close": float(
            df["Close"].iloc[-1]
        ),

        "first_date":
            df.index[0],

        "last_date":
            df.index[-1],

        "has_real_volume": bool(
            (
                df["Volume"] > 0
            ).any()
        ),
    }