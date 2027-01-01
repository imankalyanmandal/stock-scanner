# Swing-setup stock scanner (NSE)

Scans **Nifty 50 + Nifty Next 50 + Nifty Midcap 150 + Nifty Smallcap 250** (~500 stocks; small caps need ≥ ₹25 Cr median daily turnover and ≥ 3 lakh shares/day) every day at **3:00 AM IST**
and sends the top 3–5 swing setups (stage-2 uptrend leaders only) with a buy-stop trigger, stop,
first target, position size and exit plan. Every pick is logged to a journal and replayed against
real prices, and `backtest.py` runs the exact same rules over 5 years of history.

How the filters work and how a stock becomes a pick: [SCANNER_LOGIC.md](SCANNER_LOGIC.md).

## Quick start

```bash
pip install -r requirements.txt
python run_scan.py --limit 20 --no-news   # quick smoke test on 20 stocks
python run_scan.py                        # full scan now
python scheduler.py                       # keep running; scans at 3:00 AM IST
python scheduler.py --run-now             # scan once immediately, then keep the schedule
python backtest.py                        # 5-year walk-forward test of the same rules
python backtest.py --limit 50 --start 2023-01-01   # quicker partial run
python -m pytest -q                       # offline tests on synthetic data
```

Reports land in `reports/scan_<session-date>.{html,csv,json}` and
`reports/backtest_<start>_<end>.{html,json}` (+ `_trades.csv`). Logs go to `logs/scanner.log`.
The journal is `data/journal.csv`. A **Backtest** workflow (Actions tab → Run workflow) runs the
backtest on GitHub and uploads the report as an artifact.

### Scheduling options

**Docker (recommended for a server):**
```bash
docker build -t stock-scanner .
docker run -d --name scanner --restart unless-stopped \
  -v $PWD/reports:/app/reports -v $PWD/logs:/app/logs -v $PWD/data:/app/data stock-scanner
```

**Plain cron instead of `scheduler.py`:**
```
CRON_TZ=Asia/Kolkata
0 3 * * 2-6  cd /path/to/stock-scanner && /usr/bin/python3 run_scan.py >> logs/cron.log 2>&1
```

The default runs **Tue–Sat**, so each run scans the previous Mon–Fri session. Set
`schedule.day_of_week: "*"` in `config.yaml` to run literally every day. The Sunday and
Monday runs would just re-scan Friday's session.

## Paper trades (target +15% / stoploss −5%)

Every stock sent on Telegram is paper-traded in one file set: `reports/trades.csv`,
`reports/trades.json` and `reports/trades.html` (the readable view). Each pick is followed once per
strategy in `tracker.strategies`, and the report compares them side by side:

- **breakout:** buys on the first session that trades above the scan's buy-stop (skipped if it opens
  above the "skip above" price; cancelled if not bought within `tracker.wait_sessions` sessions).
- **retest:** buys nothing on the breakout. It waits up to `entry.retest.wait_sessions` sessions for a
  low near the breakout level on below-average volume, then a green candle closing above the level in
  the top 40% of its range, and buys above that candle's high in the next session. A close well below the level first
  cancels it as a failed breakout. Rules: `scanner/retest.py`, thresholds under `entry.retest`.

For both:

- **Exit:** target = entry +15%, stoploss = entry −5%, checked from the entry day on. A gap through
  either level exits at the open; if one day touches both, the stoploss counts.
- **Alert:** a separate Telegram message when a trade hits either level, with that strategy's running
  total. The daily scan message lists open trades and stocks waiting for a retest.
- A stock already active under a strategy isn't added to it again.

The per-day `reports/scan_<date>.*` files are deleted once that day's scan has gone out on
Telegram (kept only if the send failed). Turn this off with `output.delete_daily_reports: false`.
Percentages and rules live under `tracker:` in `config.yaml`.

## India momentum paper portfolio

A second India strategy, separate from the daily scan. Once a month it holds the 30 strongest Nifty 500 stocks
(6- and 12-month momentum) in equal parts, or cash when the Nifty 50 closes below its 200 DMA.

- **Track it here:** `reports/momentum.html`, or `reports/momentum.csv` (holdings and sales) and
  `reports/momentum_value.csv` (daily value next to the Nifty and an equal-weight portfolio of all the stocks).
- **When:** the **India paper portfolios** workflow updates it on weekdays after the close. It trades only on
  the first session of a month. By hand: `python run_momentum.py`.
- **Rules:** `momentum` and `rotation` in `config.yaml`. The code picks the same trades as the backtest.
- **Research behind it:** `experiments_india_members.yaml` tests it with the real past Nifty 500 lists.

## India breakouts with wide exits (paper trades)

`reports/trades_50_15.csv` / `.html` tracks the daily scan's breakout picks a second time, sold only at +50% or
-15%, next to the usual +15% / -5% in `reports/trades.csv`. No Telegram alerts. Settings: `tracker_wide` in
`config.yaml`. Backtests: `experiments_india_50_15.yaml` and `experiments_india_exit_grid.yaml`.

## Selective Double 7s (paper trades, India and US)

Double 7s with three extra conditions, for fewer and stronger trades: the stock is in the top 50 by momentum, the
dip is sharp (RSI(2) under 5), and the main index is above its 200 DMA. Sold at a 7-day closing high, no stoploss.

- **India:** `reports/selective7.csv` / `.html`, updated by the **India paper portfolios** workflow after the close.
- **US:** `reports/us/selective7.csv` / `.html`, updated by the **US stock scan** workflow, next to plain Double 7s.
- **Settings:** `selective7` in `config.yaml` and `config_us.yaml`. Backtests: `experiments_*_selective.yaml`.

## US market (S&P 500 + Nasdaq 100, paper trades)

The same breakout and retest rules run on US stocks through `config_us.yaml`, which lists only what
differs from `config.yaml`. The two markets keep separate files, so neither affects the other.

- **Track it here:** `reports/us/trades.csv` for breakouts and retests, `reports/us/double7.csv` for Double 7s.
  Each has an `.html` readable view.
- **Breakout and retest exits:** target +30%, stoploss −10% (`tracker` and `exits` in `config_us.yaml`; change both together).
- **Double 7s:** buy a stock above its 200 DMA that closes at a 7-day low, sell when it closes at a 7-day high.
  Both happen at the next open. No stoploss and no market filter, as published and as backtested; at most
  10 trades at once, lowest RSI(2) first. If a day is missed, the next run replays it.
- **When:** the **US stock scan** workflow runs once per US session, planned for 3:50 AM IST Tue–Sat with backups
  at 6:50 and 9:50 AM. GitHub often starts jobs hours late; anything before the US open (evening in India) is fine.
- **By hand:** `python run_scan.py --config config_us.yaml`, or double-click `run_us_scan.bat` on Windows.
- **Backtest:** `python backtest.py --config config_us.yaml`, or the Backtest workflow with market `us`.
- **Experiments:** `python experiments.py --config config_us.yaml --spec experiments_us.yaml`, or the
  Experiments workflow with `experiments_us.yaml`. Reports go to `reports/us/`.
- **No Telegram** until `notify.telegram.enabled` is true in `config_us.yaml`.
- **Not used for the US:** delivery %, shareholding, bulk/block deals and quarterly results (NSE-only).
  Earnings dates come from Yahoo. News and global-risk checks run with US prompts.
- **Stock splits:** open trades are rescaled when a stock splits (`tracker.adjust_splits`).
- Paper P&L is before brokerage, currency conversion and tax.

## Telegram notifications

After each scan you get a summary message (regime, size multiplier, picks with buy-stop, stop, T1
and quantity, live journal stats) plus the full HTML report as an attachment. If a scan fails, you get an alert with a
link to the logs.

**One-time setup:**
1. In Telegram, message **@BotFather**, send `/newbot`, and follow the prompts. Copy the
   **bot token** it gives you (looks like `123456789:AAH...`).
2. Open a chat with your new bot and send it any message (e.g. `hi`). Bots can't message you
   until you've messaged them first.
3. Get your **chat id**: open
   `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` in a browser and find
   `"chat":{"id":123456789,...}`. That number is your chat id.
4. Add both as GitHub secrets: repo → **Settings → Secrets and variables → Actions → New
   repository secret**:
   - `TELEGRAM_BOT_TOKEN` = the token
   - `TELEGRAM_CHAT_ID` = the chat id

For local runs, export the same two variables in your shell instead. If they're missing,
the scan still runs and just skips the messages. Use `--no-notify` to skip them on purpose.
Message settings are under `notify.telegram` in `config.yaml`.

## Measure first: backtest and journal

Change rules in `config.yaml`, run `python backtest.py`, and keep the change only if expectancy
(average R per trade, after costs) improves. Look at the **by setup** and **by regime** tables:
they show which rules actually make money.

- **Backtest** (`scanner/backtest.py`): every day in the period, applies the regime, gates, scoring
  and selection, then replays each pick bar by bar with the exit rules below, with at most
  `max_open_positions` at once. Limits: today's constituents are used for the whole period
  (survivorship bias), and earnings, delivery %, sector flags and the exclusion list are not applied
  historically.
- **Journal** (`data/journal.csv`): each scan logs its picks (trigger, skip-above price, stop). Each
  later run replays them against new prices with the same simulator, so the live win rate, average
  win/loss and expectancy in the report and Telegram message use exactly the backtest's rules.
  Re-running the same session doesn't add duplicates or resend the alert (`--force` overrides).

## Breakout screen (volume breakout, 200 DMA, ROE)

Each scan also checks every stock with price data, with no liquidity, regime or top-N limit:

1. **Volume breakout:** today's close is above the prior 20-bar high, on at least 1.5× the 50-day
   average volume.
2. **Close above the 200 DMA.**
3. **ROE above 20%.** Looked up only for stocks that pass steps 1 and 2.

Results are in the Telegram message and the HTML report sent with it (the per-day CSV is deleted afterwards). India only. The screen
is information only: it never changes the swing picks or the journal, and it can't be backtested
because there is no point-in-time ROE history.

ROE comes from Yahoo (`returnOnEquity`, else latest annual net income / year-end equity) and is
cached in `data/fundamentals.json` for 7 days. If a refresh fails, the old value is used and marked
"(old)". Stocks with no ROE are listed as unknown and do not pass. `--no-news` uses cached ROE only.
Settings are under `screen` in `config.yaml`.

## News check

For the final candidates only (up to 15 per scan), `scanner/news.py` collects the last 3 days of
**BSE corporate filings** (official, by ISIN → BSE scrip code) and **Google News** headlines, then
classifies them with **Gemini**, falling back to **Groq**, then to keyword matching:

- **negative** (SEBI/ED/tax action, fraud, default, results miss, downgrade, promoter selling or
  pledging, block sale, management/auditor exit, plant shutdown, USFDA warning…) → **rejected**, and
  the next-best stock takes its place. Vetoed trades are still logged in the journal (`vetoed=True`)
  so you can see whether the veto saves money.
- **positive** → flag only; news never rescues a stock that failed a technical rule.
- If the LLM says non-negative but risk keywords appear, the pick gets a `news_keyword_alert` flag.

**Pre-market recheck** (`premarket.py`, workflow at ~8:20 AM IST Mon–Fri): re-checks news from the
last 8 hours for the pending picks and sends a Telegram message: all clear, or which buy-stop to
cancel.

### News on your holdings

`holdings_news.py` (workflow **Holdings news**, 7:35 AM IST Mon–Sat and 6:05 PM IST Mon–Fri) checks
news for what you already own and sends one Telegram digest, tagged 🔴 negative / 🟢 positive for
a holder. It uses the same sources and LLM chain as the news check below (Gemini → Groq → keywords),
with a holder-focused prompt.

- **Your list:** `data/holdings.csv` (`symbol, company, kind, query`). Edit it when you buy or sell.
  ETFs set a `query` so they follow what they track (silver price, Nasdaq 100) instead of the fund name.
- **Only new news:** headlines already sent are remembered in `data/holdings_news_state.json`, so the
  evening run doesn't repeat the morning's. Monday morning looks back over the weekend.
- **Settings:** `holdings_news` in `config.yaml` (lookback, neutral items on/off, "no news" message on/off).
- **Try it:** `python holdings_news.py --no-notify` prints the digest without sending or remembering anything.
- **No repeats:** only headlines not seen in an earlier digest go to the AI; earlier ones are passed along
  as "already covered", so the same story under another outlet's headline is not flagged twice.
- **On time:** GitHub often starts scheduled jobs late, so each digest has a backup schedule, and an
  outside scheduler can start it on time (below). Automatic runs skip a morning/midday/evening digest that
  already went out; a manual run always sends.

#### Starting it on time from cron-job.org (free)

1. GitHub → Settings → Developer settings → Fine-grained tokens → new token, only this repository,
   permission **Contents: Read and write** (needed for repository_dispatch). Copy it.
2. cron-job.org → Create cronjob, two jobs (7:35 Mon–Sat and 6:05 Mon–Fri, time zone Asia/Kolkata):
   - URL `https://api.github.com/repos/imankalyanmandal/stock-scanner/dispatches`, method **POST**
   - Headers `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`
   - Body `{"event_type": "holdings-news"}`
3. A 204 response means it started. The GitHub schedules stay on as a fallback.

### Who is buying: shareholding and bulk/block deals

`scanner/ownership.py` reads two NSE sources (settings: `ownership` and `deals` in `config.yaml`):

- **Shareholding, each quarter:** promoter, FII, DII and mutual-fund holding plus the share of promoter
  holding that is pledged, from the shareholding-pattern XBRL filings (cached in `data/ownership/`).
  Promoter, FII or MF holding rising (or the pledge falling) by more than the thresholds is **positive**;
  the reverse is **negative**; both directions at once is **mixed** and not flagged. Promoter and pledge
  changes count double.
- **Bulk and block deals:** netted per client and valued in ₹ crore. A client who bought and sold about
  the same quantity is treated as intraday churn and ignored.

Where they show up:
- **Holdings digest:** `🟢 SYMBOL · Ownership: FII 10.00% → 12.00% (+2.00pp)` and
  `🔴 SYMBOL · Deals: Net selling ₹250 cr …`, sent once per new quarter or new set of deals.
- **Daily scan:** picks get green flags `ownership_up` / `deals_buying` or red flags `ownership_down` /
  `deals_selling` (deals over the last 30 days). Flags only: they never add or remove a pick.

### Quarterly results

`scanner/results.py` reads results straight from NSE's official filings, from GitHub:
- **Results calendar** (NSE board meetings with purpose "Financial Results"): a stock whose results
  are due within 14 days is rejected (`earnings_in_hold_window`). Yahoo dates are the fallback.
- **Quality checks** when a scan finds 2 or more stocks (trade picks and breakout screen together), information only:
  operating margin same or higher, sales / total expenses higher, sales higher, and sales / debt higher (or almost no debt) than the same quarter last
  year. Debt is filed twice a year, so after June and December quarters the latest balance sheet is used.
  Financial companies are marked n/a. Saved in `reports/quality_checks.csv`. Settings: `quality` in `config.yaml`.
- **Results snapshot** for each pick and watchlist stock, information only: latest quarter's revenue
  and net profit, YoY and QoQ growth, operating margin vs a year ago (not shown for banks), filing
  date. Parsed from the XBRL files of NSE's Integrated Filing (Mar-2025 quarter onwards) and the
  older Reg-33 filings, preferring consolidated figures. Cached per company in `data/results/` and
  refreshed only when a newer filing appears. Flags: `results_just_out` (filed within 3 days),
  `profit_down_yoy` (profit down >10% or a loss).

### Global (international) risk

Each scan also runs `scanner/macro.py`:
- **Overnight market moves:** S&P 500, Nasdaq, Brent crude, USD/INR, US 10-year yield, dollar index, Nikkei, Hang Seng.
- **Global headlines from the last 36 hours:** the Fed, Wall Street, crude, US tariffs, wars, FII outflows, the rupee, China, recession.

Gemini (then Groq) judges the risk of opening new longs in India and lists the NSE sectors directly
hit. Rules on the market moves set a **floor**: e.g. S&P −3% or Brent +6% overnight is "high" even
if the LLM says otherwise.

| Global risk | Effect |
|---|---|
| low | nothing |
| elevated | position size × 0.5 |
| high | no new longs today (watchlist only) |
| sector marked negative | stocks in that sector rejected (`global_sector_headwind`) |

The pre-market check repeats this with news from the last 8 hours plus the Asian open, and tells you
to hold off on buy-stops if global risk is high. None of this can be backtested (no headline
archive), so it is used only to reduce risk, never to add trades.

### Secrets

| GitHub secret | Used for | Required |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | Telegram bot | yes |
| `TELEGRAM_CHAT_ID` | Your chat | yes |
| `GEMINI_API_KEY` | News classification (first choice) | recommended |
| `GROQ_API_KEY` | News classification (fallback) | recommended |

Without either LLM key the news check still runs, on keyword matching only. After adding keys, run
the **Setup check** workflow: `reports/news_check.json` shows which sources and models work (never
the keys). Model names are in `config.yaml` under `news.llm`.

## Experiments: compare variants

`experiments.yaml` lists rule variants as overrides of `config.yaml`. `python experiments.py` (or the
**Experiments** workflow) downloads prices once, runs every variant on the same data and writes
`reports/experiments_<date>.md` (also shown on the workflow run page). It covers:

- **Swing variants:** expectancy, win rate and drawdown per variant, plus expectancy for each half of
  the period. Trust a change only if it helps in both halves.
- **Monthly momentum rotation** (`scanner/momentum.py`): top 30 by NSE-style momentum score
  (6- and 12-month return / volatility), rebalanced monthly at the next open, optional cash when
  Nifty 50 is under its 200 DMA, costs and liquid-fund yield on cash included, compared with
  Nifty 50 / Nifty 500 buy-and-hold.

`experiments_retest.yaml` (pick it in the workflow's "Variant file" box) compares buying the breakout,
waiting for a retest (`entry.mode: retest`) and half each (`split`), under the rule-based exits and the
fixed +15% / −5% exits (`exits.mode: fixed`). Its report also shows how many breakouts never gave a
retest and what skipping them cost or saved.

Pullbacks are switched off (`setups.pullback.enabled: false`) after losing money in the backtest.

## Rules

| Step | Rule | Where |
|---|---|---|
| Market regime | Strong: Nifty 50 & 500 above 20 and 50 DMA and ≥60% of universe above its 50 DMA → full size. Neutral → half size. Weak (Nifty 50 under 50 DMA or breadth <40%) → **no new longs** (watchlist only). India VIX ≥20 halves size; ≥28 blocks new longs. | `market.py` |
| Hygiene | Price ≥ ₹50, 20-day median turnover ≥ ₹10 Cr, avg volume ≥ 1 lakh, no locked-circuit day in 20 sessions, not in `data/exclude.csv` | `filters.py` |
| Trend template | Close > 50 DMA > 200 DMA, both rising, within 25% of the 52-week high, ≥30% above the 52-week low | `filters.py` |
| Leadership | RS composite (weighted 3/6/9/12-month returns) ranked across the universe; top 30% only. Scored on beating Nifty 500 over 1 and 3 months. | `filters.py` |
| Setup (required) | **Breakout:** day 1 or 2 of a close above the prior 20-bar high; base ≤15% deep; breakout volume ≥1.5× 50-day avg; close in top 25% of range. **Pullback:** ≥2 bars down from a recent high on below-average volume, low within −0.75…+0.5 ATR of a rising 20 DMA, then a green reversal day closing above the 20 DMA in the top 40% of its range. | `filters.py` |
| Not chasing | RSI ≤ 75, ≤2.5 ATR above the 20 DMA, 2-day gain ≤ 8% | `filters.py` |
| Entry | **Buy-stop** 0.1% above the signal-day high (breakouts: above the breakout high), valid 1 session. **Skip** if the stock opens more than 1.5% above the trigger. | `filters.py` |
| Stop / room | Stop under the setup low (breakout days or pullback low) − 0.1 ATR, at least 1 ATR, at most 3 ATR from the trigger. Nearest overhead resistance (any swing high, including recent ones) must be ≥2R away. | `filters.py` |
| Events | Earnings within 14 days → reject. Ex-dividend within 7 days → flag. | `pipeline.py` |
| Selection | Rank by score, max 2 per sector, top 5 | `filters.py` |
| Sizing | Qty = 1% of capital × regime/VIX multiplier ÷ (trigger − stop), capped at 20% of capital | `trade.py` |
| Exits | Book 50% at +2R and move the stop to entry; trail the rest on a close below the 20 EMA; exit if not +1R after 7 sessions; hard exit at 30 sessions. Costs: 0.25% round trip. | `trade.py` |

The score (0–100) only ranks stocks that passed every gate: RS rank, volume (expansion on
breakouts, dry-up on pullbacks), base tightness / clean 20 DMA touch, close location, nearness to
the 52-week high, beating the benchmark, room to resistance and delivery %.

## Exclusion list

`data/exclude.csv` (`symbol,reason`) is for stocks you won't trade: ASM/GSM stages, F&O ban list,
heavy promoter pledge. NSE serves those lists behind anti-bot protection, so they are maintained by
hand until a broker API is plugged in.

## Tuning

Every threshold is in `config.yaml`; the scheduler re-reads it on each run. The HTML report has a
**"Why stocks were rejected"** section. Pullbacks are often rejected by `resistance_too_close`
because the prior high is usually less than 2R away; if the backtest shows pullbacks still have a
positive expectancy, set `setups.pullback.min_room_r` lower (e.g. 1.5) rather than loosening the
global gate.

## Not covered yet

- **ASM/GSM lists, F&O ban list, promoter pledge.** Behind NSE's anti-bot protection; use
  `data/exclude.csv` meanwhile. Locked-circuit days (high = low) in the last 20 sessions are rejected.
- **Bid-ask spread / impact cost.** Not in EOD data; needs a broker API.
- **Sector indices.** Sector breadth is computed from peers in the same NSE industry within the
  universe (only for sectors with ≥5 stocks), not from official sector index prices.
- **News.** Off by default (`news.enabled`); when on it is shown for information only and never
  affects selection. `enrich.classify_news()` is a stub for an LLM classifier.
- **Regulatory / litigation / fundraising disclosures.** These need NSE corporate
  announcements, which sit behind the same anti-bot protection as above.

## Data sources

- Prices: Yahoo Finance via `yfinance` (`.NS` tickers, split/bonus/dividend adjusted) for the
  full history. It's free and unofficial, so occasional gaps happen and missing symbols are
  logged. For production, swap `data.py` to Kite/Upstox.
- **NSE's official MCP server** (`data.nse_mcp` in `config.yaml`, `scanner/nse_official.py`),
  used lightly, about 20-30 calls per scan:
  - Nifty 50, Nifty 500 and India VIX history come from NSE instead of Yahoo.
  - The latest session's OHLCV for every stock comes from NSE's bulk quotes. If Yahoo's last
    close differs by more than 0.5% it is replaced; if Yahoo hasn't published the session yet,
    NSE's bar is appended, so a late Yahoo feed no longer makes the scan stale.
    A move over `verify_gap_pct` is first checked for a split or bonus; if NSE can't rule one out, the stock waits for Yahoo.
  - The same prices feed the India paper portfolios. A session is used only once 80% of stocks and the Nifty have it.
  - Ex-dividend dates for the stocks that pass the gates come from NSE's corporate actions.

  Bulk history is deliberately *not* taken from NSE: its firewall returns HTTP 403 after a few
  hundred rapid calls, and its prices are unadjusted. Every run is capped (`max_calls`) and stops
  calling NSE after the first 403; on any failure the Yahoo data is used unchanged. The scan
  report's `nse_mcp` field shows what NSE supplied. NSE labels this data informational and
  educational, so keep it to personal use. The **NSE MCP probe** workflow (manual) lists the
  server's current tools and sample responses if NSE changes something.
- Delivery %: NSE full bhavcopy for the session date. If unavailable, the delivery score is set
  to neutral and a warning is logged.
- India VIX: from NSE (above), falling back to `^INDIAVIX` on Yahoo. If both are missing, the
  VIX rule is skipped.

Screening output only, not investment advice. Entry, stop and target are mechanical estimates.
