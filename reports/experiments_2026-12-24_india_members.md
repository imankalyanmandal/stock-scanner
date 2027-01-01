# Strategy experiments (2026-12-24)

984 stocks, data period 10y. Same prices for every variant.

Index members with price data, % by year (the rest left the market and is missing): 2018: 91.2, 2019: 93.2, 2020: 95.7, 2021: 95.9, 2022: 96.8, 2023: 98.3, 2024: 98.7, 2025: 99.1, 2026: 99.2

## Buy-the-dip rules (2018-01-10 to 2026-12-24)

All per-trade figures are after costs. No stoploss, as published.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D7_today_cost_0.25 | 2354 | 66.2 | **0.63** | 3.7 | -5.37 | -62.3 | 9.1 | 0.3 (65.8) | 0.95 (66.6) | **15.0** | -45.2 | 94.8 |
| D7_members_cost_0.25 | 2320 | 65.5 | **0.47** | 3.66 | -5.58 | -62.3 | 9.3 | 0.24 (65.0) | 0.69 (65.9) | **10.1** | -46.2 | 94.9 |

## Monthly momentum rotation (2018-02-01 to 2026-12-24)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| M1_today | **29.5** | 22.5 | -36.6 | -10.1 | 1.31 | 0.0 | 48.2 |
| EW_today | **18.1** | 19.0 | -38.5 | -4.8 | 0.95 | 0.0 | 20.7 |
| M1_members | **20.6** | 22.1 | -36.5 | -12.3 | 0.93 | 0.0 | 49.6 |
| EW_members | **13.1** | 19.0 | -43.3 | -10.5 | 0.69 | 0.0 | 22.8 |
| M2_members_200dma_filter | **18.3** | 17.4 | -22.0 | -17.4 | 1.05 | 28.0 | 50.0 |
| M1_members_cost_1.0 | **18.0** | 22.1 | -36.6 | -14.5 | 0.81 | 0.0 | 49.5 |
| nifty50 (buy & hold) | **9.8** | 16.9 | -38.4 | -3.3 | 0.58 | – | – |
| nifty500 (buy & hold) | **10.6** | 16.8 | -38.3 | -5.3 | 0.63 | – | – |

Calendar-year returns (%):

| | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|
| M1_today | -0.4 | 13.5 | 43.7 | 98.7 | 14.2 | 76.9 | 36.1 | -10.1 | 25.2 |
| EW_today | -4.8 | 4.4 | 27.1 | 49.2 | 6.5 | 53.7 | 30.3 | 5.5 | 3.8 |
| M1_members | -6.6 | 10.6 | 36.0 | 83.7 | 9.2 | 55.0 | 24.0 | -12.3 | 11.3 |
| EW_members | -10.5 | -0.4 | 23.3 | 44.0 | 1.7 | 43.4 | 23.1 | 2.7 | 2.2 |
| M2_members_200dma_filter | -17.4 | 1.4 | 34.7 | 83.7 | 10.6 | 39.1 | 24.0 | 7.3 | 5.4 |
| M1_members_cost_1.0 | -7.8 | 8.8 | 33.4 | 78.8 | 6.8 | 51.6 | 20.9 | -14.5 | 8.9 |
| nifty50 B&H | -1.4 | 12.0 | 14.9 | 24.1 | 4.3 | 20.0 | 8.8 | 10.5 | -3.3 |
| nifty500 B&H | -5.3 | 7.7 | 16.7 | 30.2 | 3.0 | 25.8 | 15.2 | 6.7 | -0.9 |

Variant settings:

- **M1_today**: `{"momentum": {"regime_filter": false}}`
- **EW_today**: `{"momentum": {"top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`
- **M1_members**: `{"momentum": {"regime_filter": false, "members_only": true}}`
- **EW_members**: `{"momentum": {"top_n": 1000, "exit_rank": 1000, "regime_filter": false, "members_only": true}}`
- **M2_members_200dma_filter**: `{"momentum": {"members_only": true}}`
- **M1_members_cost_1.0**: `{"momentum": {"regime_filter": false, "members_only": true, "cost_pct": 1.0}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
