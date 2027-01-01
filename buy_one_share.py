# Imports and settings
from broker import connect_paper, send_order

# Buy one share to test the connection
if __name__ == "__main__":
    ib = connect_paper(readonly=False)
    try:
        trade = send_order(ib, 1)
        print(f"Status: {trade.orderStatus.status}")
        print(f"Filled: {trade.filled()} share at {trade.orderStatus.avgFillPrice} EUR")
    finally:
        ib.disconnect()