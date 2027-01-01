# Strategy experiments (2026-12-24)

518 stocks, data period 10y. Same prices for every variant.

## Swing variants (2018-01-09 to 2026-12-23)

Expectancy is average R per trade after costs. **1st / 2nd half** splits the period in two: a real improvement should show up in both.

| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |
|---|---|---|---|---|---|---|---|---|---|---|
| A_breakout_30_10 | 71 | 26.8 | 3.03 | -1.07 | **0.027** | 0.048 (37) | 0.005 (34) | 1.03 | -5.2 | -12.4 |
| B_breakout_15_5 | 168 | 30.4 | 2.92 | -1.13 | **0.096** | -0.02 (77) | 0.194 (91) | 1.12 | 8.9 | -18.6 |
| C_breakout_rule_exits | 277 | 41.9 | 0.94 | -0.92 | **-0.137** | -0.148 (133) | -0.127 (144) | 0.74 | -35.0 | -36.6 |
| D_retest_30_10 | 62 | 27.4 | 3.0 | -1.12 | **0.012** | -0.17 (30) | 0.181 (32) | 1.01 | -8.1 | -17.5 |

In money terms: average return per trade after costs, and the total when no stock gets more than the maximum position size. Use this table to compare variants whose stops differ, because 1R is a different amount of money in each.

| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |
|---|---|---|---|---|
| A_breakout_30_10 | **0.27** | -5.2 | -12.4 | 125.7 |
| B_breakout_15_5 | **0.48** | 8.9 | -18.6 | 34.6 |
| C_breakout_rule_exits | **-0.29** | -20.2 | -21.5 | 7.5 |
| D_retest_30_10 | **0.12** | -8.1 | -17.5 | 115.8 |

What happened to the breakouts that waited for a retest. **Missed** = never bought; the average is what buying them at the breakout would have made, so a positive number is the cost of waiting.

| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |
|---|---|---|---|---|---|---|
| D_retest_30_10 | 444 | 64 | 174 | 96 | 44 / 167 | 0.06 |

Variant settings:

- **A_breakout_30_10**: `{}`
- **B_breakout_15_5**: `{"exits": {"target_pct": 15, "stoploss_pct": 5}}`
- **C_breakout_rule_exits**: `{"exits": {"mode": "rules"}}`
- **D_retest_30_10**: `{"entry": {"mode": "retest"}}`

## Monthly momentum rotation (2018-02-01 to 2026-12-23)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| M1_momentum_always_invested | **24.6** | 27.4 | -37.9 | -1.9 | 0.9 | 0.0 | 54.0 |
| M2_momentum_200dma_filter | **14.8** | 23.0 | -32.8 | -13.6 | 0.64 | 20.6 | 56.9 |
| EW_all_stocks_equal_weight | **14.6** | 19.5 | -37.9 | -11.7 | 0.75 | 0.0 | 10.4 |
| sp500 (buy & hold) | **11.4** | 19.3 | -33.9 | -19.4 | 0.59 | – | – |
| nasdaq100 (buy & hold) | **17.0** | 24.4 | -35.6 | -33.0 | 0.7 | – | – |

Calendar-year returns (%):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| M1_momentum_always_invested | -1.9 | 20.6 | 46.0 | 20.9 | 4.0 | 22.1 | 46.2 | 39.8 | 30.8 |
| M2_momentum_200dma_filter | 2.1 | 1.7 | 38.6 | 21.0 | -13.6 | 9.3 | 46.4 | 31.0 | 8.2 |
| EW_all_stocks_equal_weight | -8.1 | 33.4 | 18.6 | 30.8 | -11.7 | 21.7 | 19.8 | 16.8 | 17.2 |
| sp500 B&H | -11.2 | 28.9 | 16.3 | 26.9 | -19.4 | 24.2 | 23.3 | 16.4 | 7.8 |
| nasdaq100 B&H | -8.3 | 38.0 | 47.6 | 26.6 | -33.0 | 53.8 | 24.9 | 20.2 | 10.4 |

Variant settings:

- **M1_momentum_always_invested**: `{"momentum": {"regime_filter": false}}`
- **M2_momentum_200dma_filter**: `{}`
- **EW_all_stocks_equal_weight**: `{"momentum": {"top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
