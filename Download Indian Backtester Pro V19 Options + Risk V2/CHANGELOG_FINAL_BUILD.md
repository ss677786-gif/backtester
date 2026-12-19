# V19 Final Build - Development Log

## Build 1 - Integrated Foundation

- Preserved the existing V19 market/indicator/strategy/backtest/AI/paper/Nautilus architecture.
- Preserved dynamic Strategy Battle -> Nautilus strategy handoff.
- Added centralized risk controls.
- Added live NIFTY option-chain adapter using NSE public option-chain data.
- Added defined-risk NIFTY Iron Condor selector.
- Added executable-side bid/ask pricing where available.
- Added delta-based short-strike selection with Black-Scholes fallback when delta is unavailable.
- Added maximum-loss / capital-risk validation.
- Added preferred 3-10 DTE filter.
- Added NIFTY Options dashboard tab.
- Added explicit NO DATA / NO TRADE behavior; no synthetic option prices.
- Added historical option-snapshot validation/backtest adapter.
- Updated requirements for TA, Nautilus and requests.
- Corrected handoff filename to `V19_FINAL_HANDOFF.md`.

## Important limitation

Real historical options backtesting requires real historical option-chain snapshots. The application does not fabricate option prices from spot OHLCV.

The current Options tab is therefore a live-chain scanner/paper-research component. A broker/data-provider historical option archive can be plugged into `options_backtest.py` without changing the core risk/strategy interface.


## Options Risk Hardening — 2026-09-14
- NIFTY lot reference aligned to 65 using NSE Circular 176/2025.
- Options selector now requires executable bid/ask-side quotes for selected legs and validates quote consistency.
- Risk engine now distinguishes preferred ₹1,500/trade from hard ₹2,500/trade; the hard cap cannot be raised from the UI.
- Options engine rejects invalid quote structures, missing required fields, >2.5% account risk, and non-executable legs.
- Dashboard shows the preferred/hard risk thresholds and NIFTY lot reference.
- No live broker order placement was added.
