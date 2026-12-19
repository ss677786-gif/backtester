from dataclasses import dataclass, asdict

@dataclass
class Trade:
    status: str = "NONE"
    entry_price: float = 0.0
    quantity: int = 0
    stop_loss: float = 0.0
    target: float = 0.0
    strategy: str = ""
    entry_time: str = ""
    exit_price: float = 0.0
    exit_reason: str = ""
    pnl: float = 0.0


def default_wallet(starting_balance=100000.0):
    return {"starting_balance": float(starting_balance), "cash": float(starting_balance), "invested": 0.0, "portfolio_value": float(starting_balance), "realized_pnl": 0.0, "unrealized_pnl": 0.0, "position": None, "trade_history": []}


def buy(wallet, trade, price, quantity, stop_loss, target, strategy, timestamp=""):
    if trade.status == "OPEN": return False, trade, wallet, "OPEN trade already exists"
    cost = round(float(price) * int(quantity), 2)
    if cost > wallet["cash"]: return False, trade, wallet, "Insufficient virtual cash"
    wallet["cash"] = round(wallet["cash"] - cost, 2)
    wallet["invested"] = cost
    wallet["portfolio_value"] = round(wallet["cash"] + cost, 2)
    wallet["position"] = "LONG"
    wallet["unrealized_pnl"] = 0.0
    trade = Trade("OPEN", float(price), int(quantity), float(stop_loss), float(target), strategy, timestamp)
    return True, trade, wallet, "Virtual BUY executed"


def mark(wallet, trade, price):
    if trade.status != "OPEN": return wallet
    value = float(price) * trade.quantity
    wallet["unrealized_pnl"] = round((float(price) - trade.entry_price) * trade.quantity, 2)
    wallet["portfolio_value"] = round(wallet["cash"] + value, 2)
    return wallet


def sell(wallet, trade, price, reason):
    if trade.status != "OPEN": return False, trade, wallet, "No OPEN trade"
    price = float(price)
    pnl = round((price - trade.entry_price) * trade.quantity, 2)
    wallet["cash"] = round(wallet["cash"] + price * trade.quantity, 2)
    wallet["invested"] = 0.0
    wallet["portfolio_value"] = wallet["cash"]
    wallet["realized_pnl"] = round(wallet["realized_pnl"] + pnl, 2)
    wallet["unrealized_pnl"] = 0.0
    wallet["position"] = None
    trade.exit_price = price
    trade.exit_reason = reason
    trade.pnl = pnl
    trade.status = "CLOSED"
    wallet["trade_history"].append(asdict(trade))
    return True, trade, wallet, "Virtual SELL executed"
