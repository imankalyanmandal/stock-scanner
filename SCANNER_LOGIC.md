# Stock scanner: filter logic and flow

How the daily India scan goes from about 500 stocks to at most 5 trade picks, and what happens to a pick afterwards.

All numbers are the live settings in `config.yaml`. If you change a setting there, update this file too.
Everything here is paper trading. The scanner never places a real order.

## The flow

```mermaid
flowchart TD
    A["About 500 stocks<br/>Nifty 50, Next 50, Midcap 150, Smallcap 250"] --> B["1. Load prices<br/>Yahoo, gaps filled from NSE"]
    B --> C{"80% of stocks have<br/>this session's prices?"}
    C -- No --> C1["Use the previous session"]
    C -- Yes --> D["2. Market check<br/>strong, neutral or weak"]
    C1 --> D
    D --> E["3. Global risk check<br/>low, elevated or high"]
    E --> F["4. Stock filters<br/>every rule must pass"]
    F --> G["5. Results due within 14 days?<br/>Rejected"]
    G --> H{"New buys allowed<br/>today?"}
    H -- No --> W["Watchlist only<br/>not tracked"]
    H -- Yes --> I["6. Score and rank<br/>top 5, at most 2 per sector"]
    I --> J["7. News check<br/>negative news is rejected"]
    J --> K["Trade picks"]
    K --> L["8. Paper trades<br/>trades.csv, trades_50_15.csv"]

    B --> S["Breakout screen<br/>volume, 200 DMA, ROE"]
    K --> Q{"2 or more stocks found<br/>by picks and screen?"}
    S --> Q
    Q -- Yes --> R["Quality checks<br/>quality_checks.csv"]
    K --> T["Telegram"]
    W --> T
    S --> T
    R --> T
```

The breakout screen and the quality checks are for information only. They never add, remove or change a trade pick.

## Words used below

| Term | Meaning |
|---|---|
| DMA | Average closing price of the last N days (50 DMA, 200 DMA) |
| ATR | The stock's average daily range over 14 days, so a measure of how much it normally moves |
| Base | The 20 trading days before the breakout |
| R | The amount at risk: buy price minus stoploss |
| Breadth | Share of the scanned stocks trading above their own 50 DMA |
| RS rank | The stock's strength against all other scanned stocks, from 0 to 100 |

## Step 1: Load prices

- Two years of daily prices come from Yahoo. NSE's official prices fill in the latest session where Yahoo is late.
- A move of more than 8% on a filled-in price is first checked for a split or bonus.
- A session is used only when at least 80% of the stocks and the Nifty 50 have prices for it. Otherwise the scan uses the
  session before.
- A session that was already scanned, or an older one, is not sent to Telegram again.

## Step 2: Market check

| Market | When | Effect |
|---|---|---|
| Weak | Nifty 50 below its 50 DMA, or breadth below 40% | No new buys |
| Strong | Nifty 50 and Nifty 500 both above their 20 and 50 DMA, and breadth 60% or more | Full size |
| Neutral | Everything else | Half size |

India VIX is checked as well: at 20 or more the size is halved, and at 28 or more there are no new buys.

## Step 3: Global risk check

It looks at the S&P 500, Nasdaq, Nikkei, Hang Seng, Brent crude, USD/INR, the US 10-year yield and world news headlines.
An AI model rates the risk. Fixed limits on the market moves set a minimum level that the AI can't lower.

| Risk | Effect |
|---|---|
| Low | No change |
| Elevated | Size halved |
| High | No new buys |

Sectors that the news is bad for are marked, and their stocks are rejected in step 4.

## Step 4: Stock filters

A stock must pass **every** rule in this step.

### Breakout

| Rule | Value |
|---|---|
| Breakout | Closes above the highest high of the previous 20 days |
| Age | No more than 2 days old |
| Volume on the breakout day | At least 1.5 times the 50-day average |
| Close on the breakout day | In the top 25% of that day's range |
| Depth of the base | No more than 15% from high to low |

### Trend and strength

| Rule | Value |
|---|---|
| Price | Above the 50 DMA |
| 50 DMA | Above the 200 DMA |
| 50 DMA rising | Higher than 10 days ago |
| 200 DMA rising | Higher than 20 days ago |
| Distance from the 52-week high | Within 25% |
| Distance from the 52-week low | At least 30% above |
| RS rank | 70 or more |

RS rank uses returns over 3, 6, 9 and 12 months. The last 3 months count for 40%, and the others for 20% each.

### Not overextended

| Rule | Value |
|---|---|
| RSI (14) | 75 or lower |
| Gain over 2 days | No more than 8% |
| Distance above the 20 DMA | No more than 2.5 ATR |

### Room and risk

| Rule | Value |
|---|---|
| Next resistance | At least 2R above the buy price |
| Stoploss distance | No more than 3 ATR |

### Easy to trade

| Rule | Large and midcap | Smallcap 250 |
|---|---|---|
| Price | ₹50 or more | ₹50 or more |
| Median daily turnover, 20 days | ₹10 crore | ₹25 crore |
| Average daily volume, 20 days | 1 lakh shares | 3 lakh shares |
| Circuit-locked days in the last 20 | None | None |

Stocks listed in `data/exclude.csv` are always rejected.

## Step 5: Results date

A stock is rejected if its quarterly results are due within 14 days. An ex-dividend date within 7 days only adds a warning.

## Step 6: Score and rank

Stocks that are left get a score from 0 to 100:

| Part of the score | Weight | Scores higher when |
|---|---|---|
| RS rank | 25 | The stock is stronger than the others |
| Volume | 15 | Breakout volume is higher (full marks at 2.5 times) |
| Tightness | 15 | The price range narrowed before the breakout |
| Close | 10 | It closed near the day's high |
| Near 52-week high | 10 | It is closer to the high |
| Beats the Nifty 500 | 10 | It did better over 1 and 3 months |
| Room | 10 | The next resistance is further away |
| Delivery % | 5 | More of the volume was taken as delivery |

A pick needs a score of at least 40. The best 5 are kept, with at most 2 from one sector.

## Step 7: News check

News from the last 3 days is read for each stock that would be picked. Negative news rejects the stock, and the next best
one takes its place.

## What a trade pick contains

| Value | How it is set |
|---|---|
| Buy above | 0.1% above the highest price since the breakout day |
| Skip above | 1.5% above the buy price. If it opens higher than this, don't buy |
| Stoploss (SL) | Just below the breakout low, and at least 1 ATR below the buy price |
| T1 | 2R above the buy price |
| Quantity | Risks 1% of ₹10 lakh, reduced by the market and global risk checks, and never more than 20% of the capital |

## Step 8: Paper trades

Every pick is followed as a paper trade. The SL and T1 in Telegram come from the chart, but the paper trades use fixed
percentages from the price they were bought at, so the numbers differ.

| File | Target | Stoploss | Entry |
|---|---|---|---|
| `reports/trades.csv` | +15% | −5% | Breakout, and retest |
| `reports/trades_50_15.csv` | +50% | −15% | Breakout only |

**Breakout entry:** bought when the price reaches "Buy above" within 5 sessions. Skipped if it opens above "Skip above".

**Retest entry:** the scanner waits up to 10 sessions for all of these:
1. The price falls back to within 0.5 ATR of the breakout level, on average or lower volume.
2. A green candle then closes above the level, in the top 40% of its range.
3. The price crosses that candle's high in the next session.

It is cancelled if the stock closes more than 0.5 ATR below the breakout level.

If one day touches both the target and the stoploss, the stoploss is assumed to come first. Exits in `trades.csv` are sent
to Telegram. Exits in `trades_50_15.csv` are not.

## Breakout screen (information only)

A much lighter check that runs on all stocks. A stock listed here is **not** a trade pick.

1. It broke out on that day, on at least 1.5 times the average volume.
2. It closed above its 200 DMA.
3. Its return on equity (ROE) is above 20%.

It doesn't check the market, news, liquidity, RSI or resistance, and nothing from it goes into the trade files.

## Quality checks (information only)

These run only when one scan finds 2 or more stocks, counting trade picks and the breakout screen together. They compare
the latest quarter with the same quarter last year, using NSE filings.

| Check | Passes when |
|---|---|
| Operating margin | Same or higher. A dip of up to 0.5 points counts as the same |
| Sales ÷ total expenses | Higher |
| Sales | Higher |
| Sales ÷ debt | Higher, or debt is below 5% of one quarter's sales |

- The score shows checks passed out of checks possible, for example 3/4. Missing figures are left out.
- Financial companies show n/a, because these ratios don't suit them.
- Companies file their debt only for September and March. In other quarters the latest balance sheet is used.
- Results are saved in `reports/quality_checks.csv`.

## How to read the Telegram message

| You see | It means |
|---|---|
| A numbered stock with "Buy >" and "SL" | Trade pick |
| "0 picks" and "No trades today" | Nothing new to buy, whatever else is listed |
| Watchlist | Passed the stock filters, but new buys were blocked that day |
| 📌 Paper trades | Earlier picks that are waiting or open |
| 🔎 Breakout screen | Information only |
| 🧾 Quality checks | Information only |

## Other paper strategies

These run separately and don't use the filters above.

| Strategy | Buys | Sells | File |
|---|---|---|---|
| Momentum (India) | The 30 strongest stocks, once a month | When a stock drops below rank 45, or everything if the Nifty 50 is below its 200 DMA at month end | `reports/momentum.csv` |
| Selective Double 7s (India) | One of the 50 strongest stocks, above its 200 DMA, at a 7-day closing low with RSI(2) below 5, while the Nifty 50 is above its 200 DMA | At a 7-day closing high. No stoploss | `reports/selective7.csv` |
| US scan | The same stock filters on the S&P 500 and Nasdaq 100, with US price and turnover limits | +30% target, −10% stoploss | `reports/us/trades.csv` |
| Double 7s and Selective Double 7s (US) | The same 7-day low idea. The plain version skips the strength, RSI and market rules | At a 7-day closing high. No stoploss | `reports/us/double7.csv`, `reports/us/selective7.csv` |

## When it runs (IST)

| Job | Planned time |
|---|---|
| India scan | 3:00 AM, with backups at 6:00 and 7:30 AM, Tuesday to Saturday |
| US scan | 3:50 AM, with backups at 6:50 and 9:50 AM, Tuesday to Saturday |
| Pre-market news check on the latest picks | 7:50, 8:20 and 8:55 AM, Monday to Friday |
| Momentum and Selective Double 7s (India) | 5:30 PM, with a backup at 9:30 PM, Monday to Friday |

GitHub often starts these jobs hours late. The pre-market check does nothing after 9:20 AM, so a late start means no check.

## Where each part lives

| Part | File |
|---|---|
| All settings | `config.yaml`, and `config_us.yaml` for the US |
| The whole flow | `scanner/pipeline.py` |
| Stock filters, score and ranking | `scanner/filters.py` |
| Market check | `scanner/market.py` |
| Global risk check | `scanner/macro.py` |
| News check | `scanner/news.py` |
| Breakout screen | `scanner/screen.py` |
| Quality checks | `scanner/quality.py`, `scanner/results.py` |
| Paper trades and retest | `scanner/tracker.py`, `scanner/retest.py` |
| Momentum and Double 7s | `scanner/rotation.py`, `scanner/double7.py` |
| Telegram message | `scanner/notify.py` |
