# Imports and settings
import matplotlib.pyplot as plt
import pandas as pd

from market_data import load_prices

WINDOW = 200

# Compute the SMA200 signal
def compute_signal(close: pd.Series, window: int = WINDOW) -> pd.Series:
    """Return 1 (invested) when the close is above its moving average, else 0 (cash)."""
    sma = close.rolling(window).mean()
    return (close > sma).astype(int)

# Inspect the signal and plot it
if __name__ == "__main__":
    prices = load_prices()
    signal = compute_signal(prices["close"])
    changes = signal.diff().abs().sum()
    print(f"First signal: {signal.idxmax().date()}")
    print(f"Invested: {signal.iloc[WINDOW - 1:].mean():.1%} of the time")
    print(f"Signal changes: {changes:.0f}")
    print(f"Latest signal: {signal.iloc[-1]} on {signal.index[-1].date()}")
    recent = prices.loc["2007":"2009", "close"]
    sma = prices["close"].rolling(WINDOW).mean().loc["2007":"2009"]
    invested = signal.loc["2007":"2009"] == 1
    plt.figure(figsize=(11, 5))
    plt.plot(recent, label="SPY close")
    plt.plot(sma, label="SMA200")
    plt.fill_between(recent.index, recent.min(), recent.max(), where=invested, alpha=0.15, label="Invested")
    plt.title("SPY and SMA200, 2007-2009")
    plt.legend()
    plt.show()