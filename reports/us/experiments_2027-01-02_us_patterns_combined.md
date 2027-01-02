# Strategy experiments (2027-01-02)

518 stocks, data period 12y. Same prices for every variant.

## Swing variants (2017-01-03 to 2026-12-31)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| Breakout_30_10 | 77 | 35.1 | 3.01 | -1.09 | **0.349** | 0.606 (41) | 0.056 (36) | 1.49 | 14.7 | -7.9 |
| Patterns_30_10 | 27 | 40.7 | 2.95 | -1.07 | **0.567** | 0.369 (14) | 0.78 (13) | 1.89 | 10.4 | -3.1 |
| Breakout_or_pattern_30_10 | 79 | 35.4 | 3.01 | -1.09 | **0.366** | 0.474 (42) | 0.243 (37) | 1.52 | 13.5 | -13.5 |
| Breakout_with_pattern_30_10 | 13 | 53.8 | 3.1 | -1.12 | **1.149** | 0.951 (6) | 1.319 (7) | 3.21 | 12.3 | -2.1 |
| Patterns_retest_30_10 | 17 | 47.1 | 3.04 | -1.07 | **0.863** | 0.932 (10) | 0.764 (7) | 2.52 | 13.0 | -2.6 |
| Patterns_top50_30_10 | 6 | 33.3 | 2.95 | -1.07 | **0.269** | -1.146 (1) | 0.552 (5) | 1.38 | 0.1 | -2.1 |
| Breakout_30_10_all | 264 | 33.0 | 3.02 | -1.08 | **0.27** | 0.099 (139) | 0.461 (125) | 1.37 | 48.8 | -45.6 |
| Breakout_or_pattern_30_10_all | 280 | 33.2 | 3.01 | -1.08 | **0.281** | 0.09 (147) | 0.492 (133) | 1.39 | 53.8 | -48.1 |
| Breakout_with_pattern_30_10_all | 13 | 53.8 | 3.1 | -1.12 | **1.149** | 0.951 (6) | 1.319 (7) | 3.21 | 12.3 | -2.1 |
| Patterns_retest_30_10_all | 17 | 47.1 | 3.04 | -1.07 | **0.863** | 0.932 (10) | 0.764 (7) | 2.52 | 13.0 | -2.6 |
| Patterns_top50_30_10_all | 6 | 33.3 | 2.95 | -1.07 | **0.269** | -1.146 (1) | 0.552 (5) | 1.38 | 0.1 | -2.1 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| Breakout_30_10 | **3.49** | 14.7 | -7.9 | 128.3 |
| Patterns_30_10 | **5.67** | 10.4 | -3.1 | 128.7 |
| Breakout_or_pattern_30_10 | **3.66** | 13.5 | -13.5 | 123.0 |
| Breakout_with_pattern_30_10 | **11.49** | 12.3 | -2.1 | 84.5 |
| Patterns_retest_30_10 | **8.63** | 13.0 | -2.6 | 115.9 |
| Patterns_top50_30_10 | **2.69** | 0.1 | -2.1 | 54.3 |
| Breakout_30_10_all | **2.7** | 48.8 | -45.6 | 113.9 |
| Breakout_or_pattern_30_10_all | **2.81** | 53.8 | -48.1 | 116.0 |
| Breakout_with_pattern_30_10_all | **11.49** | 12.3 | -2.1 | 84.5 |
| Patterns_retest_30_10_all | **8.63** | 13.0 | -2.6 | 115.9 |
| Patterns_top50_30_10_all | **2.69** | 0.1 | -2.1 | 54.3 |

What happened to the breakouts that waited for a retest. **Missed** = never bought; the average is what buying them at the breakout would have made, so a positive number is the cost of waiting.

| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |
|---|---|---|---|---|---|---|
| Patterns_retest_30_10 | 42 | 17 | 16 | 7 | 6 / 14 | 6.49 |
| Patterns_retest_30_10_all | 42 | 17 | 16 | 7 | 6 / 14 | 6.49 |

Variant settings:

- **Breakout_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}}`
- **Patterns_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`
- **Breakout_or_pattern_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`
- **Breakout_with_pattern_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"patterns": {"enabled": true, "role": "confirm", "kinds": ["cup", "flag", "vcp"]}}}`
- **Patterns_retest_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "entry": {"mode": "retest"}}`
- **Patterns_top50_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "rs": {"momentum_top_n": 50}}`
- **Breakout_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_or_pattern_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_with_pattern_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"patterns": {"enabled": true, "role": "confirm", "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_retest_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "entry": {"mode": "retest"}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_top50_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "rs": {"momentum_top_n": 50}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`

## Pass check

Average % per trade after costs, open trades at their last price. To pass: enough trades, profitable in both halves, and better than the baseline.

| Variant | Trades | Win % | Avg % | 1st half | 2nd half | Baseline avg % | Result |
|---|---|---|---|---|---|---|---|
| Breakout_or_pattern_30_10_all | 281 | 33.2 | **2.85** | 0.9 | 4.99 | 2.74 | PASS |
| Breakout_with_pattern_30_10_all | 13 | 53.8 | **11.49** | 9.51 | 13.19 | 2.74 | FAIL: only 13 trades |
| Patterns_retest_30_10_all | 17 | 47.1 | **8.63** | 9.32 | 7.64 | 2.74 | FAIL: only 17 trades |
| Patterns_top50_30_10_all | 6 | 33.3 | **2.69** | -11.46 | 5.52 | 2.74 | FAIL: only 6 trades, not profitable in both halves, no better than Breakout_30_10_all |

## Account result

Real account with a limited number of slots, after costs, idle cash earning interest.

| Variant | Return % a year | Max DD % (closed trades) |
|---|---|---|
| Breakout_30_10 | **4.2** | -17.4 |
| Patterns_30_10 | **4.2** | -5.4 |
| Breakout_or_pattern_30_10 | **4.6** | -24.0 |
| Breakout_with_pattern_30_10 | **4.7** | -2.8 |
| Patterns_retest_30_10 | **4.5** | -3.7 |
| Patterns_top50_30_10 | **2.2** | -1.5 |

## Half the money in each

Evened out monthly, month-end values, no cost for evening out. A blend helps only if it beats the better half on return, or loses clearly less at its worst.

| Blend | 1st alone: % a year (max DD) | 2nd alone: % a year (max DD) | Together: % a year (max DD) | Correlation |
|---|---|---|---|---|
| Patterns_30_10 + Selective7 | 4.2 (-8.6) | 7.3 (-12.9) | **5.9 (-10.0)** | 0.35 |
| Patterns_30_10 + Momentum | 4.2 (-8.6) | 7.6 (-22.5) | **6.2 (-10.9)** | 0.36 |
| Breakout_30_10 + Selective7 | 4.6 (-21.4) | 7.3 (-12.9) | **6.2 (-16.4)** | 0.42 |
| Breakout_30_10 + Momentum | 4.2 (-21.4) | 7.6 (-22.5) | **6.2 (-17.6)** | 0.46 |
| Patterns_30_10 + Breakout_30_10 | 4.2 (-8.6) | 4.6 (-21.4) | **4.6 (-13.2)** | 0.54 |

## Buy-the-dip rules (2017-01-03 to 2026-12-31)

All per-trade figures are after costs. No stoploss unless the variant sets one.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Selective7 | 1121 | 64.9 | **0.58** | 3.23 | -4.33 | -36.1 | 8.8 | 0.4 (65.3) | 0.76 (64.6) | **7.4** | -18.8 | 38.4 |

## Monthly momentum rotation (2017-02-01 to 2026-12-31)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| Momentum | **7.8** | 18.4 | -29.0 | -13.5 | 0.43 | 18.5 | 56.5 |
| sp500 (buy & hold) | **12.4** | 18.4 | -33.9 | -19.4 | 0.67 | – | – |
| nasdaq100 (buy & hold) | **18.3** | 23.4 | -35.6 | -33.0 | 0.78 | – | – |

Per trade, after costs (a trade runs from the first buy to the full exit):

| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |
|---|---|---|---|---|---|---|---|---|---|
| Momentum | 979 | **45.3** | 2.21 | 13.34 | -6.98 | -40.1 | 62.3 | 48.4 / 42.1 | {'rank': 679, 'cash rule': 300} |

Calendar-year returns (%):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum | 17.7 | 0.9 | 2.2 | 15.2 | 21.0 | -13.5 | -1.5 | 20.3 | 19.2 | 2.2 |
| sp500 B&H | 17.3 | -6.2 | 28.9 | 16.3 | 26.9 | -19.4 | 24.2 | 23.3 | 16.4 | 6.1 |
| nasdaq100 B&H | 24.1 | -1.0 | 38.0 | 47.6 | 26.6 | -33.0 | 53.8 | 24.9 | 20.2 | 8.0 |

Variant settings:

- **Momentum**: `{"momentum": {"joined_only": true}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
