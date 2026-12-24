# Strategy experiments (2026-12-24)

518 stocks, data period 10y. Same prices for every variant.

## Buy-the-dip rules (2018-01-09 to 2026-12-23)

All per-trade figures are after costs. No stoploss, as published.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P1_rsi2_cost_0.1 | 4972 | 63.2 | **0.2** | 2.22 | -3.28 | -50.9 | 3.9 | 0.23 (64.8) | 0.17 (61.7) | **10.0** | -37.6 | 86.0 |
| P1_rsi2_cost_0.5 | 4972 | 56.6 | **-0.2** | 2.05 | -3.14 | -51.1 | 3.9 | -0.17 (58.0) | -0.23 (55.2) | **-11.9** | -69.7 | 86.1 |
| P2_double7_cost_0.1 | 2474 | 67.5 | **0.64** | 3.38 | -5.05 | -53.1 | 8.9 | 0.62 (68.6) | 0.65 (66.4) | **17.1** | -33.4 | 95.9 |
| P2_double7_cost_0.5 | 2474 | 63.3 | **0.24** | 3.17 | -4.83 | -53.3 | 8.9 | 0.22 (64.0) | 0.25 (62.4) | **4.8** | -36.2 | 96.0 |
| P3_rsi2_leaders_cost_0.1 | 4178 | 63.2 | **0.19** | 2.46 | -3.72 | -50.9 | 3.9 | 0.09 (62.9) | 0.27 (63.6) | **8.0** | -36.5 | 71.5 |
| P3_rsi2_leaders_cost_0.5 | 4178 | 56.7 | **-0.21** | 2.31 | -3.52 | -51.1 | 3.9 | -0.31 (56.5) | -0.13 (56.9) | **-10.4** | -64.9 | 71.5 |
| J1_rsi2_after_joining_cost_0.1 | 4838 | 63.5 | **0.16** | 2.04 | -3.1 | -36.0 | 4.0 | 0.18 (64.6) | 0.14 (62.3) | **8.1** | -28.7 | 84.2 |
| J4_double7_after_joining_cost_0.1 | 2436 | 67.8 | **0.54** | 3.08 | -4.81 | -53.1 | 9.0 | 0.5 (68.6) | 0.58 (66.9) | **14.0** | -36.2 | 95.4 |
| J4_double7_after_joining_cost_0.5 | 2436 | 63.3 | **0.14** | 2.87 | -4.58 | -53.3 | 9.0 | 0.1 (64.0) | 0.18 (62.7) | **2.3** | -39.2 | 95.5 |

## Monthly momentum rotation (2018-02-01 to 2026-12-23)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| M1_momentum_always_invested | **24.6** | 27.4 | -37.9 | -2.0 | 0.9 | 0.0 | 54.0 |
| EW_all_stocks_equal_weight | **14.6** | 19.5 | -37.9 | -11.7 | 0.75 | 0.0 | 10.4 |
| J2_momentum_after_joining | **12.4** | 23.7 | -35.8 | -9.7 | 0.52 | 0.0 | 54.4 |
| J3_equal_weight_after_joining | **12.2** | 19.0 | -38.2 | -9.9 | 0.64 | 0.0 | 9.3 |
| sp500 (buy & hold) | **11.4** | 19.3 | -33.9 | -19.4 | 0.59 | – | – |
| nasdaq100 (buy & hold) | **17.0** | 24.4 | -35.6 | -33.0 | 0.7 | – | – |

Calendar-year returns (%):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| M1_momentum_always_invested | -2.0 | 20.7 | 46.0 | 20.9 | 4.0 | 21.9 | 46.2 | 39.8 | 30.9 |
| EW_all_stocks_equal_weight | -8.1 | 33.4 | 18.6 | 30.8 | -11.7 | 21.7 | 19.8 | 16.8 | 17.2 |
| J2_momentum_after_joining | -9.7 | 16.5 | 12.5 | 22.8 | 0.8 | 7.7 | 19.4 | 21.4 | 23.3 |
| J3_equal_weight_after_joining | -9.1 | 32.0 | 12.6 | 31.1 | -9.9 | 17.5 | 14.7 | 13.0 | 15.0 |
| sp500 B&H | -11.2 | 28.9 | 16.3 | 26.9 | -19.4 | 24.2 | 23.3 | 16.4 | 7.8 |
| nasdaq100 B&H | -8.3 | 38.0 | 47.6 | 26.6 | -33.0 | 53.8 | 24.9 | 20.2 | 10.4 |

Variant settings:

- **M1_momentum_always_invested**: `{"momentum": {"regime_filter": false}}`
- **EW_all_stocks_equal_weight**: `{"momentum": {"top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`
- **J2_momentum_after_joining**: `{"momentum": {"regime_filter": false, "joined_only": true}}`
- **J3_equal_weight_after_joining**: `{"momentum": {"top_n": 1000, "exit_rank": 1000, "regime_filter": false, "joined_only": true}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
