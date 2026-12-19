from __future__ import annotations

from nautilus_trader.model.data import Bar, BarType
from nautilus_trader.model.enums import OrderSide
from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.trading.config import StrategyConfig
from nautilus_trader.trading.strategy import Strategy


# ============================================================
# INDIAN BACKTESTER PRO V19
# OPTIMIZED NAUTILUS STRATEGY
# ============================================================
#
# IMPORTANT PERFORMANCE DESIGN
#
# OLD FLOW:
#
# Every Nautilus bar
#       ↓
# append candle
#       ↓
# create pandas DataFrame
#       ↓
# apply_strategy()
#       ↓
# calculate indicators again
#
# This creates an O(N²)-style workload.
#
#
# NEW FLOW:
#
# V19 Market Data
#       ↓
# apply_strategy() ONCE
#       ↓
# Precomputed V19 Signals
#       ↓
# Nautilus bars
#       ↓
# Signal lookup
#       ↓
# BUY / SELL
#
# Therefore Nautilus does NOT recalculate the V19 strategy
# on every candle.
#
# ============================================================


# ============================================================
# STRATEGY CONFIG
# ============================================================

class NautilusStrategyConfig(
    StrategyConfig
):

    instrument_id: InstrumentId

    bar_type: BarType

    quantity: int = 1

    test_mode: bool = False

    strategy_name: str = "EMA Crossover"


# ============================================================
# STRATEGY
# ============================================================

class V19NautilusStrategy(
    Strategy
):

    def __init__(
        self,
        config: NautilusStrategyConfig,
    ):

        super().__init__(
            config
        )

        self.instrument_id = (
            config.instrument_id
        )

        self.bar_type = (
            config.bar_type
        )

        self.quantity = max(
            int(config.quantity),
            1,
        )

        self.test_mode = bool(
            config.test_mode
        )

        self.strategy_name = str(
            config.strategy_name
        )

        # ----------------------------------------------------
        # Runtime state
        # ----------------------------------------------------

        self.bars_processed = 0

        self.buy_submitted = False

        self.sell_submitted = False

        self.position_open = False

        # ----------------------------------------------------
        # Latest V19 signal
        # ----------------------------------------------------

        self.last_signal = 0

        self.last_exit_signal = 0

        self.last_signal_score = 0.0

        # ----------------------------------------------------
        # Runtime statistics
        # ----------------------------------------------------

        self.strategy_entries = 0

        self.strategy_exits = 0

        # ----------------------------------------------------
        # PRECOMPUTED V19 SIGNALS
        #
        # Filled by nautilus_backtest.py before engine.run()
        #
        # Format:
        #
        # {
        #     timestamp_ns:
        #     {
        #         "entry": 0/1,
        #         "exit": 0/1,
        #         "score": float,
        #     }
        # }
        # ----------------------------------------------------

        self.signal_map = {}

    # ========================================================
    # START
    # ========================================================

    def on_start(self):

        self.subscribe_bars(
            self.bar_type
        )

        self.log.info(
            f"V19 Optimized Nautilus Strategy started | "
            f"Instrument={self.instrument_id} | "
            f"Strategy={self.strategy_name} | "
            f"TestMode={self.test_mode} | "
            f"PrecomputedSignals={len(self.signal_map)}"
        )

    # ========================================================
    # BAR
    # ========================================================

    def on_bar(
        self,
        bar: Bar,
    ):

        self.bars_processed += 1

        # ====================================================
        # TEST MODE
        # ====================================================

        if self.test_mode:

            if (
                self.bars_processed == 1
                and not self.buy_submitted
                and not self.position_open
            ):

                self._submit_buy()

                return

            if (
                self.bars_processed == 2
                and self.buy_submitted
                and self.position_open
                and not self.sell_submitted
            ):

                self._submit_sell()

                return

            return

        # ====================================================
        # OPTIMIZED V19 STRATEGY MODE
        # ====================================================

        self._process_precomputed_signal(
            bar
        )

    # ========================================================
    # PROCESS PRECOMPUTED V19 SIGNAL
    # ========================================================

    def _process_precomputed_signal(
        self,
        bar: Bar,
    ):

        timestamp_ns = int(
            bar.ts_event
        )

        signal = self.signal_map.get(
            timestamp_ns
        )

        # ----------------------------------------------------
        # No signal for this timestamp
        # ----------------------------------------------------

        if signal is None:

            self.last_signal = 0

            self.last_exit_signal = 0

            self.last_signal_score = 0.0

            return

        # ----------------------------------------------------
        # Read V19 signal
        # ----------------------------------------------------

        try:

            entry_signal = int(
                signal.get(
                    "entry",
                    0,
                )
            )

            exit_signal = int(
                signal.get(
                    "exit",
                    0,
                )
            )

            signal_score = float(
                signal.get(
                    "score",
                    0.0,
                )
            )

        except Exception as error:

            self.log.error(
                f"V19 precomputed signal error: "
                f"{error}"
            )

            return

        # ----------------------------------------------------
        # Store latest state
        # ----------------------------------------------------

        self.last_signal = (
            entry_signal
        )

        self.last_exit_signal = (
            exit_signal
        )

        self.last_signal_score = (
            signal_score
        )

        # ====================================================
        # EXIT HAS PRIORITY
        # ====================================================

        if (
            exit_signal == 1
            and self.position_open
            and not self.sell_submitted
        ):

            self.log.info(
                f"V19 STRATEGY EXIT SIGNAL | "
                f"Strategy={self.strategy_name} | "
                f"Score={signal_score:.2f} | "
                f"Bar={self.bars_processed}"
            )

            self._submit_sell()

            self.strategy_exits += 1

            return

        # ====================================================
        # ENTRY
        # ====================================================

        if (
            entry_signal == 1
            and not self.position_open
            and not self.buy_submitted
        ):

            self.log.info(
                f"V19 STRATEGY ENTRY SIGNAL | "
                f"Strategy={self.strategy_name} | "
                f"Score={signal_score:.2f} | "
                f"Bar={self.bars_processed}"
            )

            self._submit_buy()

            self.strategy_entries += 1

            return

    # ========================================================
    # BUY
    # ========================================================

    def _submit_buy(self):

        instrument = (
            self.cache.instrument(
                self.instrument_id
            )
        )

        if instrument is None:

            self.log.error(
                "V19 Nautilus BUY failed: "
                "instrument not found."
            )

            return

        order = (
            self.order_factory.market(
                instrument_id=(
                    self.instrument_id
                ),

                order_side=(
                    OrderSide.BUY
                ),

                quantity=(
                    instrument.make_qty(
                        self.quantity
                    )
                ),
            )
        )

        self.submit_order(
            order
        )

        self.buy_submitted = True

        self.position_open = True

        self.sell_submitted = False

        self.log.info(
            f"V19 NAUTILUS BUY SUBMITTED | "
            f"{self.instrument_id} | "
            f"Qty={self.quantity}"
        )

        # ========================================================
    # SELL
    # ========================================================

    def _submit_sell(self):

        instrument = (
            self.cache.instrument(
                self.instrument_id
            )
        )

        if instrument is None:

            self.log.error(
                "V19 Nautilus SELL failed: "
                "instrument not found."
            )

            return

        if not self.position_open:

            return

        order = (
            self.order_factory.market(
                instrument_id=(
                    self.instrument_id
                ),

                order_side=(
                    OrderSide.SELL
                ),

                quantity=(
                    instrument.make_qty(
                        self.quantity
                    )
                ),
            )
        )

        self.submit_order(
            order
        )

        # IMPORTANT:
        # Do NOT mark position closed merely because
        # the SELL order was submitted.
        #
        # Nautilus must process the actual SELL fill first.
        # Position state is therefore kept OPEN until the
        # execution event confirms the fill.

        self.sell_submitted = True

        self.buy_submitted = False

        self.log.info(
            f"V19 NAUTILUS SELL SUBMITTED | "
            f"{self.instrument_id} | "
            f"Qty={self.quantity}"
        )    # ========================================================
    # SELL
    # ========================================================

    def _submit_sell(self):

        instrument = (
            self.cache.instrument(
                self.instrument_id
            )
        )

        if instrument is None:

            self.log.error(
                "V19 Nautilus SELL failed: "
                "instrument not found."
            )

            return

        if not self.position_open:

            return

        order = (
            self.order_factory.market(
                instrument_id=(
                    self.instrument_id
                ),

                order_side=(
                    OrderSide.SELL
                ),

                quantity=(
                    instrument.make_qty(
                        self.quantity
                    )
                ),
            )
        )

        self.submit_order(
            order
        )

        # IMPORTANT:
        # Do NOT mark position closed merely because
        # the SELL order was submitted.
        #
        # Nautilus must process the actual SELL fill first.
        # Position state is therefore kept OPEN until the
        # execution event confirms the fill.

        self.sell_submitted = True

        self.buy_submitted = False

        self.log.info(
            f"V19 NAUTILUS SELL SUBMITTED | "
            f"{self.instrument_id} | "
            f"Qty={self.quantity}"
        )

    # ========================================================
    # STOP
    # ========================================================

    def on_stop(self):

        try:

            if self.position_open:

                self.close_all_positions(
                    self.instrument_id
                )

        except Exception as error:

            self.log.error(
                f"V19 Nautilus stop error: "
                f"{error}"
            )

        self.log.info(
            f"V19 Nautilus Strategy stopped | "
            f"Bars={self.bars_processed} | "
            f"Entries={self.strategy_entries} | "
            f"Exits={self.strategy_exits}"
        )