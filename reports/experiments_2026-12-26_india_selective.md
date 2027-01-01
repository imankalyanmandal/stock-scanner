# Strategy experiments (2026-12-26)

984 stocks, data period 12y. Same prices for every variant.

Index members with price data, % by year (the rest left the market and is missing): 2016: 87.1, 2017: 89.1, 2018: 91.1, 2019: 93.2, 2020: 95.7, 2021: 95.9, 2022: 96.8, 2023: 98.3, 2024: 98.7, 2025: 99.1, 2026: 99.2

## Buy-the-dip rules (2016-12-26 to 2026-12-24)

All per-trade figures are after costs. No stoploss unless the variant sets one.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_all_dips | 2623 | 65.9 | **0.53** | 3.59 | -5.38 | -62.3 | 9.2 | 0.48 (66.4) | 0.58 (65.3) | **12.5** | -44.4 | 94.9 |
| B_market_filter | 2167 | 65.3 | **0.35** | 3.39 | -5.37 | -62.3 | 9.3 | 0.23 (65.7) | 0.5 (65.0) | **7.0** | -43.2 | 79.2 |
| C_top50_momentum | 2486 | 67.4 | **0.8** | 3.91 | -5.63 | -60.7 | 8.9 | 0.93 (69.4) | 0.67 (65.4) | **20.6** | -39.9 | 87.0 |
| D_top50_and_market | 2011 | 66.3 | **0.59** | 3.74 | -5.63 | -57.0 | 9.0 | 0.65 (67.8) | 0.51 (64.6) | **12.4** | -32.7 | 71.6 |
| E_D_plus_deep_dip | 1223 | 67.3 | **0.96** | 4.26 | -5.83 | -52.3 | 9.4 | 0.92 (68.2) | 1.01 (66.1) | **14.7** | -33.9 | 45.1 |
| D_top50_and_market_cost_0.5 | 2011 | 63.9 | **0.34** | 3.62 | -5.48 | -57.1 | 9.0 | 0.4 (65.2) | 0.26 (62.3) | **6.9** | -33.9 | 71.6 |
| E_D_plus_deep_dip_cost_0.5 | 1223 | 65.2 | **0.71** | 4.13 | -5.7 | -52.5 | 9.4 | 0.67 (66.2) | 0.76 (63.9) | **11.2** | -34.1 | 45.1 |

## Read with care

- **Survivorship bias:** the `members` variants use the real past index lists; the others use today's members for the whole period, which flatters them.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
