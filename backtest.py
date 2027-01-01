# Imports and settings
import pandas as pd

from market_data import load_prices
from strategy import WINDOW, compute_signal

COST = 0.0005
CAPITAL = 10_000

# Simulate the strategy day by day
def run_backtest(prices: pd.DataFrame, signal: pd.Series, cost: float = COST) -> pd.DataFrame:
    """Trade at the open of the day after each signal, and pay a cost on every order."""
    position = signal.shift(1)
    adj_open = prices["open"] * prices["adj_close"] / prices["close"]
    overnight = adj_open / prices["adj_close"].shift(1) - 1
    intraday = prices["adj_close"] / adj_open - 1
    df = pd.DataFrame({"position": position, "overnight": overnight, "intraday": intraday})
    df = df.iloc[WINDOW:]
    previous = df["position"].shift(1).fillna(0)
    df["order"] = (df["position"] - previous).abs()
    growth = (1 + previous * df["overnight"]) * (1 - df["order"] * cost) * (1 + df["position"] * df["intraday"])
    df["daily_return"] = growth - 1
    df["equity"] = CAPITAL * growth.cumprod()
    return df

# Compare the strategy with buy and hold
if __name__ == "__main__":
    prices = load_prices()
    signal = compute_signal(prices["close"])
    always_invested = pd.Series(1, index=prices.index)
    strategy = run_backtest(prices, signal)
    buy_hold = run_backtest(prices, always_invested)
    print(f"Period: {strategy.index[0].date()} to {strategy.index[-1].date()}")
    print(f"Orders: {strategy['order'].sum():.0f}")
    print(f"Strategy final equity: ${strategy['equity'].iloc[-1]:,.0f}")
    print(f"Buy and hold final equity: ${buy_hold['equity'].iloc[-1]:,.0f}")