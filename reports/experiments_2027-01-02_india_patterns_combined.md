# Strategy experiments (2027-01-02)

985 stocks, data period 12y. Same prices for every variant.

## Swing variants (2017-01-02 to 2026-12-31)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| Breakout_15_5 | 245 | 26.9 | 2.96 | -1.06 | **0.024** | 0.316 (117) | -0.244 (128) | 1.03 | 11.9 | -18.9 |
| Patterns_15_5 | 91 | 29.7 | 2.99 | -1.06 | **0.145** | 0.349 (43) | -0.038 (48) | 1.2 | 6.6 | -10.7 |
| Breakout_or_pattern_15_5 | 285 | 26.7 | 2.97 | -1.06 | **0.015** | 0.286 (138) | -0.238 (147) | 1.02 | 7.5 | -22.9 |
| Breakout_with_pattern_15_5 | 39 | 33.3 | 2.99 | -1.05 | **0.298** | 0.55 (15) | 0.141 (24) | 1.43 | 9.9 | -4.8 |
| Patterns_retest_15_5 | 31 | 22.6 | 2.98 | -1.05 | **-0.14** | -0.161 (18) | -0.111 (13) | 0.83 | -5.0 | -9.2 |
| Patterns_top50_15_5 | 69 | 30.4 | 3.01 | -1.06 | **0.178** | 0.212 (35) | 0.143 (34) | 1.24 | 11.2 | -6.4 |
| Breakout_15_5_all | 330 | 28.2 | 2.96 | -1.06 | **0.074** | 0.293 (146) | -0.099 (184) | 1.1 | 29.0 | -22.3 |
| Breakout_or_pattern_15_5_all | 389 | 28.3 | 2.96 | -1.06 | **0.079** | 0.3 (175) | -0.102 (214) | 1.1 | 27.4 | -29.7 |
| Breakout_with_pattern_15_5_all | 39 | 33.3 | 2.99 | -1.05 | **0.298** | 0.55 (15) | 0.141 (24) | 1.43 | 9.9 | -4.8 |
| Patterns_retest_15_5_all | 31 | 22.6 | 2.98 | -1.05 | **-0.14** | -0.161 (18) | -0.111 (13) | 0.83 | -5.0 | -9.2 |
| Patterns_top50_15_5_all | 69 | 30.4 | 3.01 | -1.06 | **0.178** | 0.212 (35) | 0.143 (34) | 1.24 | 11.2 | -6.4 |
| Breakout_50_15 | 56 | 48.2 | 3.33 | -1.02 | **1.073** | 1.011 (32) | 1.156 (24) | 3.03 | 42.1 | -6.7 |
| Patterns_50_15 | 53 | 45.3 | 3.32 | -1.04 | **0.937** | 1.399 (25) | 0.524 (28) | 2.65 | 34.3 | -5.8 |
| Breakout_or_pattern_50_15 | 57 | 45.6 | 3.32 | -1.03 | **0.957** | 1.083 (33) | 0.783 (24) | 2.72 | 38.4 | -6.1 |
| Breakout_with_pattern_50_15 | 33 | 42.4 | 3.32 | -1.02 | **0.821** | 0.649 (13) | 0.933 (20) | 2.4 | 17.3 | -5.1 |
| Patterns_retest_50_15 | 26 | 46.2 | 3.32 | -1.03 | **0.974** | 0.87 (16) | 1.141 (10) | 2.75 | 22.4 | -3.1 |
| Patterns_top50_50_15 | 44 | 45.5 | 3.32 | -1.04 | **0.945** | 1.25 (19) | 0.714 (25) | 2.67 | 31.6 | -4.1 |
| Breakout_50_15_all | 267 | 40.1 | 3.32 | -1.03 | **0.716** | 0.611 (127) | 0.811 (140) | 2.16 | 162.0 | -20.4 |
| Breakout_or_pattern_50_15_all | 308 | 39.3 | 3.32 | -1.03 | **0.68** | 0.694 (146) | 0.668 (162) | 2.09 | 168.5 | -26.2 |
| Breakout_with_pattern_50_15_all | 36 | 41.7 | 3.32 | -1.02 | **0.789** | 0.427 (15) | 1.047 (21) | 2.33 | 17.9 | -6.1 |
| Patterns_retest_50_15_all | 28 | 46.4 | 3.32 | -1.03 | **0.989** | 0.759 (17) | 1.344 (11) | 2.79 | 25.2 | -3.6 |
| Patterns_top50_50_15_all | 61 | 39.3 | 3.32 | -1.03 | **0.682** | 0.735 (32) | 0.623 (29) | 2.09 | 29.2 | -7.6 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| Breakout_15_5 | **0.12** | 11.9 | -18.9 | 18.1 |
| Patterns_15_5 | **0.73** | 6.6 | -10.7 | 12.7 |
| Breakout_or_pattern_15_5 | **0.08** | 7.5 | -22.9 | 16.2 |
| Breakout_with_pattern_15_5 | **1.49** | 9.9 | -4.8 | 20.3 |
| Patterns_retest_15_5 | **-0.7** | -5.0 | -9.2 | 12.8 |
| Patterns_top50_15_5 | **0.89** | 11.2 | -6.4 | 12.5 |
| Breakout_15_5_all | **0.37** | 29.0 | -22.3 | 21.0 |
| Breakout_or_pattern_15_5_all | **0.39** | 27.4 | -29.7 | 19.3 |
| Breakout_with_pattern_15_5_all | **1.49** | 9.9 | -4.8 | 20.3 |
| Patterns_retest_15_5_all | **-0.7** | -5.0 | -9.2 | 12.8 |
| Patterns_top50_15_5_all | **0.89** | 11.2 | -6.4 | 12.5 |
| Breakout_50_15 | **16.1** | 42.1 | -6.7 | 171.8 |
| Patterns_50_15 | **14.05** | 34.3 | -5.8 | 145.5 |
| Breakout_or_pattern_50_15 | **14.36** | 38.4 | -6.1 | 169.6 |
| Breakout_with_pattern_50_15 | **12.32** | 17.3 | -5.1 | 159.0 |
| Patterns_retest_50_15 | **14.61** | 22.4 | -3.1 | 141.4 |
| Patterns_top50_50_15 | **14.18** | 31.6 | -4.1 | 154.4 |
| Breakout_50_15_all | **10.74** | 162.0 | -20.3 | 128.1 |
| Breakout_or_pattern_50_15_all | **10.2** | 168.5 | -26.2 | 126.2 |
| Breakout_with_pattern_50_15_all | **11.83** | 17.9 | -6.1 | 149.7 |
| Patterns_retest_50_15_all | **14.83** | 25.2 | -3.6 | 139.2 |
| Patterns_top50_50_15_all | **10.23** | 29.2 | -7.6 | 138.8 |

What happened to the breakouts that waited for a retest. **Missed** = never bought; the average is what buying them at the breakout would have made, so a positive number is the cost of waiting.

| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |
|---|---|---|---|---|---|---|
| Patterns_retest_15_5 | 126 | 34 | 52 | 36 | 17 / 64 | 0.08 |
| Patterns_retest_15_5_all | 126 | 35 | 52 | 36 | 17 / 64 | 0.08 |
| Patterns_retest_50_15 | 125 | 31 | 51 | 36 | 20 / 63 | 5.24 |
| Patterns_retest_50_15_all | 125 | 34 | 52 | 36 | 20 / 63 | 5.24 |

Variant settings:

- **Breakout_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}}`
- **Patterns_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`
- **Breakout_or_pattern_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`
- **Breakout_with_pattern_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"patterns": {"enabled": true, "role": "confirm", "kinds": ["cup", "flag", "vcp"]}}}`
- **Patterns_retest_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "entry": {"mode": "retest"}}`
- **Patterns_top50_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "rs": {"momentum_top_n": 50}}`
- **Breakout_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_or_pattern_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_with_pattern_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"patterns": {"enabled": true, "role": "confirm", "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_retest_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "entry": {"mode": "retest"}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_top50_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "rs": {"momentum_top_n": 50}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}}`
- **Patterns_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`
- **Breakout_or_pattern_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`
- **Breakout_with_pattern_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"patterns": {"enabled": true, "role": "confirm", "kinds": ["cup", "flag", "vcp"]}}}`
- **Patterns_retest_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "entry": {"mode": "retest"}}`
- **Patterns_top50_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "rs": {"momentum_top_n": 50}}`
- **Breakout_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_or_pattern_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_with_pattern_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"patterns": {"enabled": true, "role": "confirm", "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_retest_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "entry": {"mode": "retest"}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_top50_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "rs": {"momentum_top_n": 50}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`

## Pass check

Average % per trade after costs, open trades at their last price. To pass: enough trades, profitable in both halves, and better than the baseline.

| Variant | Trades | Win % | Avg % | 1st half | 2nd half | Baseline avg % | Result |
|---|---|---|---|---|---|---|---|
| Breakout_or_pattern_15_5_all | 393 | 28.3 | **0.43** | 1.5 | -0.42 | 0.4 | FAIL: not profitable in both halves |
| Breakout_with_pattern_15_5_all | 41 | 33.3 | **1.57** | 2.75 | 0.89 | 0.4 | FAIL: only 41 trades |
| Patterns_retest_15_5_all | 35 | 22.6 | **-0.23** | -0.81 | 0.37 | 0.4 | FAIL: only 35 trades, not profitable in both halves, no better than Breakout_15_5_all |
| Patterns_top50_15_5_all | 71 | 30.4 | **0.99** | 1.06 | 0.93 | 0.4 | FAIL: only 71 trades |
| Breakout_or_pattern_50_15_all | 340 | 39.3 | **10.09** | 10.41 | 9.84 | 10.63 | FAIL: no better than Breakout_50_15_all |
| Breakout_with_pattern_50_15_all | 41 | 41.7 | **10.57** | 6.41 | 12.97 | 10.63 | FAIL: only 41 trades, no better than Breakout_50_15_all |
| Patterns_retest_50_15_all | 34 | 46.4 | **12.56** | 11.38 | 13.74 | 10.63 | FAIL: only 34 trades |
| Patterns_top50_50_15_all | 67 | 39.3 | **9.41** | 11.03 | 7.92 | 10.63 | FAIL: only 67 trades, no better than Breakout_50_15_all |

## Account result

Real account with a limited number of slots, after costs, idle cash earning interest.

| Variant | Return % a year | Max DD % (closed trades) |
|---|---|---|
| Breakout_15_5 | **4.1** | -17.6 |
| Patterns_15_5 | **6.8** | -10.6 |
| Breakout_or_pattern_15_5 | **3.8** | -20.0 |
| Breakout_with_pattern_15_5 | **6.9** | -2.0 |
| Patterns_retest_15_5 | **5.5** | -5.4 |
| Patterns_top50_15_5 | **6.9** | -7.6 |
| Breakout_50_15 | **16.3** | -26.3 |
| Patterns_50_15 | **14.5** | -23.0 |
| Breakout_or_pattern_50_15 | **14.4** | -20.7 |
| Breakout_with_pattern_50_15 | **9.6** | -10.4 |
| Patterns_retest_50_15 | **10.9** | -6.8 |
| Patterns_top50_50_15 | **13.0** | -17.0 |

## Half the money in each

Evened out monthly, month-end values, no cost for evening out. A blend helps only if it beats the better half on return, or loses clearly less at its worst.

| Blend | 1st alone: % a year (max DD) | 2nd alone: % a year (max DD) | Together: % a year (max DD) | Correlation |
|---|---|---|---|---|
| Patterns_15_5 + Selective7 | 6.7 (-11.2) | 14.3 (-25.1) | **10.7 (-13.2)** | 0.21 |
| Patterns_15_5 + Momentum | 6.9 (-11.2) | 19.3 (-21.3) | **13.2 (-8.5)** | 0.25 |
| Breakout_15_5 + Selective7 | 3.9 (-16.1) | 14.3 (-25.1) | **9.3 (-11.9)** | 0.28 |
| Breakout_15_5 + Momentum | 3.5 (-16.1) | 19.3 (-21.3) | **11.4 (-13.3)** | 0.43 |
| Patterns_15_5 + Breakout_15_5 | 6.7 (-11.2) | 3.9 (-16.1) | **5.5 (-10.1)** | 0.4 |
| Patterns_50_15 + Selective7 | 15.2 (-29.6) | 14.3 (-25.1) | **15.0 (-22.0)** | 0.61 |
| Patterns_50_15 + Momentum | 15.1 (-29.6) | 19.3 (-21.3) | **17.5 (-18.1)** | 0.52 |
| Breakout_50_15 + Selective7 | 16.9 (-28.8) | 14.3 (-25.1) | **16.0 (-23.0)** | 0.46 |
| Breakout_50_15 + Momentum | 16.5 (-28.8) | 19.3 (-21.3) | **18.3 (-20.8)** | 0.54 |
| Patterns_50_15 + Breakout_50_15 | 15.2 (-29.6) | 16.9 (-28.8) | **16.4 (-22.9)** | 0.54 |

Index members with price data, % by year (the rest left the market and is missing): 2016: 87.1, 2017: 89.1, 2018: 91.1, 2019: 93.2, 2020: 95.7, 2021: 95.9, 2022: 96.8, 2023: 98.3, 2024: 98.7, 2025: 99.1, 2026: 99.2, 2027: 0.0

## Buy-the-dip rules (2017-01-02 to 2026-12-31)

All per-trade figures are after costs. No stoploss unless the variant sets one.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Selective7 | 1224 | 67.3 | **0.96** | 4.25 | -5.83 | -52.3 | 9.4 | 0.92 (68.2) | 1.01 (66.2) | **14.3** | -33.9 | 45.2 |

## Monthly momentum rotation (2017-02-01 to 2026-12-31)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| Momentum | **19.5** | 17.1 | -27.0 | -18.8 | 1.14 | 25.2 | 49.3 |
| nifty50 (buy & hold) | **11.4** | 16.2 | -38.4 | -3.1 | 0.7 | – | – |
| nifty500 (buy & hold) | **12.3** | 16.2 | -38.3 | -3.4 | 0.76 | – | – |

Per trade, after costs (a trade runs from the first buy to the full exit):

| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |
|---|---|---|---|---|---|---|---|---|---|
| Momentum | 818 | **53.1** | 5.47 | 18.72 | -9.51 | -47.5 | 66.7 | 51.7 / 54.5 | {'rank': 518, 'cash rule': 300} |

Calendar-year returns (%):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum | 35.5 | -18.8 | 1.5 | 34.6 | 83.7 | 10.6 | 39.0 | 24.0 | 7.3 | 3.7 |
| nifty50 B&H | 20.8 | 3.2 | 12.0 | 14.9 | 24.1 | 4.3 | 20.0 | 8.8 | 10.5 | -3.1 |
| nifty500 B&H | 26.3 | -3.4 | 7.7 | 16.7 | 30.2 | 3.0 | 25.8 | 15.2 | 6.7 | -1.0 |

Variant settings:

- **Momentum**: `{"momentum": {"members_only": true}}`

## Read with care

- **Survivorship bias:** the `members` variants use the real past index lists; the others use today's members for the whole period, which flatters them.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
