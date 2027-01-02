# Strategy experiments (2027-01-02)

518 stocks, data period 12y. Same prices for every variant.

## Swing variants (2017-01-03 to 2026-12-31)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| Breakout_30_10_all | 262 | 32.8 | 3.02 | -1.08 | **0.265** | 0.108 (138) | 0.44 (124) | 1.37 | 46.7 | -45.6 |
| Cup_30_10_all | 3 | 33.3 | 2.95 | -1.05 | **0.284** | 0.284 (3) | – (0) | 1.41 | 1.6 | -1.3 |
| Flag_30_10_all | 6 | 50.0 | 2.96 | -1.07 | **0.947** | 0.928 (2) | 0.957 (4) | 2.78 | 4.7 | -1.6 |
| VCP_30_10_all | 19 | 42.1 | 2.95 | -1.08 | **0.617** | 0.54 (10) | 0.702 (9) | 1.99 | 7.0 | -2.3 |
| Patterns_30_10_all | 27 | 40.7 | 2.95 | -1.07 | **0.567** | 0.369 (14) | 0.78 (13) | 1.89 | 10.4 | -3.1 |
| Breakout_30_10 | 77 | 35.1 | 3.01 | -1.09 | **0.349** | 0.606 (41) | 0.056 (36) | 1.49 | 14.7 | -7.9 |
| Cup_30_10 | 3 | 33.3 | 2.95 | -1.05 | **0.284** | 0.284 (3) | – (0) | 1.41 | 1.6 | -1.3 |
| Flag_30_10 | 6 | 50.0 | 2.96 | -1.07 | **0.947** | 0.928 (2) | 0.957 (4) | 2.78 | 4.7 | -1.6 |
| VCP_30_10 | 19 | 42.1 | 2.95 | -1.08 | **0.617** | 0.54 (10) | 0.702 (9) | 1.99 | 7.0 | -2.3 |
| Patterns_30_10 | 27 | 40.7 | 2.95 | -1.07 | **0.567** | 0.369 (14) | 0.78 (13) | 1.89 | 10.4 | -3.1 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| Breakout_30_10_all | **2.65** | 46.7 | -45.6 | 112.5 |
| Cup_30_10_all | **2.84** | 1.6 | -1.3 | 84.3 |
| Flag_30_10_all | **9.47** | 4.7 | -1.6 | 87.0 |
| VCP_30_10_all | **6.17** | 7.0 | -2.3 | 152.6 |
| Patterns_30_10_all | **5.67** | 10.4 | -3.1 | 128.7 |
| Breakout_30_10 | **3.49** | 14.7 | -7.9 | 128.3 |
| Cup_30_10 | **2.84** | 1.6 | -1.3 | 84.3 |
| Flag_30_10 | **9.47** | 4.7 | -1.6 | 87.0 |
| VCP_30_10 | **6.17** | 7.0 | -2.3 | 152.6 |
| Patterns_30_10 | **5.67** | 10.4 | -3.1 | 128.7 |

Variant settings:

- **Breakout_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Cup_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Flag_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["flag"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **VCP_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Patterns_30_10_all**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}, "sizing": {"max_open_positions": 1000}, "selection": {"top_n": 1000, "max_per_sector": 1000}}`
- **Breakout_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}}`
- **Cup_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup"]}}}`
- **Flag_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["flag"]}}}`
- **VCP_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["vcp"]}}}`
- **Patterns_30_10**: `{"backtest": {"stocks": "joined"}, "exits": {"mode": "fixed", "target_pct": 30, "stoploss_pct": 10}, "setups": {"breakout": {"enabled": false}, "patterns": {"enabled": true, "kinds": ["cup", "flag", "vcp"]}}}`

## Pass check

Average % per trade after costs, open trades at their last price. To pass: enough trades, profitable in both halves, and better than the baseline.

| Variant | Trades | Win % | Avg % | 1st half | 2nd half | Baseline avg % | Result |
|---|---|---|---|---|---|---|---|
| Cup_30_10_all | 3 | 33.3 | **2.84** | 2.84 | – | 2.7 | FAIL: only 3 trades, not profitable in both halves |
| Flag_30_10_all | 6 | 50.0 | **9.47** | 9.28 | 9.57 | 2.7 | FAIL: only 6 trades |
| VCP_30_10_all | 19 | 42.1 | **6.17** | 5.4 | 7.02 | 2.7 | FAIL: only 19 trades |
| Patterns_30_10_all | 27 | 40.7 | **5.67** | 3.69 | 7.8 | 2.7 | FAIL: only 27 trades |

## Overlap

| Variant | Signals | Also found by | Shared % |
|---|---|---|---|
| Cup_30_10_all | 5 | Breakout_30_10_all | 80.0 |
| Flag_30_10_all | 10 | Breakout_30_10_all | 50.0 |
| VCP_30_10_all | 27 | Breakout_30_10_all | 25.9 |
| Patterns_30_10_all | 41 | Breakout_30_10_all | 36.6 |

## Account result

Real account with a limited number of slots, after costs, idle cash earning interest.

| Variant | Return % a year | Max DD % (closed trades) |
|---|---|---|
| Breakout_30_10 | **4.2** | -17.4 |
| Cup_30_10 | **2.1** | -1.2 |
| Flag_30_10 | **3.0** | -1.1 |
| VCP_30_10 | **3.8** | -4.4 |
| Patterns_30_10 | **4.2** | -5.4 |

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
