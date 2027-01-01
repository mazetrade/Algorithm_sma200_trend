# Build a Trading Algorithm Step by Step

This project is a complete lesson. We build a simple trading algorithm together, from an empty folder to a program connected to a **paper account** (an account with fake money).

You need some basic Python. You do not need to know anything about finance: every term is explained when it first appears.

> **Project status:** the backtest works, and the algorithm can read the paper account and decide what to do. Sending orders is still being tested. No real money is involved.

## Contents

1. [The idea](#1-the-idea)
2. [The words you need](#2-the-words-you-need)
3. [Set up the project](#3-set-up-the-project)
4. [Get the prices](#4-get-the-prices)
5. [Create the signal](#5-create-the-signal)
6. [Test it on the past](#6-test-it-on-the-past)
7. [Measure the results](#7-measure-the-results)
8. [Test the code itself](#8-test-the-code-itself)
9. [Move to an ETF we can really buy](#9-move-to-an-etf-we-can-really-buy)
10. [Connect to the broker](#10-connect-to-the-broker)
11. [What we learned](#11-what-we-learned)

## 1. The idea

Stock markets go up over the long term, but sometimes they fall a lot. In 2008, the US market lost more than a third of its value in one year.

Our algorithm tries to avoid the long falls with one rule:

- **The market is trending up:** we own it.
- **The market is trending down:** we sell and wait in cash.

This is called **trend following**. An algorithm is useful here because it applies the rule every day, without fear or excitement.

**Be careful:** no algorithm wins every time. This one often loses small amounts, and it earns less than simply holding the market. We will see why it can still be interesting.

## 2. The words you need

| Word | Simple meaning |
|---|---|
| **Stock** | A small piece of a company |
| **S&P 500** | A list of about 500 large US companies, used to follow the US market |
| **ETF** | A fund you can buy like a stock. One share gives you a small piece of many companies |
| **SPY** | An ETF that follows the S&P 500 |
| **Open / close** | The first and last price of the day |
| **Dividend** | Money that companies pay to their shareholders |
| **Broker** | The company that sends your orders to the market |
| **Backtest** | Testing a strategy on past prices |
| **Buy and hold** | Buying once and never selling. This is what we compare ourselves to |

## 3. Set up the project

Download this project, open a Windows terminal in its folder, and run:

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

The first two lines create and start a **virtual environment**: a private box for this project's packages, so they cannot break your other projects. The last line installs the packages.

Each file has one job:

```mermaid
flowchart LR
    A[market_data.py<br>get prices] --> B[strategy.py<br>create signal]
    B --> C[backtest.py<br>test on the past]
    C --> D[metrics.py<br>measure results]
    B --> E[trade.py<br>decide today's order]
    E --> F[broker.py<br>talk to the broker]
```

Notice that `strategy.py` is used twice. The backtest and the real program follow **exactly the same rule**.

## 4. Get the prices

**File:** `market_data.py`

```bat
python market_data.py
```

This downloads daily prices from Yahoo Finance and saves them on your computer. For each day, we keep three prices:

- **`open`**: the price at which we can trade in the morning.
- **`close`**: the last price of the day. We use it to make our decision.
- **`adj_close`**: the close adjusted for dividends. We use it to measure what we really earn.

**Why two closing prices?** SPY pays dividends. From 1993 to 2026, money in SPY was multiplied by about 16 without dividends, and by about 30 with dividends reinvested. Forgetting them would give a very wrong result.

### Never trust data blindly

Wrong data does not crash a program. It silently gives a wrong answer. So the function `check_prices` stops everything if it finds:

- missing or negative prices;
- dates in the wrong order;
- a gap of more than 7 days;
- a move of more than 25% in one day;
- a price that stays exactly the same for more than 5 days.

**A real example:** the longest gap in SPY ends on September 17, 2001. It is not an error. The US market closed after the September 11 attacks. Always look for the reason before you "fix" the data.

## 5. Create the signal

**File:** `strategy.py`

How can a computer know if the market is trending up? We compare today's price with its **average over the last 200 trading days**. This is the **200-day simple moving average**, or **SMA200**.

Here is a small example with 5 days instead of 200:

| Day | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| Close | 100 | 102 | 104 | 103 | 106 |

The average is (100 + 102 + 104 + 103 + 106) / 5 = **103**. Today's close is 106, which is above 103, so the trend is up.

In Python, the whole strategy is two lines:

```python
sma = close.rolling(window).mean()
return (close > sma).astype(int)
```

- `rolling(window).mean()` calculates the average of the last 200 days, for every day.
- `close > sma` answers `True` or `False`.
- `astype(int)` turns the answer into **1 (invested)** or **0 (in cash)**.

Here is the signal during the 2008 crisis. The blue areas show when we are invested:

![SPY price and its 200-day average from 2007 to 2009](images/signal_2008.png)

The algorithm stayed in cash for almost all of the big fall. But look at the end of 2007: the price crosses the average many times, so the algorithm buys and sells again and again. This is called a **whipsaw**, and it is the main weakness of this strategy.

## 6. Test it on the past

**File:** `backtest.py`

```bat
python backtest.py
```

We replay more than 30 years, one day at a time, as if we did not know the future. We start with $10,000.

### The most important line of the project

```python
position = signal.shift(1)
```

We need the **closing price** to calculate the signal. But when we know it, the market is already closed! So we can only trade the **next morning**. `shift(1)` moves the signal down by one day to respect this.

```mermaid
flowchart LR
    A[Monday evening<br>the close is known] --> B[Monday night<br>calculate the signal] --> C[Tuesday morning<br>trade at the open]
```

**What happens if we forget it?** The program uses information from the future:

| | Final amount |
|---|---|
| With `shift(1)` (correct) | $120,219 |
| Without `shift(1)` (wrong) | $1,326,963 |

The wrong version looks amazing, and Python shows no error. This mistake is called **look-ahead bias**. If a backtest looks too good, look for a mistake first.

### Trading is not free

Each order has a cost: the broker's fee, plus the small difference between the buying and selling price. We remove **0.05%** per order, which is $5 on a $10,000 order. This number is an assumption, not a measured cost.

## 7. Measure the results

**File:** `metrics.py`

The final amount is not enough. We also want to know how painful the journey was.

| Measure | The question it answers |
|---|---|
| **Annual return** | How much did I earn per year, on average? |
| **Volatility** | How much did my money move up and down? |
| **Sharpe ratio** | How much did I earn for the risk I took? Higher is better |
| **Max drawdown** | What was the worst fall from a peak? |

**Drawdown example:** your account grows from $10,000 to $12,000, then falls to $9,000. The drawdown is measured from the peak: 9,000 / 12,000 - 1 = **-25%**.

Results on SPY, from November 1993 to December 2026:

| | Strategy | Buy and hold |
|---|---|---|
| $10,000 becomes | $120,219 | $280,069 |
| Annual return | 7.8% | 10.6% |
| Volatility | 11.9% | 18.7% |
| Sharpe ratio | 0.69 | 0.63 |
| Max drawdown | -29.4% | -55.2% |

![Growth of 10,000 dollars and drops from the last peak](images/results_spy.png)

The top chart uses a **log scale**: going from $10,000 to $20,000 takes the same height as going from $100,000 to $200,000, because both are a gain of 100%.

### How to read this

**Buy and hold earned much more.** But its worst fall was almost twice as deep. Big losses are hard to repair: after a fall of 55%, you need a gain of **123%** just to get back to where you were.

The algorithm works well in long, slow falls, but not in all of them:

| Year | Strategy | Buy and hold |
|---|---|---|
| 2008 (long fall) | -0.4% | -36.8% |
| 2022 (zigzag fall) | -17.0% | -18.2% |

> `metrics.py` shows SXR8, the ETF from section 9. To see the SPY results above, change `TICKER` to `"SPY"` at the top of the file.

## 8. Test the code itself

**Files:** `test_backtest.py` and `test_trade.py`

```bat
python -m pytest -q
```

How do we know the backtest is correct? We create a **tiny fake market** where we can calculate the right answer by hand.

For example: we buy at 110 and sell at 120. With no costs, $10,000 must become 10,000 × 120 / 110 = $10,909. If the program finds anything else, the test fails.

**Try it yourself:** in `backtest.py`, replace `signal.shift(1)` with `signal`, and run the tests again. Two of them fail: they caught the look-ahead bias. Then put `shift(1)` back.

## 9. Move to an ETF we can really buy

**File:** `compare_signals.py`

```bat
python compare_signals.py
```

Small investors in Europe cannot buy SPY directly because of European rules. So we use **SXR8**, a European ETF that follows the same 500 companies, but is priced in euros.

This creates a surprise. SXR8 can go up just because the **dollar** goes up, even when US stocks fall. Its signal mixes two trends. So we test a second version: **we read the signal on SPY, but we buy SXR8.**

Results from October 2014 to December 2026:

| | SXR8 signal | SPY signal | Buy and hold |
|---|---|---|---|
| Annual return | 8.1% | 9.7% | 15.0% |
| Sharpe ratio | 0.66 | 0.81 | 0.92 |
| Max drawdown | -31.0% | -22.5% | -33.8% |
| Number of orders | 101 | 78 | 1 |

We keep the SPY signal, because it matches our original idea: follow US stocks, not the dollar.

**An honest conclusion:** in this period, buy and hold was better. There was no long crisis like 2008, and that is when this algorithm is useful.

## 10. Connect to the broker

**Files:** `broker.py`, `trade.py` and `buy_one_share.py`

We use **Interactive Brokers**. Our code does not talk to the market directly:

```mermaid
flowchart LR
    A[Our Python code] --> B[TWS<br>the broker's program<br>on our computer] --> C[Interactive Brokers] --> D[The market]
```

### Set up TWS

1. Install Trader Workstation (TWS) and log in with a **Paper Trading** account.
2. Open the settings, then **API > Settings**.
3. Tick **Enable ActiveX and Socket Clients**.
4. Keep **Read-Only API** ticked: the code can look, but it cannot trade.
5. Check that the port is **7497**, the one for paper accounts.

### Ask the algorithm what it would do

```bat
python trade.py
```

The program gets fresh prices, calculates the signal, reads the account and chooses one of four actions:

| Signal | Do we own shares? | Action |
|---|---|---|
| 1 | No | Buy |
| 1 | Yes | Keep them |
| 0 | Yes | Sell everything |
| 0 | No | Wait |

Most days, the right action is to do nothing. In the backtest with the SPY signal, there are only about 6 orders per year.

### Safety first

- The code uses the paper account port, and refuses any account that does not start with `D`, the first letter of paper accounts.
- `trade.py` sends nothing unless you write `python trade.py --send`.
- It refuses to send an order if another one is already waiting, so it cannot buy twice by mistake.
- It stops if the prices are too old.

`buy_one_share.py` buys one share on the paper account, to check that orders work.

## 11. What we learned

1. **A simple rule can be a real strategy.** The hard part is testing it honestly.
2. **Never use information from the future.** One missing word can make a bad strategy look brilliant.
3. **Check your data** before you trust your results.
4. **Look at the risk, not only the profit.**
5. **Accept the result, even if it is disappointing.** Here, the algorithm protects better in long crises, but earns less.

### Limits of this project

- Cash earns no interest in the backtest. In real life, it could earn some.
- Taxes are not included.
- SXR8 has only about 12 years of good data here, without a long crisis.

### What comes next

- Finish testing orders on the paper account.
- Run the algorithm automatically every morning.
- Keep a log of every decision, and send an alert when something goes wrong.

## Disclaimer

This project is for learning only. It is not financial advice. Past results do not predict future results.
