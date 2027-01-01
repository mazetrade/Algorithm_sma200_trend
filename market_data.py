# Imports and settings
from pathlib import Path

import pandas as pd
import yfinance as yf

MARKETS = {"SPY": "1993-01-01", "SXR8.DE": "2014-01-01"}
DATA_DIR = Path(__file__).parent / "data"

# Download daily prices from Yahoo Finance
def download_prices(ticker: str, start: str) -> pd.DataFrame:
    """Download daily prices, with raw and dividend-adjusted closes."""
    df = yf.download(ticker, start=start, auto_adjust=False, multi_level_index=False)
    df = df[["Open", "Close", "Adj Close"]]
    df.columns = ["open", "close", "adj_close"]
    df.index.name = "date"
    return df

# Check data quality
def check_prices(df: pd.DataFrame) -> None:
    """Raise an error if the price data looks wrong."""
    if df.empty:
        raise ValueError("No data downloaded")
    if not df.index.is_monotonic_increasing or not df.index.is_unique:
        raise ValueError("Dates are unsorted or duplicated")
    if df.isna().any().any():
        raise ValueError("Missing values found")
    if (df <= 0).any().any():
        raise ValueError("Zero or negative prices found")
    gaps = df.index.to_series().diff().dt.days
    moves = df["adj_close"].pct_change()
    price_changed = df["close"].diff() != 0
    frozen = price_changed.cumsum().value_counts().max()
    print(f"Longest gap: {gaps.max():.0f} days, ending {gaps.idxmax().date()}")
    print(f"Worst day: {moves.min():.1%} on {moves.idxmin().date()}")
    print(f"Best day: {moves.max():.1%} on {moves.idxmax().date()}")
    print(f"Longest frozen price: {frozen} days")
    if gaps.max() > 7:
        raise ValueError("Gap longer than 7 days")
    if moves.abs().max() > 0.25:
        raise ValueError("Daily move larger than 25%")
    if frozen > 5:
        raise ValueError("Price frozen for more than 5 days")

# Load saved prices from CSV
def load_prices(ticker: str = "SPY") -> pd.DataFrame:
    """Load the saved prices, with dates as the index."""
    return pd.read_csv(DATA_DIR / f"{ticker}.csv", index_col="date", parse_dates=True)

# Download, check and save every market
if __name__ == "__main__":
    DATA_DIR.mkdir(exist_ok=True)
    for ticker, start in MARKETS.items():
        print(f"--- {ticker} ---")
        prices = download_prices(ticker, start)
        check_prices(prices)
        prices.to_csv(DATA_DIR / f"{ticker}.csv")
        print(f"{len(prices)} rows saved")