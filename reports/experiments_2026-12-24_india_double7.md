# Strategy experiments (2026-12-24)

496 stocks, data period 10y. Same prices for every variant.

## Buy-the-dip rules (2018-01-10 to 2026-12-24)

All per-trade figures are after costs. No stoploss, as published.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D7_cost_0.25 | 2354 | 66.2 | **0.63** | 3.7 | -5.37 | -62.3 | 9.1 | 0.3 (65.8) | 0.95 (66.6) | **15.0** | -45.2 | 94.8 |
| D7_cost_0.5 | 2354 | 64.1 | **0.38** | 3.56 | -5.28 | -62.4 | 9.1 | 0.05 (63.4) | 0.7 (64.7) | **7.7** | -47.8 | 94.9 |

## Monthly momentum rotation (2018-02-01 to 2026-12-24)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| M1_momentum_always_invested | **29.6** | 22.5 | -36.7 | -10.1 | 1.32 | 0.0 | 48.2 |
| EW_all_stocks_equal_weight | **18.2** | 19.0 | -38.6 | -4.8 | 0.95 | 0.0 | 20.7 |
| nifty50 (buy & hold) | **9.8** | 16.9 | -38.4 | -3.2 | 0.58 | – | – |
| nifty500 (buy & hold) | **10.6** | 16.8 | -38.3 | -5.3 | 0.63 | – | – |

Calendar-year returns (%):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| M1_momentum_always_invested | -0.4 | 13.5 | 43.8 | 98.7 | 14.2 | 76.9 | 36.1 | -10.1 | 25.5 |
| EW_all_stocks_equal_weight | -4.8 | 4.4 | 27.1 | 49.2 | 6.5 | 53.7 | 30.3 | 5.5 | 3.9 |
| nifty50 B&H | -1.4 | 12.0 | 14.9 | 24.1 | 4.3 | 20.0 | 8.8 | 10.5 | -3.2 |
| nifty500 B&H | -5.3 | 7.7 | 16.7 | 30.2 | 3.0 | 25.8 | 15.2 | 6.7 | -0.8 |

Variant settings:

- **M1_momentum_always_invested**: `{"momentum": {"regime_filter": false}}`
- **EW_all_stocks_equal_weight**: `{"momentum": {"top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
