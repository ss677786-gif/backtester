
"""
Historical NIFTY option backtest adapter.

Input format is intentionally explicit: one snapshot row per option contract
per timestamp. The engine will refuse to run when required fields are absent.
This prevents spot-only synthetic prices from being presented as real options
backtest results.
"""

from __future__ import annotations

import pandas as pd


REQUIRED_COLUMNS = {
    "timestamp", "expiry", "strike", "option_type", "bid", "ask"
}


def validate_option_snapshot(data: pd.DataFrame) -> pd.DataFrame:
    if not isinstance(data, pd.DataFrame):
        raise TypeError("Option snapshot data must be a pandas DataFrame.")

    missing = sorted(REQUIRED_COLUMNS - set(data.columns))
    if missing:
        raise ValueError(
            "Historical option backtest requires columns: "
            + ", ".join(missing)
        )

    df = data.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    df["expiry"] = pd.to_datetime(df["expiry"], errors="coerce")
    df["strike"] = pd.to_numeric(df["strike"], errors="coerce")
    df["bid"] = pd.to_numeric(df["bid"], errors="coerce")
    df["ask"] = pd.to_numeric(df["ask"], errors="coerce")
    df["option_type"] = df["option_type"].astype(str).str.upper()

    df = df.dropna(subset=["timestamp", "expiry", "strike", "bid", "ask"])
    df = df[df["option_type"].isin(["CE", "PE"])]
    df = df[df["strike"] > 0]
    df = df[df["bid"] >= 0]
    df = df[df["ask"] >= df["bid"]]
    return df.sort_values(["timestamp", "expiry", "strike", "option_type"])


def load_option_snapshot_csv(source) -> pd.DataFrame:
    df = pd.read_csv(source)
    return validate_option_snapshot(df)


def mark_iron_condor(
    entry_credit: float,
    current_credit: float,
    lot_size: int = 65,
) -> float:
    """PnL from an entered credit position before costs."""
    return (float(entry_credit) - float(current_credit)) * int(lot_size)


def run_option_backtest(
    snapshots: pd.DataFrame,
    entry_credit: float,
    exit_credits: pd.Series,
    lot_size: int = 65,
) -> pd.DataFrame:
    """
    Generic mark-to-market result from supplied historical option snapshots.

    Strike selection and entry/exit timestamps should be produced by a
    higher-level strategy simulator. No synthetic historical chain is created.
    """
    df = validate_option_snapshot(snapshots)
    credits = pd.Series(exit_credits, index=df.index if len(exit_credits) == len(df) else None)
    if len(credits) != len(df):
        raise ValueError("exit_credits length must match snapshot rows.")
    out = df.copy()
    out["Entry Credit"] = float(entry_credit)
    out["Exit Credit"] = credits.to_numpy()
    out["PnL"] = (
        out["Entry Credit"] - out["Exit Credit"]
    ) * int(lot_size)
    return out
