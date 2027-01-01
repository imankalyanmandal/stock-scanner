# Strategy experiments (2026-12-15)

496 stocks, data period 10y. Same prices for every variant.

## Swing variants (2018-01-01 to 2026-12-15)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| A1_breakout_rule_exits | 260 | 47.3 | 0.98 | -0.75 | **0.067** | 0.173 (101) | -0.001 (159) | 1.17 | 14.6 | -12.3 |
| B1_retest_rule_exits | 133 | 36.1 | 1.2 | -0.89 | **-0.137** | 0.113 (49) | -0.282 (84) | 0.76 | -21.8 | -23.5 |
| C1_split_rule_exits | 410 | 44.9 | 1.03 | -0.8 | **0.019** | 0.152 (153) | -0.061 (257) | 1.04 | 0.0 | -10.1 |
| A2_breakout_fixed_15_5 | 204 | 29.4 | 2.97 | -1.06 | **0.124** | 0.443 (91) | -0.133 (113) | 1.17 | 22.5 | -15.8 |
| B2_retest_fixed_15_5 | 120 | 28.3 | 2.99 | -1.06 | **0.087** | 0.247 (49) | -0.023 (71) | 1.12 | 10.0 | -12.6 |
| C2_split_fixed_15_5 | 337 | 28.5 | 2.97 | -1.06 | **0.09** | 0.381 (145) | -0.13 (192) | 1.12 | 14.2 | -14.4 |

In rupee terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| A1_breakout_rule_exits | **0.4** | 11.6 | -12.6 | 8.2 |
| B1_retest_rule_exits | **-0.28** | -13.0 | -16.1 | 7.6 |
| C1_split_rule_exits | **0.26** | 2.6 | -7.8 | 8.1 |
| A2_breakout_fixed_15_5 | **0.62** | 22.5 | -15.8 | 16.8 |
| B2_retest_fixed_15_5 | **0.44** | 10.0 | -12.6 | 17.9 |
| C2_split_fixed_15_5 | **0.45** | 14.2 | -14.4 | 17.7 |

What happened to the breakouts that waited for a retest. **Missed** = never bought; the average is what buying them at the breakout would have made, so a positive number is the cost of waiting.

| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |
|---|---|---|---|---|---|---|
| B1_retest_rule_exits | 403 | 136 | 145 | 116 | 85 / 176 | 0.89 |
| C1_split_rule_exits | 403 | 135 | 145 | 116 | 85 / 176 | 0.89 |
| B2_retest_fixed_15_5 | 399 | 125 | 139 | 114 | 49 / 174 | 0.37 |
| C2_split_fixed_15_5 | 400 | 113 | 139 | 115 | 49 / 174 | 0.37 |

Variant settings:

- **A1_breakout_rule_exits**: `{}`
- **B1_retest_rule_exits**: `{"entry": {"mode": "retest"}}`
- **C1_split_rule_exits**: `{"entry": {"mode": "split"}}`
- **A2_breakout_fixed_15_5**: `{"exits": {"mode": "fixed"}}`
- **B2_retest_fixed_15_5**: `{"entry": {"mode": "retest"}, "exits": {"mode": "fixed"}}`
- **C2_split_fixed_15_5**: `{"entry": {"mode": "split"}, "exits": {"mode": "fixed"}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
