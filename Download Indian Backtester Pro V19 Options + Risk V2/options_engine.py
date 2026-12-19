"""
Indian Backtester Pro V19 - NIFTY Options Engine

Live NSE option-chain adapter + defined-risk Iron Condor selector.
Historical options backtesting requires real historical option-chain snapshots;
this module deliberately never fabricates option prices.
"""

from __future__ import annotations

import math
from datetime import date, datetime
from typing import Any, Dict, Optional

import pandas as pd

# NSE Circular 176/2025 revised NIFTY's market lot from 75 to 65.
# The revised lot applies to new contracts from the stated transition dates;
# as of the current V19 build this is the active NIFTY lot for the live scanner.
NIFTY_LOT_SIZE = 65
NIFTY_LOT_SIZE_SOURCE = "NSE Circular 176/2025 (03-Oct-2025)"
DEFAULT_SHORT_DELTA = 0.16
DEFAULT_WING_WIDTH = 200.0


def _num(value: Any, default: float = 0.0) -> float:
    try:
        x = float(value)
        return x if math.isfinite(x) else default
    except Exception:
        return default


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(float(x) / math.sqrt(2.0)))


def black_scholes_delta(
    spot: float,
    strike: float,
    time_years: float,
    volatility: float,
    option_type: str,
    risk_free_rate: float = 0.06,
) -> float:
    """European Black-Scholes delta used only when NSE does not supply delta."""
    s, k = _num(spot), _num(strike)
    t = max(_num(time_years), 1e-8)
    sigma = max(_num(volatility), 1e-6)
    r = _num(risk_free_rate)
    if s <= 0 or k <= 0:
        return 0.0
    d1 = (math.log(s / k) + (r + 0.5 * sigma * sigma) * t) / (sigma * math.sqrt(t))
    return _norm_cdf(d1) if str(option_type).upper() == "CE" else _norm_cdf(d1) - 1.0


def _days_to_years(expiry: Any, now: Optional[datetime] = None) -> float:
    now = now or datetime.now()
    try:
        exp = pd.Timestamp(expiry).to_pydatetime()
        return max((exp.date() - now.date()).days, 1) / 365.0
    except Exception:
        return 7.0 / 365.0


def _standardize_chain_rows(rows: list[dict], spot: float, expiry: Any) -> pd.DataFrame:
    records = []
    t = _days_to_years(expiry)
    for row in rows:
        strike = _num(row.get("strikePrice", row.get("strike")))
        if strike <= 0:
            continue
        ce = row.get("CE") or row.get("call") or {}
        pe = row.get("PE") or row.get("put") or {}

        def leg(side: str, d: dict) -> dict:
            iv = _num(d.get("impliedVolatility", d.get("iv")))
            iv_decimal = iv / 100.0 if iv > 1.5 else iv
            delta = d.get("delta")
            if delta is None:
                delta = black_scholes_delta(spot, strike, t, iv_decimal or 0.20, side)
            return {
                "strike": strike,
                "option_type": side,
                "ltp": _num(d.get("lastPrice", d.get("ltp"))),
                "bid": _num(d.get("bidprice", d.get("bid"))),
                "ask": _num(d.get("askPrice", d.get("ask"))),
                "iv": iv,
                "delta": _num(delta),
                "oi": _num(d.get("openInterest", d.get("oi"))),
                "volume": _num(d.get("totalTradedVolume", d.get("volume"))),
                "expiry": str(expiry),
            }
        records.extend([leg("CE", ce), leg("PE", pe)])

    df = pd.DataFrame(records)
    if df.empty:
        return df
    df["mid"] = df.apply(
        lambda r: ((r["bid"] + r["ask"]) / 2.0 if r["bid"] > 0 and r["ask"] > 0 else r["ltp"]),
        axis=1,
    )
    return df


def fetch_nse_option_chain(symbol: str = "NIFTY", timeout: int = 12) -> Dict[str, Any]:
    """Fetch live NIFTY option chain from NSE. Fail closed on incomplete data."""
    import requests

    symbol = str(symbol).strip().upper()
    if symbol != "NIFTY":
        raise ValueError("The V19 live option module currently supports NIFTY only.")

    url = "https://www.nseindia.com/api/option-chain-indices?symbol=NIFTY"
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/153.0 Safari/537.36",
        "Accept": "application/json,text/plain,*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.com/option-chain",
    })
    home = session.get("https://www.nseindia.com/", timeout=timeout)
    home.raise_for_status()
    response = session.get(url, timeout=timeout)
    response.raise_for_status()
    payload = response.json()

    records = payload.get("records", {})
    spot = _num(records.get("underlyingValue"))
    expiries = [str(x) for x in records.get("expiryDates", [])]
    raw_rows = records.get("data", [])
    if spot <= 0 or not expiries or not raw_rows:
        raise ValueError("NSE returned an incomplete NIFTY option chain.")

    frames = {}
    for expiry in expiries:
        rows = [r for r in raw_rows if str(r.get("expiryDate")) == expiry]
        frames[expiry] = _standardize_chain_rows(rows, spot, expiry)

    return {
        "status": "SUCCESS",
        "provider": "NSE",
        "symbol": "NIFTY",
        "spot": spot,
        "expiries": expiries,
        "chains": frames,
        "lot_size": NIFTY_LOT_SIZE,
        "lot_size_source": NIFTY_LOT_SIZE_SOURCE,
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
    }


def _select_nearest_delta(chain: pd.DataFrame, option_type: str, target_abs_delta: float, spot: float) -> Optional[pd.Series]:
    df = chain[chain["option_type"] == option_type].copy()
    if df.empty:
        return None
    if option_type == "CE":
        df = df[df["strike"] > spot]
        target = target_abs_delta
    else:
        df = df[df["strike"] < spot]
        target = -target_abs_delta
    # Short legs need executable quotes. Prefer a real bid; LTP-only rows are rejected later.
    df = df[(df["bid"] > 0) & ((df["ask"] >= df["bid"]) | (df["ask"] <= 0))]
    if df.empty:
        return None
    df["_distance"] = (df["delta"] - target).abs()
    return df.sort_values(["_distance", "strike"]).iloc[0]


def _nearest_strike(chain: pd.DataFrame, option_type: str, target: float) -> Optional[pd.Series]:
    df = chain[chain["option_type"] == option_type].copy()
    if df.empty:
        return None
    df = df[(df["bid"] > 0) | (df["ltp"] > 0)]
    if df.empty:
        return None
    df["_distance"] = (df["strike"] - target).abs()
    return df.sort_values(["_distance", "strike"]).iloc[0]


def _execution_price(row: pd.Series, action: str) -> float:
    # SELL -> bid; BUY -> ask. LTP fallback is allowed only if one side is absent.
    if action == "SELL":
        return _num(row.get("bid"))
    return _num(row.get("ask")) or _num(row.get("ltp"))


def _quote_is_executable(row: pd.Series, action: str) -> bool:
    px = _execution_price(row, action)
    if px <= 0:
        return False
    bid, ask = _num(row.get("bid")), _num(row.get("ask"))
    if bid > 0 and ask > 0 and ask < bid:
        return False
    return True


def build_iron_condor(
    chain: pd.DataFrame,
    spot: float,
    expiry: Any,
    capital: float = 100000.0,
    lot_size: int = NIFTY_LOT_SIZE,
    short_delta: float = DEFAULT_SHORT_DELTA,
    wing_width: float = DEFAULT_WING_WIDTH,
    max_risk_rupees: float = 2500.0,
    min_dte: int = 3,
    max_dte: int = 10,
) -> Dict[str, Any]:
    """Build one-lot defined-risk IC; return TRADE only when all checks pass."""
    spot, capital, wing_width = _num(spot), _num(capital), _num(wing_width)
    lot_size = int(lot_size)
    short_delta = float(short_delta)
    max_risk_rupees = _num(max_risk_rupees)

    if spot <= 0 or capital <= 0 or lot_size <= 0:
        return {"decision": "NO TRADE", "reason": "Invalid capital/spot/lot size."}
    if not 0.10 <= short_delta <= 0.30:
        return {"decision": "NO TRADE", "reason": "Short-leg delta must be 0.10–0.30."}
    if wing_width <= 0 or max_risk_rupees <= 0:
        return {"decision": "NO TRADE", "reason": "Invalid wing width or risk cap."}

    try:
        expiry_date = pd.Timestamp(expiry).date()
        dte = (expiry_date - date.today()).days
    except Exception:
        dte = 999
    if dte < min_dte or dte > max_dte:
        return {"decision": "NO TRADE", "reason": f"Expiry is outside the preferred {min_dte}-{max_dte} DTE window.", "dte": dte}
    if chain is None or chain.empty:
        return {"decision": "NO TRADE", "reason": "Option chain is empty."}

    required = {"strike", "option_type", "bid", "ask", "ltp", "delta"}
    missing = required.difference(chain.columns)
    if missing:
        return {"decision": "NO TRADE", "reason": f"Option chain missing columns: {', '.join(sorted(missing))}."}

    short_pe = _select_nearest_delta(chain, "PE", short_delta, spot)
    short_ce = _select_nearest_delta(chain, "CE", short_delta, spot)
    if short_pe is None or short_ce is None:
        return {"decision": "NO TRADE", "reason": "Could not find executable short strikes near the requested delta."}

    long_pe = _nearest_strike(chain, "PE", float(short_pe["strike"]) - wing_width)
    long_ce = _nearest_strike(chain, "CE", float(short_ce["strike"]) + wing_width)
    if long_pe is None or long_ce is None:
        return {"decision": "NO TRADE", "reason": "Could not find protective wings with usable quotes."}

    if not (long_pe["strike"] < short_pe["strike"] < short_ce["strike"] < long_ce["strike"]):
        return {"decision": "NO TRADE", "reason": "Strike ordering is invalid."}

    for row, action in ((short_pe, "SELL"), (short_ce, "SELL"), (long_pe, "BUY"), (long_ce, "BUY")):
        if not _quote_is_executable(row, action):
            return {"decision": "NO TRADE", "reason": "One or more selected legs has no executable quote."}

    credit_pe = _execution_price(short_pe, "SELL") - _execution_price(long_pe, "BUY")
    credit_ce = _execution_price(short_ce, "SELL") - _execution_price(long_ce, "BUY")
    net_credit = credit_pe + credit_ce
    if net_credit <= 0:
        return {"decision": "NO TRADE", "reason": "Net executable credit is not positive."}

    put_width = float(short_pe["strike"] - long_pe["strike"])
    call_width = float(long_ce["strike"] - short_ce["strike"])
    spread_width = max(put_width, call_width)
    if spread_width <= 0 or net_credit >= spread_width:
        return {"decision": "NO TRADE", "reason": "Executable quotes imply an invalid/arbitrage-like credit.", "net_credit": net_credit, "spread_width": spread_width}

    max_profit = net_credit * lot_size
    max_loss = (spread_width - net_credit) * lot_size
    risk_pct = max_loss / capital * 100.0
    if max_loss > max_risk_rupees:
        return {"decision": "NO TRADE", "reason": f"Maximum loss ₹{max_loss:,.0f} exceeds configured risk cap ₹{max_risk_rupees:,.0f}.", "max_loss": max_loss, "net_credit": net_credit, "risk_pct": risk_pct}
    if risk_pct > 2.5:
        return {"decision": "NO TRADE", "reason": "Maximum loss exceeds 2.5% of account capital.", "max_loss": max_loss, "risk_pct": risk_pct}

    return {
        "decision": "TRADE",
        "strategy": "NIFTY Iron Condor",
        "symbol": "NIFTY",
        "expiry": str(expiry),
        "dte": dte,
        "spot": spot,
        "lot_size": lot_size,
        "quantity": lot_size,
        "legs": [
            {"action": "BUY", "type": "PE", "strike": float(long_pe["strike"]), "price": _execution_price(long_pe, "BUY")},
            {"action": "SELL", "type": "PE", "strike": float(short_pe["strike"]), "price": _execution_price(short_pe, "SELL")},
            {"action": "SELL", "type": "CE", "strike": float(short_ce["strike"]), "price": _execution_price(short_ce, "SELL")},
            {"action": "BUY", "type": "CE", "strike": float(long_ce["strike"]), "price": _execution_price(long_ce, "BUY")},
        ],
        "short_put_delta": float(short_pe["delta"]),
        "short_call_delta": float(short_ce["delta"]),
        "wing_width": spread_width,
        "net_credit": net_credit,
        "max_profit": max_profit,
        "max_loss": max_loss,
        "risk_pct": risk_pct,
        "break_even_low": float(short_pe["strike"]) - net_credit,
        "break_even_high": float(short_ce["strike"]) + net_credit,
        "capital": capital,
        "risk_ok": True,
    }


def option_chain_table(chain: pd.DataFrame, spot: float) -> pd.DataFrame:
    if chain is None or chain.empty:
        return pd.DataFrame()
    out = chain.copy()
    out["distance"] = (out["strike"] - float(spot)).abs()
    cols = ["strike", "option_type", "bid", "ask", "ltp", "mid", "iv", "delta", "oi", "volume"]
    return out.sort_values(["strike", "option_type"])[cols].reset_index(drop=True)
