# Strategy experiments (2026-12-28)

984 stocks, data period 12y. Same prices for every variant.

## Swing variants (2016-12-28 to 2026-12-28)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| Breakout_50_15 | 56 | 48.2 | 3.33 | -1.02 | **1.073** | 1.011 (32) | 1.156 (24) | 3.03 | 42.1 | -6.7 |
| Breakout_current | 245 | 26.9 | 2.96 | -1.06 | **0.024** | 0.316 (117) | -0.244 (128) | 1.03 | 11.9 | -18.9 |
| Retest_50_15 | 48 | 39.6 | 3.35 | -1.02 | **0.708** | 0.334 (26) | 1.151 (22) | 2.15 | 32.2 | -7.7 |
| Retest_current | 138 | 27.5 | 2.99 | -1.06 | **0.057** | -0.085 (70) | 0.203 (68) | 1.07 | 11.0 | -20.1 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| Breakout_50_15 | **16.1** | 42.1 | -6.7 | 171.8 |
| Breakout_current | **0.12** | 11.9 | -18.9 | 18.1 |
| Retest_50_15 | **10.62** | 32.2 | -7.7 | 161.7 |
| Retest_current | **0.28** | 11.0 | -20.1 | 19.5 |

What happened to the breakouts that waited for a retest. **Missed** = never bought; the average is what buying them at the breakout would have made, so a positive number is the cost of waiting.

| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |
|---|---|---|---|---|---|---|
| Retest_50_15 | 481 | 52 | 179 | 121 | 75 / 183 | 11.36 |
| Retest_current | 476 | 141 | 181 | 133 | 61 / 213 | 0.46 |

Variant settings:

- **Breakout_50_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}}`
- **Breakout_current**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}}`
- **Retest_50_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}}`
- **Retest_current**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}}`

Index members with price data, % by year (the rest left the market and is missing): 2016: 87.1, 2017: 89.1, 2018: 91.1, 2019: 93.2, 2020: 95.7, 2021: 95.9, 2022: 96.8, 2023: 98.3, 2024: 98.7, 2025: 99.1, 2026: 99.2

## Buy-the-dip rules (2016-12-28 to 2026-12-28)

All per-trade figures are after costs. No stoploss unless the variant sets one.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Selective7_current | 1223 | 67.3 | **0.96** | 4.26 | -5.83 | -52.3 | 9.4 | 0.92 (68.2) | 1.01 (66.1) | **14.7** | -33.9 | 45.1 |
| Selective7_only_50_15 | 149 | 38.9 | **10.09** | 49.96 | -15.33 | -17.0 | 132.8 | 7.15 (34.6) | 13.32 (43.7) | **14.4** | -30.6 | 83.1 |
| Double7_current | 2621 | 65.9 | **0.54** | 3.6 | -5.39 | -62.3 | 9.2 | 0.49 (66.5) | 0.58 (65.3) | **12.4** | -44.4 | 94.8 |
| Double7_only_50_15 | 169 | 39.1 | **9.94** | 49.68 | -15.53 | -28.1 | 134.2 | 14.37 (45.7) | 4.39 (30.7) | **15.6** | -35.7 | 93.2 |

## Monthly momentum rotation (2017-01-02 to 2026-12-28)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| Momentum_current | **19.7** | 17.1 | -27.0 | -18.8 | 1.16 | 25.8 | 48.9 |
| Momentum_current_plus_50_15 | **17.3** | 15.0 | -26.8 | -19.2 | 1.15 | 25.8 | 49.6 |
| Momentum_only_50_15 | **17.4** | 16.1 | -29.0 | -15.2 | 1.08 | 0.0 | 25.5 |
| All_stocks_equal_weight | **15.4** | 18.4 | -45.9 | -12.5 | 0.84 | 0.0 | 22.4 |
| nifty50 (buy & hold) | **12.0** | 16.2 | -38.4 | -2.8 | 0.74 | – | – |
| nifty500 (buy & hold) | **13.0** | 16.1 | -38.3 | -3.4 | 0.81 | – | – |

Per trade, after costs (a trade runs from the first buy to the full exit):

| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |
|---|---|---|---|---|---|---|---|---|---|
| Momentum_current | 818 | **53.1** | 5.47 | 18.72 | -9.51 | -47.5 | 66.7 | 52.0 / 54.2 | {'rank': 518, 'cash rule': 300} |
| Momentum_current_plus_50_15 | 1021 | **49.9** | 4.48 | 19.38 | -10.33 | -21.3 | 49.6 | 50.4 / 49.3 | {'rank': 402, 'cash rule': 252, 'stoploss': 244, 'target': 123} |
| Momentum_only_50_15 | 627 | **39.7** | 7.8 | 42.12 | -14.8 | -56.5 | 99.2 | 46.1 / 33.6 | {'stoploss': 344, 'target': 197, 'rank': 86} |
| All_stocks_equal_weight | 1967 | **40.5** | -1.02 | 13.83 | -11.11 | -78.3 | 104.7 | 41.6 / 39.7 | {'rank': 1967} |

Calendar-year returns (%):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum_current | 38.9 | -18.8 | 1.5 | 34.6 | 83.7 | 10.6 | 39.0 | 24.0 | 7.3 | 4.5 |
| Momentum_current_plus_50_15 | 34.9 | -19.2 | 2.2 | 31.6 | 77.4 | 10.2 | 35.3 | 10.7 | 7.9 | 6.1 |
| Momentum_only_50_15 | 51.4 | -15.2 | 14.8 | 35.3 | 50.5 | 1.3 | 54.1 | 6.6 | -9.7 | 10.2 |
| All_stocks_equal_weight | 43.1 | -12.5 | -0.4 | 23.3 | 44.0 | 1.8 | 43.4 | 23.1 | 2.7 | 2.2 |
| nifty50 B&H | 28.7 | 3.2 | 12.0 | 14.9 | 24.1 | 4.3 | 20.0 | 8.8 | 10.5 | -2.8 |
| nifty500 B&H | 35.5 | -3.4 | 7.7 | 16.7 | 30.2 | 3.0 | 25.8 | 15.2 | 6.7 | -0.6 |

Variant settings:

- **Momentum_current**: `{"momentum": {"members_only": true}}`
- **Momentum_current_plus_50_15**: `{"momentum": {"members_only": true, "target_pct": 50, "stoploss_pct": 15}}`
- **Momentum_only_50_15**: `{"momentum": {"members_only": true, "target_pct": 50, "stoploss_pct": 15, "exit_rank": 1000000, "regime_filter": false}}`
- **All_stocks_equal_weight**: `{"momentum": {"members_only": true, "top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`

## Read with care

- **Survivorship bias:** the `members` variants use the real past index lists; the others use today's members for the whole period, which flatters them.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
