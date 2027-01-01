# Strategy experiments (2026-12-24)

518 stocks, data period 10y. Same prices for every variant.

## Swing variants (2018-01-09 to 2026-12-23)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| A_breakout_30_10 | 71 | 26.8 | 3.03 | -1.07 | **0.027** | 0.048 (37) | 0.005 (34) | 1.03 | -5.2 | -12.4 |
| E_breakout_30_15 | 53 | 37.7 | 2.04 | -1.04 | **0.122** | 0.394 (30) | -0.234 (23) | 1.19 | 0.2 | -5.2 |
| D_retest_30_10 | 62 | 27.4 | 3.0 | -1.12 | **0.012** | -0.17 (30) | 0.181 (32) | 1.01 | -8.1 | -17.5 |
| F_retest_30_15 | 47 | 40.4 | 2.0 | -1.04 | **0.189** | -0.031 (24) | 0.418 (23) | 1.3 | 0.7 | -9.2 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| A_breakout_30_10 | **0.27** | -5.2 | -12.4 | 125.7 |
| E_breakout_30_15 | **1.82** | 0.2 | -5.2 | 167.9 |
| D_retest_30_10 | **0.12** | -8.1 | -17.5 | 115.8 |
| F_retest_30_15 | **2.83** | 0.7 | -9.2 | 170.7 |

What happened to the breakouts that waited for a retest. **Missed** = never bought; the average is what buying them at the breakout would have made, so a positive number is the cost of waiting.

| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |
|---|---|---|---|---|---|---|
| D_retest_30_10 | 443 | 64 | 173 | 96 | 44 / 167 | 0.06 |
| F_retest_30_15 | 449 | 49 | 175 | 99 | 57 / 163 | 0.29 |

Variant settings:

- **A_breakout_30_10**: `{}`
- **E_breakout_30_15**: `{"exits": {"target_pct": 30, "stoploss_pct": 15}}`
- **D_retest_30_10**: `{"entry": {"mode": "retest"}}`
- **F_retest_30_15**: `{"entry": {"mode": "retest"}, "exits": {"target_pct": 30, "stoploss_pct": 15}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
