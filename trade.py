# Imports and settings
import sys

import pandas as pd
from ib_async import IB

from broker import ETF, connect_paper, send_order
from market_data import MARKETS, check_prices, download_prices
from strategy import compute_signal

MAX_CAPITAL = 10_000
CASH_BUFFER = 0.02

# Get completed daily prices only
def get_fresh_prices(ticker: str) -> pd.DataFrame:
    """Download prices, drop today's unfinished bar, and refuse old data."""
    today = pd.Timestamp.today().normalize()
    prices = download_prices(ticker, MARKETS[ticker])
    prices = prices[prices.index < today]
    check_prices(prices)
    age = (today - prices.index[-1]).days
    if age > 5:
        raise RuntimeError(f"{ticker} data is {age} days old")
    return prices

# Decide how many shares to buy or sell
def decide_order(signal: int, position: int, price: float, capital: float) -> int:
    """Return shares to buy (positive), to sell (negative), or 0 to do nothing."""
    if signal == 1 and position == 0:
        return int(capital * (1 - CASH_BUFFER) // price)
    if signal == 0 and position > 0:
        return -position
    return 0

# Read the capital and the current position from the broker
def read_account(ib: IB) -> tuple[float, int]:
    """Return the usable capital and the number of ETF shares held."""
    contract = ib.qualifyContracts(ETF)[0]
    values = {item.tag: item.value for item in ib.accountSummary()}
    capital = min(float(values["NetLiquidation"]), MAX_CAPITAL)
    shares = sum(p.position for p in ib.positions() if p.contract.conId == contract.conId)
    return capital, int(shares)

# Show today's decision, and send it only with --send
if __name__ == "__main__":
    send = "--send" in sys.argv
    spy = get_fresh_prices("SPY")
    etf = get_fresh_prices("SXR8.DE")
    signal = int(compute_signal(spy["close"]).iloc[-1])
    price = float(etf["close"].iloc[-1])
    ib = connect_paper(readonly=not send)
    try:
        capital, position = read_account(ib)
        quantity = decide_order(signal, position, price, capital)
        print(f"Signal: {signal}, from SPY close on {spy.index[-1].date()}")
        print(f"Position: {position} shares, last ETF price: {price:.2f} EUR")
        print(f"Order: {quantity:+d} shares")
        if not send:
            print("DRY RUN, nothing sent")
        elif quantity != 0:
            trade = send_order(ib, quantity)
            print(f"Status: {trade.orderStatus.status}")
    finally:
        ib.disconnect()