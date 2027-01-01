# Imports and settings
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from backtest import run_backtest
from market_data import load_prices
from strategy import compute_signal

TICKER = "SXR8.DE"
TRADING_DAYS = 252

# Compute the drawdown from the last peak
def compute_drawdown(daily_return: pd.Series) -> pd.Series:
    """Return the loss from the highest equity reached so far."""
    equity = (1 + daily_return).cumprod()
    peak = equity.cummax().clip(lower=1)
    return equity / peak - 1

# Compute the performance metrics
def compute_metrics(daily_return: pd.Series) -> dict:
    """Return annual return, volatility, Sharpe ratio and max drawdown."""
    years = len(daily_return) / TRADING_DAYS
    total_growth = (1 + daily_return).prod()
    return {
        "annual_return": total_growth ** (1 / years) - 1,
        "volatility": daily_return.std() * np.sqrt(TRADING_DAYS),
        "sharpe": daily_return.mean() / daily_return.std() * np.sqrt(TRADING_DAYS),
        "max_drawdown": compute_drawdown(daily_return).min(),
    }

# Print the comparison and plot it
if __name__ == "__main__":
    prices = load_prices(TICKER)
    signal = compute_signal(prices["close"])
    strategy = run_backtest(prices, signal)
    buy_hold = run_backtest(prices, pd.Series(1, index=prices.index))
    results = {"Strategy": strategy, "Buy and hold": buy_hold}
    table = pd.DataFrame({name: compute_metrics(df["daily_return"]) for name, df in results.items()})
    print(table.round(3))
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    for name, df in results.items():
        top.plot(df["equity"], label=name)
        bottom.plot(compute_drawdown(df["daily_return"]), label=name)
    top.set_yscale("log")
    top.set_title(f"{TICKER}: growth of 10,000 (log scale)")
    top.legend()
    bottom.set_title("Drawdown from the last peak")
    plt.show()