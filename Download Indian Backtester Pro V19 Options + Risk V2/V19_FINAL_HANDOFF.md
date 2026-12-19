# Indian Backtester Pro V19 — FINAL BUILD HANDOFF

## 1. PROJECT OBJECTIVE

Build a clean, integrated, reliable local trading/backtesting application for Indian markets.

Primary goal:

* Personal-use trading research and paper trading
* Minimal manual screen time because the user is employed
* Backtesting before real-money deployment
* AI-assisted strategy selection
* Hedged NIFTY option-selling support
* Paper trading
* Nautilus execution/integration
* Clean architecture that can be extended later

IMPORTANT:

This project should now move from iterative patching to FINAL BUILD mode.

Do NOT repeatedly create temporary versions or micro-patches.

Prefer complete module/block replacements and integrated implementation.

---

# 2. DEVELOPMENT APPROACH

OLD APPROACH:

code → run → bug → patch → run → bug → patch

This approach has become too slow.

NEW APPROACH:

1. Inspect the complete current V19 project.
2. Preserve already-working functionality.
3. Design the final architecture.
4. Implement complete modules.
5. Integrate all modules.
6. Perform final integrated validation.
7. Fix remaining integration issues.
8. Produce the final working build.

Testing is required for final validation, but testing should NOT become the main development loop.

Do not stop development after every small issue.

---

# 3. CURRENT V19 ARCHITECTURE

Current intended pipeline:

Market Data
↓
Indicators
↓
Strategy Engine
↓
Backtest Engine
↓
Strategy Battle
↓
AI Engine
↓
Virtual/Paper Trading
↓
Nautilus Execution

For options:

Market/Option Data
↓
Option Chain Analysis
↓
Market Regime
↓
Strategy Selection
↓
Hedged Option Strategy
↓
Risk Engine
↓
Backtest
↓
AI Ranking
↓
Paper Trading
↓
Future Live Execution

---

# 4. CURRENT CORE MODULES

Known V19 modules include:

* app.py
* market_engine.py
* indicators.py
* strategy_engine.py
* backtest.py
* ai_engine.py
* paper_engine.py
* nautilus_engine.py
* nautilus_strategy.py

There may be additional files in the uploaded project.

The uploaded ZIP is the source of truth for the current codebase.

Do NOT assume that this list represents every file.

---

# 5. KNOWN WORKING NAUTILUS CHECKPOINT

Nautilus integration has already been successfully demonstrated.

Known successful checkpoint:

* Instrument: RELIANCE.NS.NSE
* Approximately 499 candles/bars
* Capital: ₹100,000
* BUY + SELL execution
* Exactly 2 fills in test execution
* Nautilus strategy/import integration working
* `test_mode=False` execution had successfully produced BUY and SELL fills

This functionality should be PRESERVED.

Do not unnecessarily rebuild the working Nautilus foundation.

---

# 6. KNOWN STRATEGY BATTLE CHECKPOINT

Current Strategy Battle winner:

VWAP Strategy

Known issue from previous V19 state:

Strategy Battle winner was VWAP Strategy, but Nautilus handoff was still using EMA Crossover in one integration path.

FINAL BUILD REQUIREMENT:

The actual Strategy Battle winner must be passed dynamically into the Nautilus execution layer.

Do NOT hard-code EMA Crossover.

Do NOT hard-code VWAP either.

The selected/winning strategy should flow through the pipeline dynamically.

---

# 7. KNOWN APP/PERFORMANCE ISSUE

Previous V19 app had a market-data import/definition issue around:

`get_market_data`

This must be resolved cleanly in the final architecture.

Do not add a temporary duplicate function if the correct solution is to unify the market-data API.

Final application should have one authoritative market-data interface.

---

# 8. STREAMLIT PERFORMANCE REQUIREMENT

The Streamlit application should NOT unnecessarily recompute expensive operations on every rerun.

Use appropriate caching/session state for:

* Market data
* Indicators
* Backtest results
* Strategy Battle results
* AI results
* Nautilus results where appropriate

Nautilus execution result should be stored in session state so clicking/rerunning the UI does not unnecessarily erase or repeat previous execution.

Avoid unnecessary Streamlit rerun problems.

---

# 9. MARKET DATA ENGINE

Final market-data engine should support a clean interface for:

* Yahoo/online market data where available
* CSV/local data
* Historical OHLCV
* Validation
* Required-column checking
* Data normalization
* Caching

Previously a CSV failed because of missing:

`Volume`

Final implementation should handle invalid/missing data clearly.

Do not silently generate fake market data.

---

# 10. INDICATORS

Final indicator layer should be centralized.

Avoid duplicate indicator implementations across multiple files.

Potential indicators include:

* SMA
* EMA
* RSI
* MACD
* ATR
* VWAP
* Bollinger Bands
* Volume-related indicators

Only implement indicators actually needed by the strategies, while keeping the architecture extensible.

---

# 11. STRATEGY ENGINE

Strategy logic should be separated from UI.

Strategies should return standardized signals/results.

Initial strategy set can include:

* VWAP
* EMA Crossover
* RSI
* Momentum
* Breakout
* Mean Reversion

Exact existing implementations in the uploaded project should be inspected and preserved/improved where appropriate.

No strategy should be hard-coded into the dashboard.

---

# 12. BACKTEST ENGINE

Backtest engine should provide standardized results including, where possible:

* Total trades
* Winning trades
* Losing trades
* Win rate
* Net P&L
* Gross profit
* Gross loss
* Profit factor
* Maximum drawdown
* Average trade
* Average win
* Average loss
* Risk/reward
* Equity curve
* Trade list

The backtest must avoid look-ahead bias.

The strategy must only use information available at the time of the trade.

---

# 13. STRATEGY BATTLE

Strategy Battle should run multiple strategies on the same data and compare them using standardized metrics.

It should produce:

* Strategy name
* Total trades
* Win rate
* Net P&L
* Drawdown
* Profit factor
* Score
* Rank
* Winner

The winner should be passed dynamically to AI and Nautilus.

No disconnected duplicate result dictionaries.

---

# 14. AI ENGINE

AI should act as a decision/ranking layer, not blindly generate trades.

AI should be able to evaluate:

* Strategy performance
* Market regime
* Risk
* Drawdown
* Consistency
* Recent performance
* Backtest statistics

For options, AI should be able to produce:

TRADE / NO TRADE

rather than forcing a trade every time.

AI recommendations should always remain subject to risk controls.

---

# 15. PAPER TRADING

Paper trading must be separated from live execution.

It should track:

* Capital
* Position
* Entry
* Exit
* Quantity
* P&L
* Charges if supported
* Open trades
* Closed trades
* Trade history
* Equity
* Drawdown

Paper trading should not accidentally execute live orders.

---

# 16. OPTIONS TRADING MODULE

FINAL PRODUCT SHOULD SUPPORT HEDGED NIFTY OPTION SELLING.

Primary initial strategy:

IRON CONDOR

Defined-risk structure:

BUY OTM PUT
SELL OTM PUT
SELL OTM CALL
BUY OTM CALL

Example structure only:

BUY lower-strike PE
SELL higher-strike PE
SELL lower-strike CE
BUY higher-strike CE

Exact strikes must be selected dynamically.

Do NOT hard-code example strikes.

---

# 17. ₹1 LAKH OPTION-SELLING RISK MODEL

Initial target account size:

₹1,00,000

Initial deployment:

1 NIFTY lot only.

Initial risk philosophy:

* Defined risk only
* No naked option selling
* No averaging losers
* No revenge trading
* One active setup initially
* Preserve capital first

Target planned risk per trade:

Approximately ₹1,000–₹1,500 preferred.

Hard account-level risk controls should be configurable.

Suggested initial monthly drawdown stop:

Approximately ₹4,000–₹5,000.

These are starting risk parameters, not guaranteed outcomes.

---

# 18. OPTION STRIKE SELECTION

Preferred dynamic method:

Delta + IV + ATR + market regime.

Initial conceptual ranges:

Short Put:
~0.15–0.20 delta

Short Call:
~0.15–0.20 delta

Long wings:
approximately 150–250 points beyond the short strikes as an initial configurable range.

These values must NOT be blindly hard-coded.

The engine should select valid strikes based on the available option chain.

---

# 19. MARKET REGIME

Options strategy engine should classify the market approximately as:

* Strong Bullish
* Bullish
* Sideways
* Bearish
* Strong Bearish
* High Volatility / Avoid

The engine should have a:

NO TRADE

state.

A no-trade decision is a valid and desirable output.

---

# 20. OPTION ENTRY FILTERS

Avoid blindly entering every expiry.

Initial preferred evaluation:

Approximately 5–7 trading days before expiry.

Potential filters:

* IV
* ATR
* Trend
* Expected move
* Distance from short strikes
* Premium collected
* Risk/reward
* Major event risk

Major event filter should be supported.

Examples:

* RBI policy
* Union Budget
* Major elections
* Major central-bank events
* Extreme volatility

If conditions are unsuitable:

NO TRADE

---

# 21. IRON CONDOR RISK CALCULATION

For each candidate trade calculate:

* Total premium credit
* Maximum profit
* Maximum theoretical loss
* Break-even levels
* Margin/capital requirement if data is available
* Risk/reward
* Distance to short strikes
* Current NIFTY price
* Expected move
* Position size

Never show a trade without calculating its risk.

---

# 22. OPTIONS EXIT RULES

Configurable initial framework:

Profit target:
approximately 20–30% of maximum achievable credit/profit.

Stop loss:
based on premium expansion and/or short-strike risk.

Early exit should be possible.

Do not automatically hold every Iron Condor until expiry.

No averaging losing positions.

No forced expiry settlement strategy unless explicitly selected.

---

# 23. OPTIONS BACKTESTING

This is a major requirement.

The system should eventually support:

* Historical option-chain data
* Strike selection
* Entry simulation
* Premium credit
* Exit simulation
* SL
* Target
* Expiry
* P&L
* Drawdown
* Win rate
* Profit factor
* Worst trade
* Worst sequence
* Equity curve

IMPORTANT:

Do not fake option-chain backtesting using spot prices and pretend it is real options backtesting.

If historical option-chain data is unavailable, clearly identify the limitation and support paper/live-data mode separately.

---

# 24. RISK ENGINE

Create a centralized risk layer.

It should control:

* Maximum position size
* Maximum loss per trade
* Maximum daily loss
* Maximum weekly loss
* Maximum monthly loss
* Maximum open positions
* Maximum capital deployment
* Stop-loss
* Trade lockout

All strategies must pass through risk validation before paper/live execution.

---

# 25. FINAL DASHBOARD

Dashboard should be simple and practical.

Suggested sections:

1. Dashboard
2. Market Data
3. Indicators
4. Backtest
5. Strategy Battle
6. AI
7. Options
8. Paper Trading
9. Nautilus
10. Trade History
11. Risk Monitor
12. Settings

Avoid unnecessary UI complexity.

---

# 26. DASHBOARD PRIMARY OUTPUT

User should be able to see clearly:

MARKET:
NIFTY / selected symbol

REGIME:
Bullish / Bearish / Sideways / Avoid

STRATEGY:
Winning strategy

AI:
TRADE / NO TRADE

If trade:

Entry
Stop Loss
Target
Position Size
Risk
Expected Reward
Reason

For Iron Condor:

Expiry
Short PE
Long PE
Short CE
Long CE
Credit
Max Profit
Max Loss
Break-even
Risk %
Decision

---

# 27. STATE MANAGEMENT

Avoid multiple competing state files.

Use clear ownership.

Recommended concept:

Market Data → Market Engine

Strategy Results → Strategy/Backtest layer

Paper Position → Paper Engine

Risk → Risk Engine

UI/session state → Streamlit session state

Do not duplicate authoritative values in multiple modules.

---

# 28. ERROR HANDLING

Final software should fail gracefully.

Examples:

Missing data:
→ clear message

Invalid CSV:
→ identify missing columns

No option chain:
→ show NO DATA / NO TRADE

Insufficient capital:
→ reject trade

Invalid strike:
→ reject trade

Nautilus unavailable:
→ show clear error without crashing dashboard

Do not hide exceptions silently.

---

# 29. CODE QUALITY

Prefer:

* Small focused modules
* Clear interfaces
* No circular imports
* No duplicate engines
* No duplicated state authority
* No dead code where practical
* No hard-coded strategy winner
* No hard-coded market values
* No fake trading results

The UI should orchestrate modules rather than contain all trading logic.

---

# 30. FINAL ARCHITECTURE PRINCIPLE

The architecture should follow:

UI
↓
Application/Orchestration Layer
↓
Domain Engines
↓
Data/Execution Adapters

Specifically:

Streamlit UI
↓
Application Controller
↓
Market Engine
↓
Indicator Engine
↓
Strategy Engine
↓
Backtest Engine
↓
Battle Engine
↓
AI Engine
↓
Risk Engine
↓
Paper Engine
↓
Nautilus Adapter

Options should use:

Option Data
↓
Option Analysis
↓
Option Strategy Engine
↓
Risk Engine
↓
Backtest/Paper
↓
Execution

---

# 31. WHAT MUST NOT HAPPEN

Do NOT:

* Restart the project from V17
* Rebuild working Nautilus functionality unnecessarily
* Create endless V19.xx patch versions
* Ask for the same code repeatedly if it exists in the uploaded ZIP
* Make line-by-line micro patches when a complete module replacement is cleaner
* Hard-code VWAP as permanent winner
* Hard-code EMA as permanent winner
* Hard-code option strikes
* Use naked option selling
* Claim profitable results without actual backtesting
* Create fake option-chain data and present it as historical reality
* Force a trade when conditions are poor

---

# 32. USER WORKFLOW

User is employed and cannot spend large amounts of time watching the market.

Therefore the final product should prioritize:

* Low screen time
* Automated scanning
* Automated strategy comparison
* Clear trade/no-trade decision
* Defined risk
* Simple alerts/output
* Paper trading before live
* Minimal manual intervention

Ideal workflow:

Weekend:
Run analysis / prepare watchlist.

Weekday:
Open dashboard briefly.

System:
Scan → Analyze → Rank → Risk-check → Trade/No Trade.

User:
Only reviews final candidates.

---

# 33. FINAL DEVELOPMENT GOAL

The final V19 should become a usable personal trading research platform.

Primary priorities:

1. Reliability
2. Risk control
3. Correct calculations
4. Clean architecture
5. Automation
6. Low screen time
7. Extensibility

Profit is NOT guaranteed.

The system must help the user make disciplined decisions rather than encourage excessive trading.

---

# 34. FINAL BUILD RULE

Treat the uploaded V19 ZIP as the current source of truth.

First inspect the entire project.

Then make the required architecture decisions.

Then implement the final integrated build.

Avoid unnecessary intermediate versions.

When reporting progress, focus on completed modules and meaningful blockers rather than asking the user to repeatedly perform tiny tests.

FINAL OBJECTIVE:

INDIAN BACKTESTER PRO V19
= CLEAN + INTEGRATED + RISK CONTROLLED + BACKTESTABLE + AI ASSISTED + PAPER TRADING + NAUTILUS + HEDGED OPTIONS READY


## Latest Milestone — Options Risk Hardening (2026-09-14)
The V19 options module was hardened without changing the working core/Nautilus path.
- NIFTY lot reference is 65.
- Iron Condor legs require executable bid/ask-side quotes.
- Risk engine has preferred risk ₹1,500 and hard risk ₹2,500 per trade.
- UI cannot raise the hard cap above ₹2,500.
- >2.5% account risk and invalid quote structures are blocked.
- Next major module: market-regime filter, then AI options decision integration.
