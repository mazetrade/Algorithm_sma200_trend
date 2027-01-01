# Imports and settings
import pandas as pd
import pytest

from backtest import run_backtest
from metrics import compute_drawdown
from strategy import WINDOW, compute_signal

# Build a small fake market: flat at 100, then three chosen days
@pytest.fixture
def prices() -> pd.DataFrame:
    """Return 200 flat days followed by a rise, a jump and a fall."""
    opens = [100.0] * WINDOW + [100.0, 110.0, 120.0]
    closes = [100.0] * WINDOW + [105.0, 121.0, 90.0]
    dates = pd.bdate_range("2020-01-01", periods=len(opens))
    return pd.DataFrame({"open": opens, "close": closes, "adj_close": closes}, index=dates)

# Check that the signal never reads the future
def test_signal_ignores_future(prices):
    full = compute_signal(prices["close"])
    for end in range(WINDOW, len(prices) + 1):
        partial = compute_signal(prices["close"].iloc[:end])
        assert partial.iloc[-1] == full.iloc[end - 1]

# Check that orders are filled at the next open
def test_trade_at_next_open(prices):
    signal = pd.Series([0] * WINDOW + [1, 0, 0], index=prices.index)
    result = run_backtest(prices, signal, cost=0)
    assert result["equity"].iloc[-1] == pytest.approx(10_000 * 120 / 110)

# Check that every order pays the cost
def test_costs_are_paid(prices):
    signal = pd.Series([0] * WINDOW + [1, 0, 0], index=prices.index)
    result = run_backtest(prices, signal, cost=0.01)
    assert result["order"].sum() == 2
    assert result["equity"].iloc[-1] == pytest.approx(10_000 * 120 / 110 * 0.99**2)

# Check the drawdown on a known example
def test_drawdown():
    daily_return = pd.Series([0.10, -0.50, 0.20])
    assert compute_drawdown(daily_return).min() == pytest.approx(-0.50)