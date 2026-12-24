# Strategy experiments (2026-12-24)

518 stocks, data period 12y. Same prices for every variant.

## Buy-the-dip rules (2016-12-27 to 2026-12-24)

All per-trade figures are after costs. No stoploss unless the variant sets one.

| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Double7_no_stop | 2734 | 62.9 | **0.12** | 2.75 | -4.34 | -53.3 | 9.0 | 0.24 (64.4) | -0.02 (61.1) | **1.8** | -39.2 | 95.8 |
| Double7_30_10 | 3119 | 62.9 | **0.02** | 2.88 | -4.82 | -27.7 | 7.7 | 0.18 (64.7) | -0.16 (61.0) | **-0.6** | -32.3 | 95.1 |
| Double7_30_15 | 2874 | 63.2 | **0.06** | 2.83 | -4.69 | -31.6 | 8.5 | 0.22 (64.8) | -0.1 (61.4) | **0.6** | -32.5 | 95.5 |
| Double7_15_5 | 3961 | 57.4 | **-0.17** | 3.0 | -4.45 | -27.6 | 5.9 | 0.02 (60.1) | -0.37 (54.8) | **-7.6** | -59.9 | 92.0 |

## Monthly momentum rotation (2017-01-03 to 2026-12-24)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| Momentum_no_stop | **8.4** | 18.4 | -29.0 | -13.5 | 0.45 | 18.3 | 56.1 |
| Momentum_30_10 | **5.8** | 14.0 | -22.0 | -15.1 | 0.42 | 18.3 | 57.2 |
| Momentum_30_15 | **7.4** | 15.3 | -22.3 | -15.0 | 0.49 | 18.3 | 58.2 |
| Momentum_15_5 | **3.2** | 10.4 | -19.6 | -8.4 | 0.31 | 18.3 | 63.3 |
| All_stocks_equal_weight | **13.8** | 18.1 | -38.3 | -9.9 | 0.76 | 0.0 | 9.3 |
| sp500 (buy & hold) | **12.7** | 18.4 | -33.9 | -19.4 | 0.69 | – | – |
| nasdaq100 (buy & hold) | **19.1** | 23.3 | -35.6 | -33.0 | 0.82 | – | – |

Per trade, after costs (a trade runs from the first buy to the full exit):

| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |
|---|---|---|---|---|---|---|---|---|---|
| Momentum_no_stop | 979 | **46.0** | 2.35 | 13.29 | -6.96 | -40.1 | 62.9 | 50.6 / 41.6 | {'rank': 679, 'cash rule': 300} |
| Momentum_30_10 | 1299 | **42.0** | 1.36 | 13.64 | -7.54 | -22.1 | 41.9 | 47.3 / 37.6 | {'rank': 505, 'stoploss': 419, 'cash rule': 201, 'target': 174} |
| Momentum_30_15 | 1210 | **45.3** | 1.89 | 13.89 | -8.04 | -30.9 | 47.4 | 50.0 / 41.3 | {'rank': 591, 'cash rule': 245, 'stoploss': 194, 'target': 180} |
| Momentum_15_5 | 1897 | **34.6** | 0.41 | 11.18 | -5.3 | -19.2 | 21.8 | 37.6 / 32.1 | {'stoploss': 1107, 'target': 436, 'rank': 261, 'cash rule': 93} |
| All_stocks_equal_weight | 605 | **55.2** | 0.73 | 9.94 | -10.63 | -86.9 | 134.1 | 57.5 / 49.1 | {'rank': 605} |

Calendar-year returns (%):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Momentum_no_stop | 22.6 | 1.1 | 2.2 | 15.8 | 22.8 | -13.5 | -1.7 | 19.4 | 19.2 | 2.2 |
| Momentum_30_10 | 20.4 | 0.4 | 1.5 | 11.9 | 17.4 | -15.1 | -2.9 | 13.8 | 14.0 | 2.2 |
| Momentum_30_15 | 21.8 | 2.0 | 1.9 | 15.1 | 20.0 | -15.0 | -2.3 | 14.5 | 16.4 | 5.7 |
| Momentum_15_5 | 16.1 | 1.1 | -0.3 | 7.9 | 6.4 | -8.4 | -7.7 | 6.2 | 11.5 | 1.8 |
| All_stocks_equal_weight | 22.9 | -4.9 | 32.0 | 12.6 | 31.1 | -9.9 | 17.5 | 14.7 | 13.0 | 15.8 |
| sp500 B&H | 18.4 | -6.2 | 28.9 | 16.3 | 26.9 | -19.4 | 24.2 | 23.3 | 16.4 | 8.5 |
| nasdaq100 B&H | 30.2 | -1.0 | 38.0 | 47.6 | 26.6 | -33.0 | 53.8 | 24.9 | 20.2 | 11.2 |

Variant settings:

- **Momentum_no_stop**: `{"momentum": {"joined_only": true}}`
- **Momentum_30_10**: `{"momentum": {"joined_only": true, "target_pct": 30, "stoploss_pct": 10}}`
- **Momentum_30_15**: `{"momentum": {"joined_only": true, "target_pct": 30, "stoploss_pct": 15}}`
- **Momentum_15_5**: `{"momentum": {"joined_only": true, "target_pct": 15, "stoploss_pct": 5}}`
- **All_stocks_equal_weight**: `{"momentum": {"joined_only": true, "top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
