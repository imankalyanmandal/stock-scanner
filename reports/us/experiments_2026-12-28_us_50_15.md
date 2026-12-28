# Strategy experiments (2026-12-28)

518 stocks, data period 12y. Same prices for every variant.

## Swing variants (2016-12-28 to 2026-12-24)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| Breakout_50_15 | 41 | 29.3 | 3.31 | -1.04 | **0.231** | 0.203 (21) | 0.261 (20) | 1.31 | 3.1 | -9.2 |
| Breakout_current | 77 | 35.1 | 3.01 | -1.09 | **0.349** | 0.606 (41) | 0.056 (36) | 1.49 | 13.3 | -7.9 |
| Retest_50_15 | 36 | 33.3 | 3.31 | -1.06 | **0.399** | 0.345 (22) | 0.483 (14) | 1.57 | 0.7 | -6.8 |
| Retest_current | 62 | 33.9 | 3.01 | -1.12 | **0.28** | 0.315 (37) | 0.228 (25) | 1.38 | 1.5 | -15.4 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| Breakout_50_15 | **3.47** | 3.1 | -9.2 | 258.0 |
| Breakout_current | **3.49** | 13.3 | -7.9 | 128.3 |
| Retest_50_15 | **5.98** | 0.7 | -6.8 | 252.3 |
| Retest_current | **2.8** | 1.5 | -15.4 | 144.7 |

What happened to the breakouts that waited for a retest. **Missed** = never bought; the average is what buying them at the breakout would have made, so a positive number is the cost of waiting.

| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |
|---|---|---|---|---|---|---|
| Retest_50_15 | 465 | 40 | 181 | 100 | 51 / 158 | 5.47 |
| Retest_current | 455 | 64 | 179 | 96 | 50 / 162 | 1.89 |

Variant settings:

- **Breakout_50_15**: `{"backtest": {"stocks": "joined"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}}`
- **Breakout_current**: `{"backtest": {"stocks": "joined"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}}`
- **Retest_50_15**: `{"backtest": {"stocks": "joined"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}}`
- **Retest_current**: `{"backtest": {"stocks": "joined"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}}`

## Buy-the-dip rules (2016-12-28 to 2026-12-24)

All per-trade figures are after costs. No stoploss unless the variant sets one.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Selective7_current | 1126 | 65.0 | **0.58** | 3.25 | -4.39 | -36.1 | 8.8 | 0.41 (65.4) | 0.76 (64.6) | **7.4** | -18.8 | 38.6 |
| Selective7_only_50_15 | 97 | 38.1 | **9.15** | 49.74 | -15.88 | -23.3 | 216.1 | 11.32 (41.7) | 7.02 (34.7) | **8.7** | -27.1 | 89.3 |
| Double7_current | 2733 | 63.0 | **0.11** | 2.74 | -4.36 | -53.3 | 9.0 | 0.23 (64.8) | -0.02 (61.1) | **1.9** | -39.2 | 95.8 |
| Double7_only_50_15 | 124 | 35.5 | **7.53** | 49.64 | -15.62 | -19.2 | 189.0 | 8.69 (37.3) | 6.18 (33.3) | **7.7** | -38.4 | 96.6 |

## Monthly momentum rotation (2017-01-03 to 2026-12-24)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| Momentum_current | **8.4** | 18.4 | -29.0 | -13.5 | 0.45 | 18.3 | 56.1 |
| Momentum_current_plus_50_15 | **7.0** | 16.2 | -22.1 | -14.8 | 0.43 | 18.3 | 56.1 |
| Momentum_only_50_15 | **12.0** | 15.6 | -25.9 | -12.5 | 0.77 | 0.0 | 15.5 |
| All_stocks_equal_weight | **13.8** | 18.1 | -38.3 | -9.9 | 0.76 | 0.0 | 9.3 |
| sp500 (buy & hold) | **12.7** | 18.4 | -33.9 | -19.4 | 0.69 | – | – |
| nasdaq100 (buy & hold) | **19.1** | 23.3 | -35.6 | -33.0 | 0.82 | – | – |

Per trade, after costs (a trade runs from the first buy to the full exit):

| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |
|---|---|---|---|---|---|---|---|---|---|
| Momentum_current | 979 | **46.0** | 2.35 | 13.29 | -6.96 | -40.1 | 62.9 | 50.6 / 41.6 | {'rank': 679, 'cash rule': 300} |
| Momentum_current_plus_50_15 | 1101 | **44.8** | 1.92 | 14.05 | -7.92 | -31.3 | 53.5 | 50.1 / 40.2 | {'rank': 605, 'cash rule': 254, 'stoploss': 170, 'target': 72} |
| Momentum_only_50_15 | 360 | **40.0** | 8.99 | 46.35 | -15.91 | -30.4 | 181.6 | 41.2 / 39.0 | {'stoploss': 215, 'target': 133, 'rank': 12} |
| All_stocks_equal_weight | 605 | **55.2** | 0.73 | 9.94 | -10.63 | -86.9 | 134.1 | 57.5 / 49.1 | {'rank': 605} |

Calendar-year returns (%):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum_current | 22.6 | 1.1 | 2.2 | 15.8 | 22.8 | -13.5 | -1.7 | 19.4 | 19.2 | 2.2 |
| Momentum_current_plus_50_15 | 21.1 | 0.9 | 1.9 | 15.4 | 21.7 | -14.8 | -2.8 | 12.6 | 18.0 | 2.0 |
| Momentum_only_50_15 | 24.3 | -12.5 | 27.5 | 9.2 | 23.5 | -2.8 | 0.6 | 18.3 | 13.7 | 26.4 |
| All_stocks_equal_weight | 22.9 | -4.9 | 32.0 | 12.6 | 31.1 | -9.9 | 17.5 | 14.7 | 13.0 | 16.0 |
| sp500 B&H | 18.4 | -6.2 | 28.9 | 16.3 | 26.9 | -19.4 | 24.2 | 23.3 | 16.4 | 8.6 |
| nasdaq100 B&H | 30.2 | -1.0 | 38.0 | 47.6 | 26.6 | -33.0 | 53.8 | 24.9 | 20.2 | 10.9 |

Variant settings:

- **Momentum_current**: `{"momentum": {"joined_only": true}}`
- **Momentum_current_plus_50_15**: `{"momentum": {"joined_only": true, "target_pct": 50, "stoploss_pct": 15}}`
- **Momentum_only_50_15**: `{"momentum": {"joined_only": true, "target_pct": 50, "stoploss_pct": 15, "exit_rank": 1000000, "regime_filter": false}}`
- **All_stocks_equal_weight**: `{"momentum": {"joined_only": true, "top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
