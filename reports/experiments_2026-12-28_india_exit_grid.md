# Strategy experiments (2026-12-28)

984 stocks, data period 12y. Same prices for every variant.

## Swing variants (2016-12-28 to 2026-12-28)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| Breakout_5pos_15_5 | 245 | 26.9 | 2.96 | -1.06 | **0.024** | 0.316 (117) | -0.244 (128) | 1.03 | 11.9 | -18.9 |
| Breakout_5pos_40_10 | 104 | 27.9 | 4.0 | -1.03 | **0.368** | 0.282 (57) | 0.474 (47) | 1.49 | 32.0 | -9.9 |
| Breakout_5pos_40_15 | 77 | 46.8 | 2.69 | -1.03 | **0.706** | 0.827 (40) | 0.576 (37) | 2.28 | 36.2 | -9.2 |
| Breakout_5pos_40_20 | 62 | 56.5 | 2.01 | -1.02 | **0.691** | 0.73 (33) | 0.647 (29) | 2.56 | 28.2 | -7.1 |
| Breakout_5pos_50_10 | 85 | 21.2 | 4.97 | -1.04 | **0.238** | 0.405 (50) | -0.001 (35) | 1.29 | 10.6 | -10.4 |
| Breakout_5pos_50_15 | 56 | 48.2 | 3.33 | -1.02 | **1.073** | 1.011 (32) | 1.156 (24) | 3.03 | 42.1 | -6.7 |
| Breakout_5pos_50_20 | 42 | 59.5 | 2.49 | -1.02 | **1.071** | 1.084 (25) | 1.052 (17) | 3.59 | 26.2 | -5.0 |
| Breakout_5pos_60_10 | 76 | 19.7 | 5.98 | -1.03 | **0.352** | 0.461 (47) | 0.176 (29) | 1.43 | 19.7 | -8.9 |
| Breakout_5pos_60_15 | 50 | 42.0 | 3.99 | -1.02 | **1.086** | 1.582 (25) | 0.59 (25) | 2.84 | 36.8 | -9.7 |
| Breakout_5pos_60_20 | 31 | 54.8 | 2.99 | -1.02 | **1.178** | 1.382 (20) | 0.806 (11) | 3.55 | 22.3 | -4.0 |
| Breakout_every_signal_15_5 | 330 | 28.2 | 2.96 | -1.06 | **0.074** | 0.293 (146) | -0.099 (184) | 1.1 | 29.0 | -22.3 |
| Breakout_every_signal_40_10 | 290 | 34.5 | 4.02 | -1.03 | **0.709** | 0.539 (134) | 0.854 (156) | 2.05 | 188.6 | -14.8 |
| Breakout_every_signal_40_15 | 277 | 45.5 | 2.68 | -1.03 | **0.658** | 0.576 (131) | 0.732 (146) | 2.17 | 156.5 | -13.7 |
| Breakout_every_signal_40_20 | 266 | 51.1 | 2.01 | -1.02 | **0.529** | 0.455 (129) | 0.598 (137) | 2.06 | 122.7 | -14.3 |
| Breakout_every_signal_50_10 | 282 | 29.8 | 4.98 | -1.03 | **0.759** | 0.588 (130) | 0.906 (152) | 2.05 | 199.3 | -18.6 |
| Breakout_every_signal_50_15 | 267 | 40.1 | 3.32 | -1.03 | **0.716** | 0.611 (127) | 0.811 (140) | 2.16 | 162.0 | -20.4 |
| Breakout_every_signal_50_20 | 255 | 45.5 | 2.49 | -1.02 | **0.578** | 0.469 (125) | 0.684 (130) | 2.04 | 124.4 | -20.7 |
| Breakout_every_signal_60_10 | 275 | 26.2 | 5.99 | -1.03 | **0.807** | 0.709 (129) | 0.894 (146) | 2.06 | 214.2 | -16.6 |
| Breakout_every_signal_60_15 | 259 | 35.5 | 3.99 | -1.03 | **0.755** | 0.719 (126) | 0.789 (133) | 2.14 | 170.6 | -19.0 |
| Breakout_every_signal_60_20 | 245 | 40.8 | 2.99 | -1.02 | **0.619** | 0.565 (124) | 0.675 (121) | 2.03 | 130.7 | -20.9 |
| Retest_5pos_15_5 | 138 | 27.5 | 2.99 | -1.06 | **0.057** | -0.085 (70) | 0.203 (68) | 1.07 | 11.0 | -20.1 |
| Retest_5pos_40_10 | 83 | 32.5 | 4.08 | -1.03 | **0.631** | 0.287 (47) | 1.081 (36) | 1.91 | 49.5 | -11.3 |
| Retest_5pos_40_15 | 60 | 46.7 | 2.7 | -1.03 | **0.713** | 0.451 (33) | 1.032 (27) | 2.3 | 36.9 | -5.1 |
| Retest_5pos_40_20 | 50 | 50.0 | 2.03 | -1.02 | **0.507** | 0.054 (26) | 0.998 (24) | 1.99 | 24.6 | -3.6 |
| Retest_5pos_50_10 | 74 | 27.0 | 5.03 | -1.03 | **0.607** | 0.308 (41) | 0.978 (33) | 1.81 | 48.7 | -13.1 |
| Retest_5pos_50_15 | 48 | 39.6 | 3.35 | -1.02 | **0.708** | 0.334 (26) | 1.151 (22) | 2.15 | 32.2 | -7.7 |
| Retest_5pos_50_20 | 42 | 40.5 | 2.52 | -1.02 | **0.411** | 0.001 (21) | 0.821 (21) | 1.67 | 20.5 | -5.6 |
| Retest_5pos_60_10 | 61 | 24.6 | 6.0 | -1.03 | **0.696** | 0.617 (34) | 0.795 (27) | 1.89 | 43.8 | -6.8 |
| Retest_5pos_60_15 | 50 | 34.0 | 4.0 | -1.02 | **0.686** | 0.09 (27) | 1.385 (23) | 2.02 | 31.5 | -7.7 |
| Retest_5pos_60_20 | 41 | 39.0 | 3.0 | -1.02 | **0.547** | 0.072 (22) | 1.097 (19) | 1.88 | 21.6 | -5.1 |
| Retest_every_signal_15_5 | 150 | 27.3 | 2.98 | -1.06 | **0.048** | -0.083 (74) | 0.177 (76) | 1.06 | 10.9 | -20.3 |
| Retest_every_signal_40_10 | 134 | 29.9 | 4.06 | -1.03 | **0.488** | 0.044 (67) | 0.932 (67) | 1.68 | 65.2 | -19.5 |
| Retest_every_signal_40_15 | 127 | 40.9 | 2.7 | -1.02 | **0.499** | 0.178 (65) | 0.835 (62) | 1.82 | 61.9 | -11.5 |
| Retest_every_signal_40_20 | 123 | 47.2 | 2.02 | -1.02 | **0.41** | 0.102 (65) | 0.756 (58) | 1.76 | 48.7 | -10.0 |
| Retest_every_signal_50_10 | 130 | 26.9 | 5.01 | -1.03 | **0.595** | 0.149 (67) | 1.069 (63) | 1.79 | 77.6 | -22.0 |
| Retest_every_signal_50_15 | 124 | 37.1 | 3.33 | -1.02 | **0.593** | 0.25 (65) | 0.97 (59) | 1.92 | 73.3 | -13.5 |
| Retest_every_signal_50_20 | 119 | 42.9 | 2.5 | -1.03 | **0.485** | 0.117 (65) | 0.928 (54) | 1.83 | 58.2 | -13.5 |
| Retest_every_signal_60_10 | 127 | 22.8 | 5.99 | -1.03 | **0.572** | 0.226 (67) | 0.957 (60) | 1.72 | 75.8 | -14.5 |
| Retest_every_signal_60_15 | 121 | 32.2 | 3.99 | -1.02 | **0.593** | 0.285 (65) | 0.952 (56) | 1.86 | 72.9 | -11.5 |
| Retest_every_signal_60_20 | 115 | 37.4 | 2.99 | -1.02 | **0.478** | 0.151 (65) | 0.903 (50) | 1.75 | 56.1 | -9.2 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| Breakout_5pos_15_5 | **0.12** | 11.9 | -18.9 | 18.1 |
| Breakout_5pos_40_10 | **3.68** | 32.0 | -9.9 | 82.0 |
| Breakout_5pos_40_15 | **10.59** | 36.3 | -9.2 | 120.8 |
| Breakout_5pos_40_20 | **13.82** | 28.1 | -7.1 | 148.4 |
| Breakout_5pos_50_10 | **2.38** | 10.6 | -10.4 | 102.4 |
| Breakout_5pos_50_15 | **16.1** | 42.1 | -6.7 | 171.8 |
| Breakout_5pos_50_20 | **21.41** | 26.2 | -5.0 | 227.2 |
| Breakout_5pos_60_10 | **3.52** | 19.7 | -8.9 | 120.1 |
| Breakout_5pos_60_15 | **16.3** | 36.8 | -9.7 | 174.7 |
| Breakout_5pos_60_20 | **23.54** | 22.3 | -4.1 | 256.4 |
| Breakout_every_signal_15_5 | **0.37** | 29.0 | -22.3 | 21.0 |
| Breakout_every_signal_40_10 | **7.09** | 188.6 | -14.8 | 81.9 |
| Breakout_every_signal_40_15 | **9.87** | 156.6 | -13.7 | 110.6 |
| Breakout_every_signal_40_20 | **10.57** | 122.6 | -14.3 | 130.9 |
| Breakout_every_signal_50_10 | **7.59** | 199.3 | -18.6 | 96.2 |
| Breakout_every_signal_50_15 | **10.74** | 162.0 | -20.3 | 128.1 |
| Breakout_every_signal_50_20 | **11.56** | 124.3 | -20.7 | 154.5 |
| Breakout_every_signal_60_10 | **8.07** | 214.2 | -16.6 | 110.8 |
| Breakout_every_signal_60_15 | **11.33** | 170.6 | -19.0 | 149.3 |
| Breakout_every_signal_60_20 | **12.38** | 130.6 | -20.9 | 177.7 |
| Retest_5pos_15_5 | **0.28** | 11.0 | -20.1 | 19.5 |
| Retest_5pos_40_10 | **6.31** | 49.5 | -11.3 | 79.1 |
| Retest_5pos_40_15 | **10.69** | 36.9 | -5.1 | 124.2 |
| Retest_5pos_40_20 | **10.14** | 24.6 | -3.6 | 166.7 |
| Retest_5pos_50_10 | **6.07** | 48.7 | -13.1 | 87.3 |
| Retest_5pos_50_15 | **10.62** | 32.2 | -7.7 | 161.7 |
| Retest_5pos_50_20 | **8.21** | 20.5 | -5.6 | 211.6 |
| Retest_5pos_60_10 | **6.96** | 43.8 | -6.8 | 109.4 |
| Retest_5pos_60_15 | **10.29** | 31.5 | -7.7 | 156.6 |
| Retest_5pos_60_20 | **10.94** | 21.6 | -5.1 | 217.2 |
| Retest_every_signal_15_5 | **0.24** | 10.9 | -20.3 | 20.3 |
| Retest_every_signal_40_10 | **4.88** | 65.2 | -19.5 | 81.7 |
| Retest_every_signal_40_15 | **7.49** | 61.9 | -11.5 | 126.0 |
| Retest_every_signal_40_20 | **8.2** | 48.6 | -10.1 | 161.7 |
| Retest_every_signal_50_10 | **5.95** | 77.6 | -22.0 | 79.9 |
| Retest_every_signal_50_15 | **8.89** | 73.3 | -13.5 | 131.7 |
| Retest_every_signal_50_20 | **9.69** | 58.2 | -13.6 | 174.6 |
| Retest_every_signal_60_10 | **5.72** | 75.8 | -14.5 | 88.6 |
| Retest_every_signal_60_15 | **8.91** | 72.9 | -11.5 | 149.2 |
| Retest_every_signal_60_20 | **9.56** | 56.1 | -9.2 | 195.6 |

What happened to the breakouts that waited for a retest. **Missed** = never bought; the average is what buying them at the breakout would have made, so a positive number is the cost of waiting.

| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |
|---|---|---|---|---|---|---|
| Retest_5pos_15_5 | 475 | 141 | 180 | 133 | 61 / 213 | 0.46 |
| Retest_5pos_40_10 | 475 | 87 | 176 | 129 | 68 / 198 | 6.95 |
| Retest_5pos_40_15 | 481 | 64 | 177 | 126 | 90 / 188 | 11.18 |
| Retest_5pos_40_20 | 484 | 55 | 177 | 126 | 98 / 179 | 12.73 |
| Retest_5pos_50_10 | 476 | 78 | 177 | 125 | 56 / 196 | 6.84 |
| Retest_5pos_50_15 | 480 | 52 | 178 | 121 | 75 / 183 | 11.36 |
| Retest_5pos_50_20 | 486 | 47 | 179 | 125 | 83 / 177 | 12.58 |
| Retest_5pos_60_10 | 480 | 65 | 178 | 125 | 50 / 191 | 8.07 |
| Retest_5pos_60_15 | 481 | 54 | 179 | 123 | 70 / 181 | 13.72 |
| Retest_5pos_60_20 | 483 | 46 | 177 | 126 | 77 / 171 | 15.8 |
| Retest_every_signal_15_5 | 472 | 154 | 180 | 134 | 60 / 213 | 0.36 |
| Retest_every_signal_40_10 | 449 | 144 | 172 | 130 | 70 / 198 | 7.45 |
| Retest_every_signal_40_15 | 439 | 140 | 170 | 126 | 90 / 189 | 10.98 |
| Retest_every_signal_40_20 | 435 | 140 | 169 | 123 | 96 / 180 | 11.87 |
| Retest_every_signal_50_10 | 448 | 143 | 171 | 130 | 59 / 198 | 7.58 |
| Retest_every_signal_50_15 | 438 | 139 | 169 | 126 | 77 / 187 | 11.43 |
| Retest_every_signal_50_20 | 432 | 138 | 167 | 123 | 83 / 177 | 12.58 |
| Retest_every_signal_60_10 | 447 | 142 | 171 | 130 | 52 / 196 | 8.31 |
| Retest_every_signal_60_15 | 437 | 138 | 169 | 126 | 70 / 184 | 13.22 |
| Retest_every_signal_60_20 | 431 | 137 | 167 | 123 | 76 / 173 | 14.93 |

Variant settings:

- **Breakout_5pos_15_5**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_40_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 10}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_40_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 15}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_40_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 20}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_50_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 10}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_50_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_50_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 20}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_60_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 10}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_60_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 15}, "sizing": {"max_open_positions": 5}}`
- **Breakout_5pos_60_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 20}, "sizing": {"max_open_positions": 5}}`
- **Breakout_every_signal_15_5**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_40_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 10}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_40_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 15}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_40_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 20}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_50_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 10}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_50_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_50_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 20}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_60_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 10}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_60_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 15}, "sizing": {"max_open_positions": 1000}}`
- **Breakout_every_signal_60_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "breakout"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 20}, "sizing": {"max_open_positions": 1000}}`
- **Retest_5pos_15_5**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_40_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 10}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_40_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 15}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_40_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 20}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_50_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 10}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_50_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_50_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 20}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_60_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 10}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_60_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 15}, "sizing": {"max_open_positions": 5}}`
- **Retest_5pos_60_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 20}, "sizing": {"max_open_positions": 5}}`
- **Retest_every_signal_15_5**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_40_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 10}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_40_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 15}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_40_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 40, "stoploss_pct": 20}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_50_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 10}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_50_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_50_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 20}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_60_10**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 10}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_60_15**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 15}, "sizing": {"max_open_positions": 1000}}`
- **Retest_every_signal_60_20**: `{"backtest": {"stocks": "members"}, "entry": {"mode": "retest"}, "exits": {"mode": "fixed", "target_pct": 60, "stoploss_pct": 20}, "sizing": {"max_open_positions": 1000}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
