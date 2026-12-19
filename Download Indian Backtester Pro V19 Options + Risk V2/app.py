import io
import pandas as pd
import streamlit as st
import plotly.graph_objects as go

from indicators import add_all_indicators
from backtest import run_backtest
from strategy_engine import STRATEGIES, apply_strategy, battle
from market_engine import download, load_csv, market_summary
from ai_engine import ai_decision
from paper_engine import Trade, default_wallet, buy, mark, sell
from nautilus_backtest import run_engine_test
from options_engine import (
    NIFTY_LOT_SIZE,
    NIFTY_LOT_SIZE_SOURCE,
    fetch_nse_option_chain,
    build_iron_condor,
    option_chain_table,
)
from risk_engine import RiskLimits, validate_trade_risk, risk_status
from regime_engine import classify_market_regime


# ============================================================
# V19 APP CONFIG
# ============================================================

st.set_page_config(
    page_title="Indian Backtester Pro V19",
    page_icon="🇮🇳",
    layout="wide",
)

st.title("Indian Backtester Pro V19")

st.caption(
    "Market Data → Indicators → Strategies → "
    "Backtest → Strategy Battle → AI → Virtual Trading → Nautilus"
)


# ============================================================
# SESSION STATE
# ============================================================

if "wallet" not in st.session_state:
    st.session_state.wallet = default_wallet(100000)

if "trade" not in st.session_state:
    st.session_state.trade = Trade()

if "nautilus_result" not in st.session_state:
    st.session_state.nautilus_result = None

if "nautilus_run_key" not in st.session_state:
    st.session_state.nautilus_run_key = None


# ============================================================
# CACHED MARKET DATA
# ============================================================

@st.cache_data(show_spinner=False)
def get_market_data(symbol, period):
    """
    Cached Yahoo Finance market-data loader.

    Same symbol + same period:
    download happens only once until cache is cleared.
    """

    return download(
        symbol,
        period,
    )


# ============================================================
# CACHED CSV DATA
# ============================================================

@st.cache_data(show_spinner=False)
def get_csv_market_data(csv_bytes):
    """
    Cached CSV loader.

    bytes are used instead of UploadedFile so Streamlit
    can reliably cache the uploaded dataset.
    """

    return load_csv(
        io.BytesIO(csv_bytes)
    )


# ============================================================
# CACHED INDICATORS
# ============================================================

@st.cache_data(show_spinner=False)
def get_indicator_data(raw_data):
    """
    Indicator calculation cache.
    """

    return add_all_indicators(
        raw_data.copy()
    )


# ============================================================
# CACHED MARKET SUMMARY
# ============================================================

@st.cache_data(show_spinner=False)
def get_market_summary(raw_data):
    return market_summary(
        raw_data
    )


# ============================================================
# CACHED STRATEGY BATTLE
# ============================================================

@st.cache_data(show_spinner=False)
def get_strategy_battle(
    data,
    capital,
    quantity,
    brokerage,
    stop_loss,
    target,
):
    """
    Strategy Battle is one of the most expensive V19
    calculations, so cache it.

    Same data + same settings = no repeated battle.
    """

    return battle(
        data,
        run_backtest,
        capital,
        quantity,
        brokerage,
        stop_loss,
        target,
    )


# ============================================================
# CACHED AI DECISION
# ============================================================

@st.cache_data(show_spinner=False)
def get_ai_decision(
    battle_df,
    latest_close,
    stop_loss,
    target,
):
    """
    Cache AI calculation.

    AI only recalculates when its actual inputs change.
    """

    return ai_decision(
        battle_df,
        latest_close,
        stop_loss_pct=stop_loss,
        target_pct=target,
    )


# ============================================================
# CACHED INDIVIDUAL BACKTEST
# ============================================================

@st.cache_data(show_spinner=False)
def get_market_regime(data):
    return classify_market_regime(data)


@st.cache_data(show_spinner=False)
def get_strategy_backtest(
    data,
    selected_strategy,
    quantity,
    capital,
    brokerage,
    stop_loss,
    target,
):
    """
    Cache selected strategy backtest.

    This prevents unnecessary reruns when Streamlit
    reruns for unrelated controls.
    """

    strategy_data = apply_strategy(
        data,
        selected_strategy,
    )

    strategy_data = (
        strategy_data
        .dropna()
        .copy()
    )

    return run_backtest(
        strategy_data,
        quantity=quantity,
        capital=capital,
        brokerage=brokerage,
        stop_loss=stop_loss,
        target_profit=target,
    )



# ============================================================
# CACHED NIFTY OPTION CHAIN
# ============================================================

@st.cache_data(ttl=60, show_spinner=False)
def get_nifty_option_chain():
    """
    Fetch live NIFTY option-chain data from NSE.
    A short TTL prevents repeated requests during Streamlit reruns.
    """
    return fetch_nse_option_chain("NIFTY")


# ============================================================
# CACHE CLEAR FUNCTION
# ============================================================

def clear_v19_caches():
    """
    Clear only V19 calculation caches.

    Nautilus result is intentionally NOT cleared here.
    It is cleared separately when a new Nautilus run starts.
    """

    get_market_data.clear()
    get_csv_market_data.clear()
    get_indicator_data.clear()
    get_market_summary.clear()
    get_strategy_battle.clear()
    get_ai_decision.clear()
    get_strategy_backtest.clear()


# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:

    st.header("⚙️ Settings")

    symbol = st.text_input(
        "Stock Symbol",
        value="RELIANCE.NS",
    )

    period = st.selectbox(
        "Period",
        [
            "6mo",
            "1y",
            "2y",
            "5y",
        ],
        index=2,
    )

    capital = st.number_input(
        "Starting Capital",
        min_value=1000.0,
        value=100000.0,
        step=1000.0,
    )

    quantity = st.number_input(
        "Quantity",
        min_value=1,
        value=1,
        step=1,
    )

    brokerage = st.number_input(
        "Brokerage",
        min_value=0.0,
        value=20.0,
        step=1.0,
    )

    stop_loss = st.slider(
        "Stop Loss %",
        min_value=0.5,
        max_value=20.0,
        value=2.0,
        step=0.5,
    )

    target = st.slider(
        "Target Profit %",
        min_value=1.0,
        max_value=50.0,
        value=5.0,
        step=0.5,
    )

    csv_file = st.file_uploader(
        "Or upload CSV",
        type=["csv"],
    )

    refresh = st.button(
        "🔄 Load / Refresh Market Data",
        use_container_width=True,
    )


# ============================================================
# MANUAL REFRESH
# ============================================================

if refresh:

    clear_v19_caches()

    # A manual market-data refresh means the previous
    # Nautilus result no longer represents the current
    # selected dataset/settings.

    st.session_state.nautilus_result = None
    st.session_state.nautilus_run_key = None

    st.rerun()


# ============================================================
# LOAD MARKET DATA
# ============================================================

try:

    if csv_file is not None:

        csv_bytes = csv_file.getvalue()

        raw_data = get_csv_market_data(
            csv_bytes
        )

        data_source = "CSV Upload"

    else:

        raw_data = get_market_data(
            symbol,
            period,
        )

        data_source = (
            f"Yahoo Finance • {symbol}"
        )

except Exception as error:

    st.error(
        f"❌ Market data error: {error}"
    )

    st.stop()


# ============================================================
# INDICATORS
# ============================================================

try:

    data = get_indicator_data(
        raw_data
    )

except Exception as error:

    st.error(
        f"❌ Indicator calculation error: {error}"
    )

    st.stop()


if data.empty:

    st.error(
        "❌ No usable market candles available."
    )

    st.stop()


# ============================================================
# MARKET SUMMARY
# ============================================================

try:

    summary = get_market_summary(
        raw_data
    )

except Exception:

    summary = None


latest_close = float(
    data["Close"].iloc[-1]
)


st.success(
    f"Loaded {len(data):,} candles | "
    f"Latest close: ₹{latest_close:,.2f}"
)

st.caption(
    f"Data Source: {data_source}"
)


# ============================================================
# MARKET INFORMATION
# ============================================================

m1, m2, m3, m4 = st.columns(4)

m1.metric(
    "Candles",
    f"{len(data):,}",
)

m2.metric(
    "Latest Price",
    f"₹{latest_close:,.2f}",
)

m3.metric(
    "First Candle",
    str(data.index[0])[:19],
)

m4.metric(
    "Last Candle",
    str(data.index[-1])[:19],
)


# ============================================================
# STRATEGY BATTLE
# ============================================================

try:

    battle_df = get_strategy_battle(
        data,
        capital,
        quantity,
        brokerage,
        stop_loss,
        target,
    )

except Exception as error:

    st.error(
        f"❌ Strategy Battle error: {error}"
    )

    st.stop()


if battle_df.empty:

    st.error(
        "❌ Strategy Battle returned no results."
    )

    st.stop()


# ============================================================
# BEST STRATEGY
# ============================================================

best = battle_df.iloc[0]

best_strategy = str(
    best.get(
        "Strategy",
        "None",
    )
)

best_score = float(
    best.get(
        "Score",
        0,
    )
)


# ============================================================
# AI DECISION
# ============================================================

try:

    ai = get_ai_decision(
        battle_df,
        latest_close,
        stop_loss,
        target,
    )

except Exception as error:

    ai = {
        "decision": "WAIT",
        "strategy": best_strategy,
        "confidence": 0.0,
        "entry": latest_close,
        "stop_loss": latest_close * (
            1 - stop_loss / 100
        ),
        "target": latest_close * (
            1 + target / 100
        ),
    }

    st.warning(
        f"AI engine fallback active: {error}"
    )


# ============================================================
# NORMALIZE AI VALUES
# ============================================================

ai_decision_value = ai.get(
    "decision",
    "WAIT",
)

ai_strategy = str(
    ai.get(
        "strategy",
        best_strategy,
    )
)

ai_confidence = float(
    ai.get(
        "confidence",
        0,
    )
)

ai_entry = float(
    ai.get(
        "entry",
        latest_close,
    )
)

ai_stop = float(
    ai.get(
        "stop_loss",
        latest_close * (
            1 - stop_loss / 100
        ),
    )
)

ai_target = float(
    ai.get(
        "target",
        latest_close * (
            1 + target / 100
        ),
    )
)


# ============================================================
# PRICE CHART
# ============================================================

st.subheader(
    "📈 Market Chart"
)

fig = go.Figure()

fig.add_trace(
    go.Candlestick(
        x=data.index,
        open=data["Open"],
        high=data["High"],
        low=data["Low"],
        close=data["Close"],
        name="Price",
    )
)

if "EMA Fast" in data.columns:

    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["EMA Fast"],
            name="EMA Fast",
            mode="lines",
        )
    )

if "EMA Slow" in data.columns:

    fig.add_trace(
        go.Scatter(
            x=data.index,
            y=data["EMA Slow"],
            name="EMA Slow",
            mode="lines",
        )
    )

fig.update_layout(
    height=500,
    xaxis_rangeslider_visible=False,
    margin=dict(
        l=10,
        r=10,
        t=30,
        b=10,
    ),
)

st.plotly_chart(
    fig,
    use_container_width=True,
)


# ============================================================
# TABS
# ============================================================

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        "📊 Backtest",
        "🏆 Strategy Battle",
        "🤖 AI Decision",
        "💰 Virtual Trading",
        "🛡️ NIFTY Options",
        "⚓ Nautilus Trader",
    ]
)


# ============================================================
# TAB 1 — BACKTEST
# ============================================================

with tab1:

    st.subheader(
        "📊 Strategy Backtest"
    )

    selected_strategy = st.selectbox(
        "Strategy",
        STRATEGIES,
        key="backtest_strategy",
    )

    try:

        trades = get_strategy_backtest(
            data,
            selected_strategy,
            quantity,
            capital,
            brokerage,
            stop_loss,
            target,
        )

    except Exception as error:

        st.error(
            f"❌ Backtest error: {error}"
        )

        trades = pd.DataFrame()


    if trades.empty:

        st.warning(
            "No completed trades for this strategy."
        )

    else:

        total_trades = len(
            trades
        )

        net_profit = float(
            trades["Net Profit"].sum()
        )

        win_rate = float(
            (
                trades["Net Profit"] > 0
            ).mean() * 100
        )

        max_drawdown = 0.0

        if "Drawdown %" in trades.columns:

            max_drawdown = abs(
                float(
                    trades[
                        "Drawdown %"
                    ].min()
                )
            )

        gross_profit = float(
            trades.loc[
                trades["Net Profit"] > 0,
                "Net Profit",
            ].sum()
        )

        gross_loss = abs(
            float(
                trades.loc[
                    trades["Net Profit"] < 0,
                    "Net Profit",
                ].sum()
            )
        )

        if gross_loss > 0:

            profit_factor = (
                gross_profit
                /
                gross_loss
            )

        else:

            profit_factor = (
                float("inf")
                if gross_profit > 0
                else 0.0
            )

        expectancy = (
            net_profit
            /
            max(
                total_trades,
                1,
            )
        )

        c1, c2, c3, c4 = st.columns(4)

        c1.metric(
            "Trades",
            total_trades,
        )

        c2.metric(
            "Net Profit",
            f"₹{net_profit:,.2f}",
        )

        c3.metric(
            "Win Rate",
            f"{win_rate:.1f}%",
        )

        c4.metric(
            "Max DD",
            f"{max_drawdown:.2f}%",
        )

        c5, c6 = st.columns(2)

        c5.metric(
            "Profit Factor",
            (
                "∞"
                if profit_factor == float("inf")
                else f"{profit_factor:.2f}"
            ),
        )

        c6.metric(
            "Expectancy / Trade",
            f"₹{expectancy:,.2f}",
        )

        st.divider()

        st.subheader(
            "Trade Journal"
        )

        st.dataframe(
            trades,
            use_container_width=True,
            hide_index=True,
        )


# ============================================================
# TAB 2 — STRATEGY BATTLE
# ============================================================

with tab2:

    st.subheader(
        "🏆 Strategy Battle"
    )

    st.dataframe(
        battle_df,
        use_container_width=True,
        hide_index=True,
    )

    st.success(
        f"🏆 Current Winner: "
        f"{best_strategy} "
        f"| Score: {best_score:.2f}"
    )

    b1, b2, b3, b4 = st.columns(4)

    b1.metric(
        "Winner",
        best_strategy,
    )

    b2.metric(
        "Score",
        f"{best_score:.2f}",
    )

    b3.metric(
        "Winner Trades",
        int(
            best.get(
                "Trades",
                0,
            )
        ),
    )

    b4.metric(
        "Winner Profit",
        f"₹{float(best.get('Net Profit', 0)):,.2f}",
    )


# ============================================================
# TAB 3 — AI DECISION
# ============================================================

with tab3:

    st.subheader(
        "🤖 AI Strategy Decision"
    )

    a1, a2, a3 = st.columns(3)

    a1.metric(
        "Decision",
        str(ai_decision_value),
    )

    a2.metric(
        "Strategy",
        ai_strategy,
    )

    a3.metric(
        "Confidence",
        f"{ai_confidence:.1f}%",
    )

    st.divider()

    p1, p2, p3 = st.columns(3)

    p1.metric(
        "Entry",
        f"₹{ai_entry:,.2f}",
    )

    p2.metric(
        "Stop Loss",
        f"₹{ai_stop:,.2f}",
    )

    p3.metric(
        "Target",
        f"₹{ai_target:,.2f}",
    )

    st.info(
        "V19 AI currently uses the Strategy Battle "
        "results as its decision foundation. "
        "The advanced AI Optimizer/Learning layer "
        "will be connected as the next major module."
    )


# ============================================================
# TAB 4 — VIRTUAL TRADING
# ============================================================

with tab4:

    st.subheader(
        "💰 Virtual Trading"
    )

    current_price = latest_close

    wallet = st.session_state.wallet
    trade = st.session_state.trade


    # --------------------------------------------------------
    # MARK OPEN POSITION
    # --------------------------------------------------------

    if trade.status == "OPEN":

        try:

            mark(
                wallet,
                trade,
                current_price,
            )

        except Exception as error:

            st.warning(
                f"Position marking error: {error}"
            )


    # --------------------------------------------------------
    # WALLET METRICS
    # --------------------------------------------------------

    w1, w2, w3, w4 = st.columns(4)

    w1.metric(
        "Cash",
        f"₹{wallet['cash']:,.2f}",
    )

    w2.metric(
        "Portfolio",
        f"₹{wallet['portfolio_value']:,.2f}",
    )

    w3.metric(
        "Realized P&L",
        f"₹{wallet['realized_pnl']:,.2f}",
    )

    w4.metric(
        "Unrealized P&L",
        f"₹{wallet['unrealized_pnl']:,.2f}",
    )


    st.divider()

    st.write(
        f"**Position:** {trade.status} "
        f"| **Current Price:** ₹{current_price:,.2f}"
    )


    if trade.status == "OPEN":

        st.write(
            f"Entry: ₹{trade.entry_price:,.2f} "
            f"| Quantity: {trade.quantity} "
            f"| Stop: ₹{trade.stop_loss:,.2f} "
            f"| Target: ₹{trade.target:,.2f}"
        )


    # --------------------------------------------------------
    # CONTROLS
    # --------------------------------------------------------

    v1, v2, v3 = st.columns(3)


    # ========================================================
    # BUY
    # ========================================================

    if v1.button(
        "🟢 AI BUY",
        disabled=trade.status == "OPEN",
        use_container_width=True,
    ):

        buy_quantity = int(
            quantity
        )

        try:

            ok, new_trade, new_wallet, message = buy(
                wallet,
                trade,
                ai_entry,
                buy_quantity,
                ai_stop,
                ai_target,
                ai_strategy,
                str(data.index[-1]),
            )

            st.session_state.trade = (
                new_trade
            )

            st.session_state.wallet = (
                new_wallet
            )

            if ok:

                st.success(
                    message
                )

            else:

                st.error(
                    message
                )

            st.rerun()

        except Exception as error:

            st.error(
                f"BUY error: {error}"
            )


    # ========================================================
    # AUTO EXIT
    # ========================================================

    if v2.button(
        "🔴 AUTO EXIT CHECK",
        disabled=trade.status != "OPEN",
        use_container_width=True,
    ):

        reason = None

        if current_price >= trade.target:

            reason = "Target"

        elif current_price <= trade.stop_loss:

            reason = "Stop Loss"


        if reason is None:

            st.info(
                "No Target/Stop Loss hit at current candle."
            )

        else:

            try:

                ok, new_trade, new_wallet, message = sell(
                    wallet,
                    trade,
                    current_price,
                    reason,
                )

                st.session_state.trade = (
                    new_trade
                )

                st.session_state.wallet = (
                    new_wallet
                )

                if ok:

                    st.success(
                        message
                    )

                else:

                    st.error(
                        message
                    )

                st.rerun()

            except Exception as error:

                st.error(
                    f"SELL error: {error}"
                )


    # ========================================================
    # RESET
    # ========================================================

    if v3.button(
        "♻️ Reset Wallet",
        use_container_width=True,
    ):

        st.session_state.wallet = (
            default_wallet(
                capital
            )
        )

        st.session_state.trade = (
            Trade()
        )

        st.success(
            "Virtual wallet reset."
        )

        st.rerun()


    # ========================================================
    # TRADE HISTORY
    # ========================================================

    history = wallet.get(
        "trade_history",
        [],
    )

    if history:

        st.divider()

        st.subheader(
            "📒 Trade History"
        )

        st.dataframe(
            pd.DataFrame(history),
            use_container_width=True,
            hide_index=True,
        )



# ============================================================
# TAB 5 — NIFTY HEDGED OPTIONS
# ============================================================

with tab5:

    st.subheader("🛡️ NIFTY Hedged Option Selling")

    st.caption(
        "Defined-risk Iron Condor scanner for a ₹1 lakh account. "
        "This module never invents an option chain."
    )

    opt_capital = st.number_input(
        "Options Trading Capital",
        min_value=10000.0,
        value=float(capital),
        step=5000.0,
        key="opt_capital",
    )

    r1, r2, r3, r4 = st.columns(4)
    opt_short_delta = r1.slider(
        "Short-leg Delta",
        min_value=0.10,
        max_value=0.30,
        value=0.16,
        step=0.01,
        key="opt_delta",
    )
    opt_wing_width = r2.selectbox(
        "Wing Width",
        [50.0, 100.0, 150.0, 200.0, 250.0],
        index=3,
        key="opt_wing",
    )
    opt_risk_cap = r3.number_input(
        "Max Loss / Trade",
        min_value=500.0,
        max_value=5000.0,
        value=2500.0,
        step=250.0,
        key="opt_risk_cap",
    )
    r4.metric(
        "NIFTY Lot Size",
        NIFTY_LOT_SIZE,
        help=f"Current V19 reference: {NIFTY_LOT_SIZE_SOURCE}",
    )
    opt_lot = NIFTY_LOT_SIZE

    # Conservative market-regime gate. The option scanner can find a
    # technically valid IC, but the regime gate may still block it.
    regime = get_market_regime(data)
    st.divider()
    st.subheader("📐 Market Regime Filter")
    rg1, rg2, rg3, rg4 = st.columns(4)
    rg1.metric("Regime", regime.get("regime", "UNKNOWN"))
    rg2.metric("ATR %", f"{regime.get('atr_pct', 0):.2f}%")
    rg3.metric("EMA Gap %", f"{regime.get('ema_gap_pct', 0):.2f}%")
    rg4.metric("20-Bar Move", f"{regime.get('recent_return_pct', 0):.2f}%")
    if regime.get("ic_allowed"):
        st.success("✅ Regime filter: Iron Condor candidate allowed.")
    else:
        st.warning("🚫 Regime filter: Iron Condor blocked — " + str(regime.get("reason", "Conditions unsuitable.")))

    if st.button(
        "🔎 Scan NIFTY Option Chain",
        use_container_width=True,
        key="scan_nifty_options",
    ):
        try:
            get_nifty_option_chain.clear()
            option_payload = get_nifty_option_chain()
            st.session_state.nifty_option_payload = option_payload
            st.success(
                f"NIFTY option chain loaded | Spot ₹{option_payload['spot']:,.2f}"
            )
        except Exception as error:
            st.session_state.nifty_option_payload = None
            st.error(
                "NSE option-chain fetch failed. "
                "No synthetic data was created. "
                f"Reason: {error}"
            )

    option_payload = st.session_state.get(
        "nifty_option_payload"
    )

    if option_payload:

        expiries = option_payload.get("expiries", [])
        selected_expiry = st.selectbox(
            "Expiry",
            expiries,
            key="nifty_option_expiry",
        )

        chain = option_payload.get("chains", {}).get(
            str(selected_expiry),
            pd.DataFrame(),
        )

        spot = float(option_payload.get("spot", 0.0))

        try:
            condor = build_iron_condor(
                chain=chain,
                spot=spot,
                expiry=selected_expiry,
                capital=opt_capital,
                lot_size=int(opt_lot),
                short_delta=opt_short_delta,
                wing_width=float(opt_wing_width),
                max_risk_rupees=opt_risk_cap,
            )
        except Exception as error:
            condor = {
                "decision": "NO TRADE",
                "reason": f"Strategy calculation error: {error}",
            }

        # Regime is a hard gate for this conservative IC workflow.
        if condor.get("decision") == "TRADE" and not regime.get("ic_allowed", False):
            condor["decision"] = "NO TRADE"
            condor["reason"] = "Market regime filter blocked the Iron Condor. " + str(regime.get("reason", "Conditions unsuitable."))

        st.divider()
        st.subheader("AI/Risk Decision")

        if condor.get("decision") == "TRADE":
            limits = RiskLimits(
                starting_capital=opt_capital,
                max_risk_per_trade=min(1500.0, opt_risk_cap),
                hard_risk_per_trade=min(2500.0, opt_risk_cap),
            )
            ok, risk_message = validate_trade_risk(
                condor["max_loss"],
                opt_capital,
                limits,
                open_positions=0,
            )

            if not ok:
                condor["decision"] = "NO TRADE"
                condor["reason"] = risk_message
            else:
                condor["risk_message"] = risk_message

        decision = condor.get("decision", "NO TRADE")

        d1, d2, d3, d4 = st.columns(4)
        d1.metric("Decision", decision)
        d2.metric(
            "NIFTY Spot",
            f"₹{spot:,.2f}",
        )
        d3.metric(
            "Net Credit",
            f"₹{condor.get('net_credit', 0):,.2f}",
        )
        d4.metric(
            "Max Loss",
            f"₹{condor.get('max_loss', 0):,.0f}",
        )

        if decision == "TRADE":

            if condor.get("risk_message", "").startswith("Risk check passed, but"):
                st.warning("⚠️ " + condor["risk_message"])
            else:
                st.success(
                    "✅ Defined-risk Iron Condor candidate passed the hard risk check."
                )

            st.caption(
                f"Preferred risk ≤ ₹{min(1500.0, opt_risk_cap):,.0f} | "
                f"Hard risk ≤ ₹{min(2500.0, opt_risk_cap):,.0f} | "
                f"NIFTY lot: {NIFTY_LOT_SIZE}"
            )

            legs_df = pd.DataFrame(condor["legs"])
            st.dataframe(
                legs_df,
                use_container_width=True,
                hide_index=True,
            )

            c1, c2, c3, c4 = st.columns(4)
            c1.metric(
                "Max Profit",
                f"₹{condor['max_profit']:,.0f}",
            )
            c2.metric(
                "Risk %",
                f"{condor['risk_pct']:.2f}%",
            )
            c3.metric(
                "Lower Break-even",
                f"{condor['break_even_low']:,.0f}",
            )
            c4.metric(
                "Upper Break-even",
                f"{condor['break_even_high']:,.0f}",
            )

            st.info(
                "This is a scanner/research decision only. "
                "It does not place a live order."
            )

        else:
            st.warning(
                "🚫 NO TRADE — "
                + str(condor.get("reason", "Conditions not suitable."))
            )

        st.divider()
        st.subheader("NIFTY Option Chain")

        table = option_chain_table(chain, spot)

        if not table.empty:
            st.dataframe(
                table,
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No option-chain rows available for this expiry.")

        st.caption(
            "Historical option backtesting requires real historical option-chain "
            "snapshots. Spot prices are never substituted for option prices."
        )

    else:
        st.info(
            "Click 'Scan NIFTY Option Chain' to load live NSE data. "
            "Until real chain data is available, the system stays in NO DATA/NO TRADE mode."
        )


# ============================================================
# TAB 5 — NAUTILUS TRADER ENGINE
# ============================================================

with tab6:

    st.subheader(
        "⚓ Nautilus Trader Engine"
    )

    st.info(
        "V19 Nautilus execution integration. "
        "Nautilus executes the current V19 Strategy Battle winner "
        "using the same V19 strategy signals."
    )


    # ========================================================
    # CURRENT STRATEGY BATTLE WINNER
    # ========================================================

    st.success(
        f"🏆 V19 Strategy Battle Winner: "
        f"{best_strategy} "
        f"| Score: {best_score:.2f}"
    )

    st.write(
        f"**Instrument:** {symbol}.NSE"
    )

    st.write(
        f"**Input Candles:** {len(data):,}"
    )

    st.write(
        f"**Starting Capital:** ₹{capital:,.2f}"
    )

    st.write(
        f"**Quantity:** {int(quantity)}"
    )

    st.write(
        f"**Execution Strategy:** {best_strategy}"
    )


    # ========================================================
    # V19 ONLY MODE
    # ========================================================

    st.info(
        f"V19 Strategy Mode: Nautilus will use the "
        f"Strategy Battle winner **{best_strategy}** "
        f"and process its V19 strategy signals."
    )


    # ========================================================
    # NAUTILUS RUN KEY
    # ========================================================

    current_nautilus_key = (
        str(symbol),
        str(period),
        str(best_strategy),
        float(capital),
        int(quantity),
        len(data),
        str(data.index[-1]),
    )


    # ========================================================
    # RUN NAUTILUS
    # ========================================================

    if st.button(
        "⚓ Run Nautilus Engine",
        use_container_width=True,
        key="run_nautilus_engine",
    ):

        # ----------------------------------------------------
        # Clear previous result BEFORE a new execution.
        # ----------------------------------------------------

        st.session_state.nautilus_result = None

        st.session_state.nautilus_run_key = (
            current_nautilus_key
        )

        with st.spinner(
            "Running Nautilus V19 Strategy Engine..."
        ):

            try:

                nautilus_result = (
                    run_engine_test(
                        data=raw_data,

                        symbol=symbol,

                        capital=capital,

                        quantity=int(
                            quantity
                        ),

                        # ------------------------------------
                        # V19 ONLY
                        # ------------------------------------

                        test_mode=False,

                        # ------------------------------------
                        # CRITICAL:
                        # Strategy Battle winner
                        # ------------------------------------

                        strategy_name=best_strategy,
                    )
                )

            except Exception as error:

                nautilus_result = {
                    "status": "ERROR",
                    "error": str(error),
                }


        # ----------------------------------------------------
        # PERSIST RESULT
        # ----------------------------------------------------

        st.session_state.nautilus_result = (
            nautilus_result
        )

        # ----------------------------------------------------
        # IMPORTANT:
        #
        # Rerun so the saved result is rendered through
        # the normal Tab-5 display block.
        # ----------------------------------------------------

        st.rerun()


    # ========================================================
    # LOAD SAVED NAUTILUS RESULT
    # ========================================================

    nautilus_result = (
        st.session_state.nautilus_result
    )


    # ========================================================
    # RESULT DISPLAY
    # ========================================================

    if nautilus_result is not None:

        result_status = nautilus_result.get(
            "status",
            "UNKNOWN",
        )

        # ====================================================
        # SUCCESS
        # ====================================================

        if result_status == "SUCCESS":

            st.success(
                "✅ Nautilus V19 Strategy Engine SUCCESS"
            )

            # =================================================
            # BASIC METRICS
            # =================================================

            n1, n2, n3, n4 = st.columns(4)

            n1.metric(
                "Status",
                nautilus_result.get(
                    "status",
                    "UNKNOWN",
                ),
            )

            n2.metric(
                "Instrument",
                nautilus_result.get(
                    "instrument",
                    "N/A",
                ),
            )

            n3.metric(
                "Nautilus Bars",
                nautilus_result.get(
                    "nautilus_bars",
                    0,
                ),
            )

            n4.metric(
                "Quantity",
                nautilus_result.get(
                    "quantity",
                    0,
                ),
            )

            # =================================================
            # STRATEGY EXECUTION
            # =================================================

            st.divider()

            st.subheader(
                "🧠 Strategy Execution"
            )

            s1, s2, s3, s4 = st.columns(4)

            s1.metric(
                "Strategy",
                nautilus_result.get(
                    "strategy",
                    best_strategy,
                ),
            )

            s2.metric(
                "Mode",
                "V19 STRATEGY",
            )

            s3.metric(
                "Entries",
                nautilus_result.get(
                    "strategy_entries",
                    0,
                ),
            )

            s4.metric(
                "Exits",
                nautilus_result.get(
                    "strategy_exits",
                    0,
                ),
            )

            # =================================================
            # STRATEGY RUNTIME
            # =================================================

            st.divider()

            st.subheader(
                "📡 Strategy Runtime"
            )

            r1, r2, r3, r4 = st.columns(4)

            r1.metric(
                "Bars Processed",
                nautilus_result.get(
                    "bars_processed",
                    0,
                ),
            )

            r2.metric(
                "Last Entry Signal",
                nautilus_result.get(
                    "last_signal",
                    0,
                ),
            )

            r3.metric(
                "Last Exit Signal",
                nautilus_result.get(
                    "last_exit_signal",
                    0,
                ),
            )

            r4.metric(
                "Signal Score",
                f"{float(nautilus_result.get('last_signal_score', 0.0)):.2f}",
            )

            # =================================================
            # ENGINE INFORMATION
            # =================================================

            st.divider()

            st.subheader(
                "⚙️ Engine Information"
            )

            e1, e2, e3 = st.columns(3)

            e1.write(
                "**Bar Type:** "
                + str(
                    nautilus_result.get(
                        "bar_type",
                        "N/A",
                    )
                )
            )

            e2.write(
                "**First Date:** "
                + str(
                    nautilus_result.get(
                        "first_date",
                        "N/A",
                    )
                )
            )

            e3.write(
                "**Last Date:** "
                + str(
                    nautilus_result.get(
                        "last_date",
                        "N/A",
                    )
                )
            )

            # =================================================
            # ORDER FILLS
            # =================================================

            st.divider()

            st.subheader(
                "📋 Order Fills"
            )

            fills_report = nautilus_result.get(
                "fills_report"
            )

            if isinstance(
                fills_report,
                pd.DataFrame,
            ) and not fills_report.empty:

                st.success(
                    f"✅ Nautilus produced "
                    f"{len(fills_report)} fills."
                )

                st.dataframe(
                    fills_report,
                    use_container_width=True,
                    hide_index=True,
                )

            else:

                st.warning(
                    "Nautilus execution completed, "
                    "but the order-fills report is empty."
                )

            # =================================================
            # DETAILED FILLS
            # =================================================

            st.divider()

            st.subheader(
                "🔎 Detailed Execution Fills"
            )

            detailed_fills_report = (
                nautilus_result.get(
                    "detailed_fills_report"
                )
            )

            if isinstance(
                detailed_fills_report,
                pd.DataFrame,
            ) and not detailed_fills_report.empty:

                st.dataframe(
                    detailed_fills_report,
                    use_container_width=True,
                    hide_index=True,
                )

            else:

                st.info(
                    "No detailed execution report returned."
                )

            # =================================================
            # ACCOUNT REPORT
            # =================================================

            st.divider()

            st.subheader(
                "💰 Account Report"
            )

            account_report = (
                nautilus_result.get(
                    "account_report"
                )
            )

            if isinstance(
                account_report,
                pd.DataFrame,
            ) and not account_report.empty:

                st.dataframe(
                    account_report,
                    use_container_width=True,
                    hide_index=True,
                )

            else:

                st.info(
                    "No account report returned."
                )

            # =================================================
            # POSITION REPORT
            # =================================================

            st.divider()

            st.subheader(
                "📊 Position Report"
            )

            positions_report = (
                nautilus_result.get(
                    "positions_report"
                )
            )

            if isinstance(
                positions_report,
                pd.DataFrame,
            ) and not positions_report.empty:

                st.dataframe(
                    positions_report,
                    use_container_width=True,
                    hide_index=True,
                )

            else:

                st.info(
                    "No position report returned."
                )

            # =================================================
            # CACHE / EXECUTION DIAGNOSTICS
            # =================================================

            st.divider()

            st.subheader(
                "🔧 Nautilus Execution Diagnostics"
            )

            d1, d2, d3, d4 = st.columns(4)

            d1.metric(
                "Orders",
                int(
                    nautilus_result.get(
                        "cache_orders_count",
                        0,
                    )
                ),
            )

            d2.metric(
                "Open Positions",
                int(
                    nautilus_result.get(
                        "cache_positions_count",
                        0,
                    )
                ),
            )

            d3.metric(
                "Closed Positions",
                int(
                    nautilus_result.get(
                        "cache_closed_positions_count",
                        0,
                    )
                ),
            )

            d4.metric(
                "Position Snapshots",
                int(
                    nautilus_result.get(
                        "cache_position_snapshots_count",
                        0,
                    )
                ),
            )

            # =================================================
            # EXECUTION SUMMARY
            # =================================================

            st.caption(
                "Nautilus execution state after processing "
                "the complete V19 strategy signal stream."
            )

            # =================================================
            # REPORT DIAGNOSTICS
            # =================================================

            report_errors = (
                nautilus_result.get(
                    "report_errors",
                    {},
                )
            )

            if report_errors:

                st.warning(
                    "Some Nautilus reports could not be generated."
                )

                st.json(
                    report_errors
                )


# ============================================================
# V19 STATUS
# ============================================================

st.divider()

st.caption(
    "Indian Backtester Pro V19 • "
    "Clean modular architecture • "
    "Market → Strategy → Backtest → AI → "
    "Virtual Trading → Nautilus"
)