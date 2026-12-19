"""Centralized V19 risk controls for defined-risk option trades."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RiskLimits:
    starting_capital: float = 100000.0
    # Preferred risk is a warning threshold; hard risk is the absolute block.
    max_risk_per_trade: float = 1500.0
    hard_risk_per_trade: float = 2500.0
    max_daily_loss: float = 2000.0
    max_weekly_loss: float = 3000.0
    max_monthly_loss: float = 5000.0
    max_open_positions: int = 1


def validate_trade_risk(
    max_loss: float,
    capital: float,
    limits: RiskLimits,
    open_positions: int = 0,
) -> tuple[bool, str]:
    """Final hard gate before a paper/live execution candidate is accepted."""
    try:
        max_loss = float(max_loss)
        capital = float(capital)
        open_positions = int(open_positions)
    except Exception:
        return False, "Invalid risk-check inputs."

    if capital <= 0:
        return False, "Invalid trading capital."
    if max_loss <= 0:
        return False, "Trade has no positive defined-risk limit."
    if max_loss > float(limits.hard_risk_per_trade):
        return False, (
            f"Max loss ₹{max_loss:,.0f} exceeds hard trade cap "
            f"₹{limits.hard_risk_per_trade:,.0f}."
        )
    if max_loss / capital > 0.025:
        return False, "Trade risk exceeds 2.5% of account capital."
    if open_positions >= int(limits.max_open_positions):
        return False, "Maximum open-position limit reached."

    if max_loss > float(limits.max_risk_per_trade):
        return True, (
            f"Risk check passed, but risk is above the preferred "
            f"₹{limits.max_risk_per_trade:,.0f} level."
        )

    return True, "Risk check passed."


def risk_status(max_loss: float, capital: float, limits: RiskLimits) -> dict:
    """Return display-ready risk information without deciding execution."""
    max_loss = float(max_loss)
    capital = float(capital)
    risk_pct = (max_loss / capital * 100.0) if capital > 0 else 0.0
    return {
        "max_loss": max_loss,
        "risk_pct": risk_pct,
        "preferred_cap": float(limits.max_risk_per_trade),
        "hard_cap": float(limits.hard_risk_per_trade),
        "within_preferred": max_loss <= float(limits.max_risk_per_trade),
        "within_hard": max_loss <= float(limits.hard_risk_per_trade),
    }
