# Strategy experiments (2026-12-24)

984 stocks, data period 12y. Same prices for every variant.

Index members with price data, % by year (the rest left the market and is missing): 2016: 87.1, 2017: 89.1, 2018: 91.1, 2019: 93.2, 2020: 95.7, 2021: 95.9, 2022: 96.8, 2023: 98.3, 2024: 98.7, 2025: 99.1, 2026: 99.2

## Buy-the-dip rules (2016-12-26 to 2026-12-24)

All per-trade figures are after costs. No stoploss unless the variant sets one.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Double7_no_stop | 2623 | 65.9 | **0.53** | 3.59 | -5.38 | -62.3 | 9.2 | 0.48 (66.4) | 0.58 (65.3) | **12.5** | -44.4 | 94.9 |
| Double7_30_10 | 3147 | 64.0 | **0.28** | 3.93 | -6.2 | -60.7 | 7.4 | 0.28 (63.9) | 0.29 (64.1) | **7.3** | -45.9 | 93.8 |
| Double7_30_15 | 2866 | 65.7 | **0.36** | 3.74 | -6.12 | -60.7 | 8.3 | 0.4 (65.5) | 0.32 (65.9) | **8.7** | -45.9 | 94.7 |
| Double7_15_5 | 4347 | 54.6 | **0.08** | 4.26 | -4.93 | -60.7 | 5.1 | 0.15 (55.9) | 0.02 (53.3) | **2.4** | -46.9 | 89.2 |

## Monthly momentum rotation (2017-01-02 to 2026-12-24)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| Momentum_no_stop | **19.9** | 17.1 | -27.0 | -18.8 | 1.16 | 25.8 | 48.9 |
| Momentum_30_10 | **15.9** | 13.2 | -26.0 | -16.9 | 1.21 | 25.8 | 52.3 |
| Momentum_30_15 | **16.6** | 14.2 | -24.4 | -17.8 | 1.16 | 25.8 | 52.6 |
| Momentum_15_5 | **10.1** | 8.4 | -24.0 | -11.7 | 1.2 | 25.8 | 63.4 |
| All_stocks_equal_weight | **15.4** | 18.4 | -45.9 | -12.5 | 0.84 | 0.0 | 22.4 |
| nifty50 (buy & hold) | **12.0** | 16.2 | -38.4 | -3.2 | 0.74 | – | – |
| nifty500 (buy & hold) | **13.0** | 16.1 | -38.3 | -3.4 | 0.8 | – | – |

Per trade, after costs (a trade runs from the first buy to the full exit):

| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |
|---|---|---|---|---|---|---|---|---|---|
| Momentum_no_stop | 818 | **53.1** | 5.47 | 18.72 | -9.51 | -47.5 | 66.7 | 52.0 / 54.2 | {'rank': 518, 'cash rule': 300} |
| Momentum_30_10 | 1306 | **44.1** | 3.02 | 17.92 | -8.74 | -15.6 | 34.7 | 43.9 / 44.3 | {'stoploss': 551, 'rank': 297, 'target': 268, 'cash rule': 190} |
| Momentum_30_15 | 1172 | **50.3** | 3.66 | 17.5 | -10.37 | -21.3 | 41.6 | 51.3 / 49.3 | {'rank': 388, 'stoploss': 280, 'target': 265, 'cash rule': 239} |
| Momentum_15_5 | 2092 | **33.7** | 0.94 | 13.12 | -5.24 | -13.6 | 13.7 | 32.8 / 34.6 | {'stoploss': 1352, 'target': 582, 'rank': 88, 'cash rule': 70} |
| All_stocks_equal_weight | 1967 | **40.5** | -1.02 | 13.83 | -11.11 | -78.3 | 104.7 | 41.6 / 39.7 | {'rank': 1967} |

Calendar-year returns (%):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum_no_stop | 38.9 | -18.8 | 1.5 | 34.6 | 83.7 | 10.6 | 39.0 | 24.0 | 7.3 | 5.4 |
| Momentum_30_10 | 33.1 | -16.9 | -0.6 | 27.6 | 53.5 | 13.3 | 32.6 | 9.8 | 12.3 | 9.6 |
| Momentum_30_15 | 33.5 | -17.8 | 2.9 | 33.1 | 62.4 | 10.5 | 32.0 | 7.1 | 10.2 | 9.9 |
| Momentum_15_5 | 20.4 | -11.7 | -7.3 | 21.3 | 32.3 | 14.4 | 16.0 | 6.0 | 5.5 | 11.3 |
| All_stocks_equal_weight | 43.1 | -12.5 | -0.4 | 23.3 | 44.0 | 1.8 | 43.4 | 23.1 | 2.7 | 2.2 |
| nifty50 B&H | 28.7 | 3.2 | 12.0 | 14.9 | 24.1 | 4.3 | 20.0 | 8.8 | 10.5 | -3.2 |
| nifty500 B&H | 35.5 | -3.4 | 7.7 | 16.7 | 30.2 | 3.0 | 25.8 | 15.2 | 6.7 | -0.9 |

Variant settings:

- **Momentum_no_stop**: `{"momentum": {"members_only": true}}`
- **Momentum_30_10**: `{"momentum": {"members_only": true, "target_pct": 30, "stoploss_pct": 10}}`
- **Momentum_30_15**: `{"momentum": {"members_only": true, "target_pct": 30, "stoploss_pct": 15}}`
- **Momentum_15_5**: `{"momentum": {"members_only": true, "target_pct": 15, "stoploss_pct": 5}}`
- **All_stocks_equal_weight**: `{"momentum": {"members_only": true, "top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`

## Read with care

- **Survivorship bias:** the `members` variants use the real past index lists; the others use today's members for the whole period, which flatters them.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
