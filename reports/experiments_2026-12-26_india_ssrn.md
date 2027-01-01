# Strategy experiments (2026-12-26)

984 stocks, data period 12y. Same prices for every variant.

Index members with price data, % by year (the rest left the market and is missing): 2016: 87.1, 2017: 89.1, 2018: 91.1, 2019: 93.2, 2020: 95.7, 2021: 95.9, 2022: 96.8, 2023: 98.3, 2024: 98.7, 2025: 99.1, 2026: 99.2

## Monthly momentum rotation (2017-01-02 to 2026-12-24)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| Live_cash_rule | **19.9** | 17.1 | -27.0 | -18.8 | 1.16 | 25.8 | 48.9 |
| 1_smooth_climbers | **18.6** | 16.2 | -26.0 | -15.7 | 1.14 | 25.8 | 46.7 |
| 2_near_52w_high | **13.2** | 13.4 | -24.0 | -11.9 | 0.98 | 25.8 | 85.6 |
| 3a_risk_sizing_plus_cash_rule | **16.1** | 13.5 | -24.6 | -17.0 | 1.19 | 25.8 | 40.7 |
| 3b_risk_sizing_only | **17.3** | 17.2 | -36.5 | -7.7 | 1.01 | 0.0 | 40.4 |
| Always_invested | **23.1** | 21.5 | -36.5 | -12.3 | 1.08 | 0.0 | 48.8 |
| All_stocks_equal_weight | **15.4** | 18.4 | -45.9 | -12.5 | 0.84 | 0.0 | 22.4 |
| nifty50 (buy & hold) | **12.0** | 16.2 | -38.4 | -3.2 | 0.74 | – | – |
| nifty500 (buy & hold) | **13.0** | 16.1 | -38.3 | -3.4 | 0.8 | – | – |

Per trade, after costs (a trade runs from the first buy to the full exit):

| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |
|---|---|---|---|---|---|---|---|---|---|
| Live_cash_rule | 818 | **53.1** | 5.47 | 18.72 | -9.51 | -47.5 | 66.7 | 52.0 / 54.2 | {'rank': 518, 'cash rule': 300} |
| 1_smooth_climbers | 776 | **50.3** | 5.22 | 19.64 | -9.35 | -47.4 | 70.4 | 50.0 / 50.5 | {'rank': 476, 'cash rule': 300} |
| 2_near_52w_high | 1518 | **49.1** | 2.39 | 11.84 | -6.72 | -27.9 | 36.0 | 47.9 / 50.3 | {'rank': 1218, 'cash rule': 300} |
| 3a_risk_sizing_plus_cash_rule | 818 | **52.7** | 4.87 | 17.76 | -9.49 | -48.1 | 66.7 | 51.3 / 54.2 | {'rank': 518, 'cash rule': 300} |
| 3b_risk_sizing_only | 791 | **48.3** | 4.4 | 20.61 | -10.74 | -57.0 | 90.7 | 53.5 / 43.6 | {'rank': 791} |
| Always_invested | 791 | **48.3** | 5.62 | 23.01 | -10.62 | -57.0 | 90.7 | 53.5 / 43.6 | {'rank': 791} |
| All_stocks_equal_weight | 1967 | **40.5** | -1.02 | 13.83 | -11.11 | -78.3 | 104.7 | 41.6 / 39.7 | {'rank': 1967} |

Calendar-year returns (%):

| | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| Live_cash_rule | 38.9 | -18.8 | 1.5 | 34.6 | 83.7 | 10.6 | 39.0 | 24.0 | 7.3 | 5.4 |
| 1_smooth_climbers | 36.6 | -15.7 | -3.3 | 36.3 | 84.8 | 1.5 | 28.6 | 35.2 | 7.1 | 3.2 |
| 2_near_52w_high | 28.6 | -11.9 | -5.8 | 31.2 | 46.1 | -6.2 | 27.1 | 26.6 | 12.7 | -1.4 |
| 3a_risk_sizing_plus_cash_rule | 33.9 | -17.0 | 1.4 | 23.7 | 55.7 | 7.7 | 41.3 | 18.7 | 7.5 | 5.3 |
| 3b_risk_sizing_only | 42.8 | -6.6 | 10.8 | 10.0 | 55.7 | 7.6 | 53.6 | 18.7 | -7.7 | 7.2 |
| Always_invested | 51.8 | -7.9 | 11.2 | 36.0 | 83.7 | 9.2 | 55.0 | 24.0 | -12.3 | 11.4 |
| All_stocks_equal_weight | 43.1 | -12.5 | -0.4 | 23.3 | 44.0 | 1.8 | 43.4 | 23.1 | 2.7 | 2.2 |
| nifty50 B&H | 28.7 | 3.2 | 12.0 | 14.9 | 24.1 | 4.3 | 20.0 | 8.8 | 10.5 | -3.2 |
| nifty500 B&H | 35.5 | -3.4 | 7.7 | 16.7 | 30.2 | 3.0 | 25.8 | 15.2 | 6.7 | -0.9 |

Variant settings:

- **Live_cash_rule**: `{"momentum": {"members_only": true}}`
- **1_smooth_climbers**: `{"momentum": {"members_only": true, "score": "smooth"}}`
- **2_near_52w_high**: `{"momentum": {"members_only": true, "score": "high52"}}`
- **3a_risk_sizing_plus_cash_rule**: `{"momentum": {"members_only": true, "target_vol_pct": 15}}`
- **3b_risk_sizing_only**: `{"momentum": {"members_only": true, "target_vol_pct": 15, "regime_filter": false}}`
- **Always_invested**: `{"momentum": {"members_only": true, "regime_filter": false}}`
- **All_stocks_equal_weight**: `{"momentum": {"members_only": true, "top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`

## Read with care

- **Survivorship bias:** the `members` variants use the real past index lists; the others use today's members for the whole period, which flatters them.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
