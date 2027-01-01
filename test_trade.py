# Imports and settings
import pytest

from trade import decide_order

# Check every possible situation at a price of 100 EUR
@pytest.mark.parametrize("signal, position, expected", [
    (1, 0, 98),
    (1, 98, 0),
    (0, 98, -98),
    (0, 0, 0),
])
def test_decide_order(signal, position, expected):
    assert decide_order(signal, position, price=100, capital=10_000) == expected

# Check that the order never costs more than the capital
def test_order_fits_capital():
    quantity = decide_order(signal=1, position=0, price=755.94, capital=10_000)
    assert quantity == 12
    assert quantity * 755.94 < 10_000