# Strategy experiments (2026-12-26)

518 stocks, data period 12y. Same prices for every variant.

## Buy-the-dip rules (2016-12-27 to 2026-12-24)

All per-trade figures are after costs. No stoploss unless the variant sets one.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A_all_dips | 2733 | 67.6 | **0.52** | 2.95 | -4.56 | -53.1 | 9.0 | 0.64 (69.8) | 0.38 (65.1) | **13.6** | -36.2 | 95.7 |
| B_market_filter | 2361 | 67.0 | **0.39** | 2.75 | -4.39 | -53.1 | 9.1 | 0.55 (69.1) | 0.18 (64.4) | **8.9** | -25.6 | 84.1 |
| C_top50_momentum | 2437 | 68.2 | **0.57** | 3.0 | -4.65 | -35.6 | 8.5 | 0.46 (69.1) | 0.67 (67.3) | **13.9** | -27.5 | 80.7 |
| D_top50_and_market | 2106 | 68.3 | **0.52** | 2.88 | -4.55 | -35.6 | 8.5 | 0.41 (68.8) | 0.65 (67.7) | **11.3** | -19.2 | 69.6 |
| E_D_plus_deep_dip | 1126 | 68.7 | **0.98** | 3.48 | -4.5 | -35.8 | 8.8 | 0.81 (69.7) | 1.16 (67.7) | **12.3** | -17.2 | 38.7 |
| D_top50_and_market_cost_0.5 | 2106 | 63.4 | **0.12** | 2.68 | -4.3 | -35.9 | 8.5 | 0.01 (63.5) | 0.25 (63.2) | **2.3** | -27.5 | 69.6 |
| E_D_plus_deep_dip_cost_0.5 | 1126 | 65.0 | **0.58** | 3.25 | -4.39 | -36.1 | 8.8 | 0.41 (65.4) | 0.76 (64.6) | **7.4** | -18.8 | 38.6 |

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
