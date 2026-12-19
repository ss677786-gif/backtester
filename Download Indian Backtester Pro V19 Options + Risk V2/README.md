# Indian Backtester Pro V19

Final-build foundation for an Indian market backtesting and paper-trading application.

## Pipeline

Market Data -> Indicators -> Strategies -> Backtest -> Strategy Battle -> AI -> Risk -> Paper Trading -> Nautilus

## Options

V19 includes a defined-risk NIFTY Iron Condor scanner using live NSE option-chain data when available.

The options engine:
- uses executable bid/ask prices where available;
- selects short legs using configurable delta targets;
- calculates maximum profit/loss and break-even levels;
- applies account-level risk checks;
- never fabricates option-chain data;
- keeps historical options backtesting separate because it requires real historical option-chain snapshots.

## Run

```powershell
cd D:\V19\Indian_Backtester_V19
pip install -r requirements.txt
streamlit run app.py
```

If `streamlit` is not recognized:

```powershell
python -m streamlit run app.py
```
