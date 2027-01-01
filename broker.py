# Imports and settings
from ib_async import IB, MarketOrder, Stock, Trade

HOST = "127.0.0.1"
PAPER_PORT = 7497
CLIENT_ID = 1
ETF = Stock("SXR8", "SMART", "EUR", primaryExchange="IBIS2")

# Connect to the paper account only
def connect_paper(readonly: bool = True) -> IB:
    """Connect to TWS, and refuse any live account."""
    ib = IB()
    ib.connect(HOST, PAPER_PORT, clientId=CLIENT_ID, readonly=readonly)
    account = ib.managedAccounts()[0]
    if not account.startswith("D"):
        ib.disconnect()
        raise RuntimeError("This is not a paper account")
    return ib

# Send one market order, unless another one is already waiting
def send_order(ib: IB, quantity: int) -> Trade:
    """Buy (positive) or sell (negative) the ETF, and wait up to 30 seconds."""
    contract = ib.qualifyContracts(ETF)[0]
    for trade in ib.reqAllOpenOrders():
        if trade.contract.conId == contract.conId:
            raise RuntimeError("An order is already open for this ETF")
    action = "BUY" if quantity > 0 else "SELL"
    trade = ib.placeOrder(contract, MarketOrder(action, abs(quantity), tif="DAY"))
    for _ in range(30):
        ib.sleep(1)
        if trade.isDone():
            break
    return trade

# Show the account, the ETF and the open positions
if __name__ == "__main__":
    ib = connect_paper()
    try:
        for item in ib.accountSummary():
            if item.tag in ("NetLiquidation", "TotalCashValue"):
                print(f"{item.tag}: {item.value} {item.currency}")
        contract = ib.qualifyContracts(ETF)[0]
        print(f"ETF: {contract}")
        print(f"Positions: {ib.positions()}")
    finally:
        ib.disconnect()