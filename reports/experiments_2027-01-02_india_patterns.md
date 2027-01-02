# Strategy experiments (2027-01-02)

985 stocks, data period 12y. Same prices for every variant.

## Swing variants (2017-01-02 to 2026-12-31)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| Breakout_15_5_all | 330 | 28.2 | 2.96 | -1.06 | **0.074** | 0.293 (146) | -0.099 (184) | 1.1 | 29.0 | -22.3 |
| Cup_15_5_all | 6 | 33.3 | 2.95 | -1.05 | **0.283** | 1.617 (3) | -1.05 (3) | 1.4 | 0.8 | -2.6 |
| Flag_15_5_all | 39 | 33.3 | 2.99 | -1.05 | **0.298** | 0.003 (19) | 0.579 (20) | 1.43 | 6.4 | -8.9 |
| VCP_15_5_all | 56 | 30.4 | 2.99 | -1.06 | **0.167** | 0.557 (25) | -0.147 (31) | 1.23 | 8.0 | -7.4 |
| Patterns_15_5_all | 92 | 29.3 | 2.99 | -1.06 | **0.132** | 0.318 (44) | -0.038 (48) | 1.18 | 5.5 | -10.7 |
| Breakout_15_5 | 245 | 26.9 | 2.96 | -1.06 | **0.024** | 0.316 (117) | -0.244 (128) | 1.03 | 11.9 | -18.9 |
| Cup_15_5 | 6 | 33.3 | 2.95 | -1.05 | **0.283** | 1.617 (3) | -1.05 (3) | 1.4 | 0.8 | -2.6 |
| Flag_15_5 | 39 | 33.3 | 2.99 | -1.05 | **0.298** | 0.003 (19) | 0.579 (20) | 1.43 | 6.4 | -8.9 |
| VCP_15_5 | 56 | 30.4 | 2.99 | -1.06 | **0.167** | 0.557 (25) | -0.147 (31) | 1.23 | 8.0 | -7.4 |
| Patterns_15_5 | 91 | 29.7 | 2.99 | -1.06 | **0.145** | 0.349 (43) | -0.038 (48) | 1.2 | 6.6 | -10.7 |
| Breakout_50_15_all | 267 | 40.1 | 3.32 | -1.03 | **0.716** | 0.611 (127) | 0.811 (140) | 2.16 | 162.0 | -20.4 |
| Cup_50_15_all | 6 | 33.3 | 3.32 | -1.02 | **0.428** | 0.428 (3) | 0.428 (3) | 1.63 | 1.4 | -2.0 |
| Flag_50_15_all | 34 | 44.1 | 3.32 | -1.04 | **0.883** | 0.647 (18) | 1.148 (16) | 2.52 | 19.2 | -2.5 |
| VCP_50_15_all | 53 | 32.1 | 3.32 | -1.02 | **0.37** | 0.974 (24) | -0.13 (29) | 1.53 | 13.1 | -14.0 |
| Patterns_50_15_all | 83 | 37.3 | 3.32 | -1.03 | **0.595** | 0.773 (41) | 0.42 (42) | 1.92 | 32.0 | -8.6 |
| Breakout_50_15 | 56 | 48.2 | 3.33 | -1.02 | **1.073** | 1.011 (32) | 1.156 (24) | 3.03 | 42.1 | -6.7 |
| Cup_50_15 | 6 | 33.3 | 3.32 | -1.02 | **0.428** | 0.428 (3) | 0.428 (3) | 1.63 | 1.4 | -2.0 |
| Flag_50_15 | 31 | 45.2 | 3.32 | -1.04 | **0.928** | 0.647 (18) | 1.317 (13) | 2.63 | 17.9 | -2.5 |
| VCP_50_15 | 44 | 38.6 | 3.32 | -1.02 | **0.655** | 1.498 (19) | 0.015 (25) | 2.04 | 20.8 | -11.9 |
| Patterns_50_15 | 53 | 45.3 | 3.32 | -1.04 | **0.937** | 1.399 (25) | 0.524 (28) | 2.65 | 34.3 | -5.8 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| Breakout_15_5_all | **0.37** | 29.0 | -22.3 | 21.0 |
| Cup_15_5_all | **1.42** | 0.8 | -2.6 | 26.8 |
| Flag_15_5_all | **1.49** | 6.4 | -8.9 | 12.2 |
| VCP_15_5_all | **0.84** | 8.0 | -7.4 | 11.7 |
| Patterns_15_5_all | **0.66** | 5.5 | -10.7 | 12.6 |
| Breakout_15_5 | **0.12** | 11.9 | -18.9 | 18.1 |
| Cup_15_5 | **1.42** | 0.8 | -2.6 | 26.8 |
| Flag_15_5 | **1.49** | 6.4 | -8.9 | 12.2 |
| VCP_15_5 | **0.84** | 8.0 | -7.4 | 11.7 |
| Patterns_15_5 | **0.73** | 6.6 | -10.7 | 12.7 |
| Breakout_50_15_all | **10.74** | 162.0 | -20.3 | 128.1 |
| Cup_50_15_all | **6.42** | 1.4 | -2.0 | 157.0 |
| Flag_50_15_all | **13.24** | 19.2 | -2.5 | 122.4 |
| VCP_50_15_all | **5.55** | 13.1 | -14.0 | 139.3 |
| Patterns_50_15_all | **8.92** | 32.0 | -8.6 | 133.4 |
| Breakout_50_15 | **16.1** | 42.1 | -6.7 | 171.8 |
| Cup_50_15 | **6.42** | 1.4 | -2.0 | 157.0 |
| Flag_50_15 | **13.92** | 17.9 | -2.5 | 126.7 |
| VCP_50_15 | **9.83** | 20.8 | -11.9 | 142.3 |
| Patterns_50_15 | **14.05** | 34.3 | -5.8 | 145.5 |

Variant settings:

- **Breakout_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Cup_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Flag_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["flag"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **VCP_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_15_5_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}}`
- **Cup_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup"]}}}`
- **Flag_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["flag"]}}}`
- **VCP_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["vcp"]}}}`
- **Patterns_15_5**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 15, "stoploss_pct": 5}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`
- **Breakout_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Cup_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Flag_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["flag"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **VCP_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_50_15_all**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}}`
- **Cup_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup"]}}}`
- **Flag_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["flag"]}}}`
- **VCP_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["vcp"]}}}`
- **Patterns_50_15**: `{"backtest": {"stocks": "members"}, "exits": {"mode": "fixed", "target_pct": 50, "stoploss_pct": 15}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`

## Pass check

Average % per trade after costs, open trades at their last price. To pass: enough trades, profitable in both halves, and better than the baseline.

| Variant | Trades | Win % | Avg % | 1st half | 2nd half | Baseline avg % | Result |
|---|---|---|---|---|---|---|---|
| Cup_15_5_all | 6 | 33.3 | **1.42** | 8.08 | -5.25 | 0.4 | FAIL: only 6 trades, not profitable in both halves |
| Flag_15_5_all | 40 | 33.3 | **1.5** | 0.01 | 2.85 | 0.4 | FAIL: only 40 trades |
| VCP_15_5_all | 57 | 30.4 | **0.95** | 2.78 | -0.49 | 0.4 | FAIL: only 57 trades, not profitable in both halves |
| Patterns_15_5_all | 94 | 29.3 | **0.74** | 1.59 | -0.0 | 0.4 | FAIL: only 94 trades, not profitable in both halves |
| Cup_50_15_all | 6 | 33.3 | **6.42** | 6.42 | 6.42 | 10.63 | FAIL: only 6 trades, no better than Breakout_50_15_all |
| Flag_50_15_all | 39 | 44.1 | **11.52** | 9.71 | 13.07 | 10.63 | FAIL: only 39 trades |
| VCP_50_15_all | 54 | 32.1 | **5.58** | 14.61 | -1.64 | 10.63 | FAIL: only 54 trades, not profitable in both halves, no better than Breakout_50_15_all |
| Patterns_50_15_all | 89 | 37.3 | **8.39** | 11.6 | 5.65 | 10.63 | FAIL: only 89 trades, no better than Breakout_50_15_all |

## Overlap

| Variant | Signals | Also found by | Shared % |
|---|---|---|---|
| Cup_15_5_all | 7 | Breakout_15_5_all | 85.7 |
| Flag_15_5_all | 62 | Breakout_15_5_all | 40.3 |
| VCP_15_5_all | 69 | Breakout_15_5_all | 31.9 |
| Patterns_15_5_all | 127 | Breakout_15_5_all | 39.4 |

## Account result

Real account with a limited number of slots, after costs, idle cash earning interest.

| Variant | Return % a year | Max DD % (closed trades) |
|---|---|---|
| Breakout_15_5 | **4.1** | -17.6 |
| Cup_15_5 | **6.1** | -0.7 |
| Flag_15_5 | **6.9** | -3.6 |
| VCP_15_5 | **6.7** | -5.4 |
| Patterns_15_5 | **6.8** | -10.6 |
| Breakout_50_15 | **16.3** | -26.3 |
| Cup_50_15 | **6.2** | -2.5 |
| Flag_50_15 | **11.6** | -7.8 |
| VCP_50_15 | **9.6** | -29.2 |
| Patterns_50_15 | **14.5** | -23.0 |

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
