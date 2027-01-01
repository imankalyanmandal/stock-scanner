# Strategy experiments (2026-12-26)

496 stocks, data period 22y. Same prices for every variant.

## Monthly momentum rotation (2006-07-03 to 2026-12-24)

| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |
|---|---|---|---|---|---|---|---|
| Live_cash_rule | **33.5** | 19.1 | -44.4 | -33.9 | 1.75 | 26.0 | 43.6 |
| 1_smooth_climbers | **30.0** | 18.6 | -44.3 | -33.3 | 1.61 | 26.0 | 43.8 |
| 2_near_52w_high | **20.6** | 16.4 | -40.5 | -31.7 | 1.25 | 26.0 | 85.9 |
| 3a_risk_sizing_plus_cash_rule | **24.8** | 12.9 | -24.6 | -8.3 | 1.92 | 26.0 | 33.9 |
| 3b_risk_sizing_only | **26.7** | 15.5 | -36.5 | -15.6 | 1.73 | 0.0 | 35.4 |
| Always_invested | **33.4** | 23.2 | -67.2 | -60.3 | 1.44 | 0.0 | 45.9 |
| All_stocks_equal_weight | **21.4** | 21.1 | -66.1 | -58.3 | 1.02 | 0.0 | 16.1 |
| sensex (buy & hold) | **10.5** | 20.5 | -60.9 | -52.4 | 0.51 | – | – |

Per trade, after costs (a trade runs from the first buy to the full exit):

| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |
|---|---|---|---|---|---|---|---|---|---|
| Live_cash_rule | 1474 | **54.5** | 10.1 | 26.33 | -9.38 | -51.8 | 76.1 | 60.8 / 49.0 | {'rank': 994, 'cash rule': 480} |
| 1_smooth_climbers | 1480 | **53.7** | 9.67 | 26.27 | -9.59 | -67.7 | 75.8 | 59.7 / 48.4 | {'rank': 1000, 'cash rule': 480} |
| 2_near_52w_high | 3133 | **51.0** | 3.75 | 14.24 | -7.16 | -50.1 | 35.8 | 52.1 / 50.2 | {'rank': 2653, 'cash rule': 480} |
| 3a_risk_sizing_plus_cash_rule | 1474 | **54.1** | 8.76 | 24.13 | -9.34 | -51.8 | 76.1 | 59.6 / 49.1 | {'rank': 994, 'cash rule': 480} |
| 3b_risk_sizing_only | 1508 | **51.1** | 7.21 | 25.45 | -11.83 | -76.8 | 99.0 | 56.0 / 46.4 | {'rank': 1508} |
| Always_invested | 1508 | **51.6** | 8.87 | 28.42 | -11.96 | -82.8 | 99.0 | 57.1 / 46.4 | {'rank': 1508} |
| All_stocks_equal_weight | 1765 | **43.0** | -1.09 | 15.22 | -13.39 | -90.0 | 121.3 | 45.5 / 36.8 | {'rank': 1765} |

Calendar-year returns (%):

| | 2006 | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Live_cash_rule | 30.9 | 146.5 | -33.9 | 76.8 | 43.8 | -2.2 | 26.2 | 8.0 | 99.9 | 14.3 | 11.4 | 81.3 | -1.6 | -1.4 | 47.9 | 114.1 | 8.4 | 96.7 | 37.3 | 19.7 | 2.8 |
| 1_smooth_climbers | 26.2 | 136.9 | -33.3 | 114.9 | 37.2 | -1.9 | 25.3 | 11.9 | 76.8 | 13.9 | 7.7 | 71.1 | -3.8 | -8.9 | 47.1 | 99.1 | 0.8 | 59.2 | 43.5 | 20.7 | 1.0 |
| 2_near_52w_high | 26.7 | 160.0 | -31.7 | 60.1 | 25.5 | -5.4 | 20.4 | 9.4 | 51.2 | 3.4 | 10.9 | 49.6 | -6.9 | -7.2 | 35.9 | 38.1 | -3.6 | 37.4 | 36.0 | 12.4 | -3.4 |
| 3a_risk_sizing_plus_cash_rule | 9.9 | 55.3 | -8.3 | 36.3 | 35.0 | -2.4 | 24.7 | 8.0 | 84.0 | 12.9 | 11.9 | 64.7 | -2.5 | -1.2 | 29.8 | 73.0 | 8.0 | 81.4 | 29.0 | 15.8 | 2.4 |
| 3b_risk_sizing_only | 9.9 | 55.3 | -11.1 | 43.6 | 35.0 | -15.6 | 45.6 | 25.3 | 84.6 | 15.6 | 11.5 | 79.2 | -2.6 | 9.0 | 14.4 | 73.0 | 11.6 | 81.4 | 29.0 | 0.4 | 18.7 |
| Always_invested | 30.9 | 146.5 | -60.3 | 87.3 | 43.8 | -15.1 | 47.5 | 25.4 | 100.5 | 18.6 | 4.7 | 105.4 | -1.9 | 9.6 | 49.6 | 114.1 | 15.5 | 96.7 | 37.3 | -2.8 | 26.2 |
| All_stocks_equal_weight | 29.5 | 88.9 | -58.3 | 135.7 | 22.5 | -27.6 | 44.4 | 2.4 | 65.2 | 10.0 | 9.7 | 58.1 | -13.6 | 0.7 | 31.4 | 64.1 | 16.0 | 63.3 | 34.4 | 7.1 | 4.4 |
| sensex B&H | 28.9 | 47.1 | -52.4 | 81.0 | 17.4 | -24.6 | 25.7 | 9.0 | 29.9 | -5.0 | 1.9 | 27.9 | 5.9 | 14.4 | 15.8 | 22.0 | 4.4 | 18.7 | 8.2 | 9.1 | -3.6 |

Variant settings:

- **Live_cash_rule**: `{}`
- **1_smooth_climbers**: `{"momentum": {"score": "smooth"}}`
- **2_near_52w_high**: `{"momentum": {"score": "high52"}}`
- **3a_risk_sizing_plus_cash_rule**: `{"momentum": {"target_vol_pct": 15}}`
- **3b_risk_sizing_only**: `{"momentum": {"target_vol_pct": 15, "regime_filter": false}}`
- **Always_invested**: `{"momentum": {"regime_filter": false}}`
- **All_stocks_equal_weight**: `{"momentum": {"top_n": 1000, "exit_rank": 1000, "regime_filter": false}}`

## Read with care

- **Survivorship bias:** every variant uses today's index members for the whole period, which flatters results, more so the further back the test goes.
- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves and for a reason you can explain.
- Swing results: earnings, delivery % and the exclusion list are not applied historically.
- Momentum results: costs and cash yield included; taxes are not.
