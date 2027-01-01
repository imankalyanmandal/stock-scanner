"""Daily scan: universe -> prices -> journal update -> regime -> gates/score -> events -> picks."""
import logging
import math
from datetime import date

import pandas as pd

from . import journal as J
from . import report
from . import retest as RT
from . import quality as Q
from . import tracker as T
from .data import download_prices, fetch_delivery
from .enrich import upcoming_events
from .news import bse_code_map, check_stock
from .screen import run_screen
from .ownership import annotate
from .results import NSEClient, get_snapshot, results_calendar, summary_line
from . import double7 as D7
from . import macro as M
from .filters import (arrays, evaluate, features, liquidity_requirements, metrics_at,
                      momentum_rank_table, rs_rank_table, select, set_liquidity)
from .market import bench_table, breadth_series, regime_at, sector_stats
from .market_calendar import expected_session
from .trade import size_position
from .universe import load_exclusions, load_universe

log = logging.getLogger(__name__)


def market_symbols(cfg: dict) -> list[str]:
    mk = cfg["market"]
    return list(mk["benchmarks"].values()) + ([mk["vix_symbol"]] if mk.get("vix_symbol") else [])


def apply_nse_official(cfg: dict, prices: dict, symbols: list[str], session):
    """Swaps in NSE's official benchmarks and latest-session bars (light MCP use, see
    scanner/nse_official.py). Mutates prices. Returns (budget or None, stats)."""
    ncfg = cfg.get("data", {}).get("nse_mcp", {})
    if not ncfg.get("enabled"):
        return None, {"enabled": False}
    from . import nse_official as NO
    b = NO.Budget(cfg)
    stats: dict = {"enabled": True}
    try:
        if ncfg.get("benchmarks", True):
            got = NO.benchmarks(b, market_symbols(cfg), cfg["data"]["period"])
            prices.update(got)
            stats["benchmarks_from_nse"] = sorted(got)
        if ncfg.get("official_close", True) and not b.blocked:
            bars = NO.official_bars(b, [s for s in symbols if s in prices],
                                    chunk=int(ncfg.get("bulk_chunk", 50)))
            stats["official_close"] = NO.patch_last_bar(
                prices, bars,
                pd.Timestamp(session).date() if session is not None else None,
                float(ncfg.get("close_tolerance_pct", 0.5)),
                verify=lambda s, d: NO.is_price_reset(b, s, d),
                verify_gap_pct=float(ncfg.get("verify_gap_pct", 8)))
    except Exception as e:      # never let NSE break the scan; yfinance data stays in place
        log.exception("NSE MCP step failed")
        stats["error"] = f"{type(e).__name__}: {e}"
    stats.update({"calls": b.calls, "blocked": b.blocked})
    oc = stats.get("official_close", {})
    log.info("NSE MCP: %d calls, benchmarks %s, close checked %s, corrected %d, appended %d%s",
             b.calls, stats.get("benchmarks_from_nse"), oc.get("checked"),
             len(oc.get("corrected", [])), len(oc.get("appended", [])),
             " (BLOCKED)" if b.blocked else "")
    return (None if b.blocked else b), stats


def price_args(cfg: dict) -> dict:
    """Extra download_prices() arguments for markets other than NSE."""
    sfx = cfg["data"].get("symbol_suffix", ".NS")
    return {} if sfx == ".NS" else {"suffix": sfx}


MIN_COVERAGE = 0.8      # share of stocks that must have a session's prices before it is scanned


def last_complete_session(cfg: dict, prices: dict, symbols: list[str], cutoff):
    """Newest session up to `cutoff` that at least MIN_COVERAGE of the stocks and the main index have.

    Yahoo publishes a session stock by stock over several hours. Scanning a half-published one would skip
    the missing stocks and still mark the session as done.
    """
    mk = cfg["market"]
    main = prices.get(mk["benchmarks"].get(mk.get("primary_benchmark", "nifty50")))
    stocks = [prices[s] for s in symbols if s in prices and len(prices[s])]
    cut = pd.Timestamp(cutoff)
    for _ in range(10):
        lasts = [f.index[f.index <= cut][-1] for f in stocks if (f.index <= cut).any()]
        if not lasts:
            break
        newest = max(lasts)
        share = sum(t == newest for t in lasts) / len(lasts)
        if share >= MIN_COVERAGE and (main is None or newest in main.index):
            return newest.date()
        log.warning("Session %s is incomplete (%.0f%% of stocks, main index %s); using the one before",
                    newest.date(), share * 100, "ok" if main is not None and newest in main.index else "missing")
        cut = newest - pd.Timedelta(days=1)
    return pd.Timestamp(cutoff).date()


def latest_prices(cfg: dict, symbols: list[str], expected):
    """Prices for a live run: Yahoo plus NSE's official latest session. Returns (prices, cutoff, budget, stats)."""
    prices = download_prices(symbols + market_symbols(cfg), period=cfg["data"]["period"], **price_args(cfg))
    # During market hours Yahoo already has today's half-finished bar, which would hide a missing `expected` bar
    end = pd.Timestamp(expected)
    for s in symbols:
        if s in prices:
            prices[s] = prices[s][prices[s].index <= end]
    budget, stats = apply_nse_official(cfg, prices, symbols, expected)
    return prices, last_complete_session(cfg, prices, symbols, expected), budget, stats


def load_market_data(cfg: dict, symbols: list[str], period: str, prices: dict | None = None,
                     liquidity: dict | None = None, cutoff=None):
    """Download prices (unless given) and build features. Returns (feats, benchmarks, vix_close).

    cutoff: drop bars after this date. The live scan passes the last *completed* session, so a
    run that starts during market hours never treats today's half-finished bar as a session.
    """
    mk = cfg["market"]
    bench_syms = mk["benchmarks"]
    vix_sym = mk.get("vix_symbol")
    prices = dict(prices) if prices is not None else \
        download_prices(symbols + market_symbols(cfg), period=period, **price_args(cfg))
    if cutoff is not None:
        cut = pd.Timestamp(cutoff)
        prices = {k: v[v.index <= cut] for k, v in prices.items()}
    benchmarks = {k: prices.pop(v) for k, v in bench_syms.items() if v in prices}
    vix_df = prices.pop(vix_sym, None) if vix_sym else None
    main = mk.get("primary_benchmark", "nifty50")
    if main not in benchmarks:
        raise RuntimeError(f"{main} benchmark data missing; cannot judge the market")
    rs_key = mk.get("rs_benchmark", main)
    rs_close = benchmarks.get(rs_key, benchmarks[main])["Close"]
    feats = {}
    for s in symbols:
        if s in prices:
            f = features(prices[s], cfg, rs_close)
            if f is not None:
                feats[s] = f
    set_liquidity(feats, liquidity)
    vix = vix_df["Close"].astype(float) if vix_df is not None and len(vix_df) else None
    return feats, benchmarks, vix


def _bench_at(benchmarks: dict, ts) -> dict:
    out = {}
    for k, df in benchmarks.items():
        t = bench_table(df).loc[:ts]
        out[k] = t.iloc[-1].to_dict() if len(t) else None
    return out


def _vix_at(vix, ts):
    if vix is None:
        return None
    v = vix.loc[:ts]
    return float(v.iloc[-1]) if len(v) else None


def tracker_prices(trades: list[dict], feats: dict, cfg: dict | None = None) -> dict:
    """Daily bars for every active tracked stock; downloads any that fell out of the universe."""
    want = {r["symbol"] for r in trades if r["status"] in T.ACTIVE}
    out = {s: feats[s] for s in want if s in feats}
    missing = sorted(want - set(out))
    if missing:
        try:
            raw = download_prices(missing, period="6mo", **(price_args(cfg) if cfg else {}))
            out.update({s: RT.with_indicators(df.rename(columns=str.lower)) for s, df in raw.items()})
        except Exception as e:  # noqa: BLE001 - tracking must never break the scan
            log.warning("tracker: price download failed for %s: %s", missing, e)
    return out


def use_fixed_levels(p: dict, cfg: dict) -> None:
    """exits.mode fixed: show and size the trade with the stop and target it will really use."""
    ex = cfg["exits"]
    if ex.get("mode", "rules") != "fixed":
        return
    p["stop"] = p["trigger"] * (1 - ex["stoploss_pct"] / 100)
    p["t1"] = p["trigger"] * (1 + ex["target_pct"] / 100)
    p["risk_per_share"] = p["trigger"] - p["stop"]
    if p.get("atr"):
        p["stop_atr"] = p["risk_per_share"] / p["atr"]


def exit_plan_text(p: dict, cfg: dict) -> str:
    ex = cfg["exits"]
    if ex.get("mode", "rules") == "fixed":
        return (f"Buy-stop {p['trigger']:.2f} (skip if it opens above {p['max_entry']:.2f}). "
                f"Sell all at {p['t1']:.2f} (+{ex['target_pct']:g}%) or {p['stop']:.2f} "
                f"(-{ex['stoploss_pct']:g}%), whichever comes first.")
    return (f"Buy-stop {p['trigger']:.2f} (skip if it opens above {p['max_entry']:.2f}). "
            f"Stop {p['stop']:.2f}. Book {ex['partial_pct']}% at {p['t1']:.2f} "
            f"({ex['partial_r']:g}R), move stop to entry, trail the rest on a close below "
            f"{ex['trail_ma'].upper()}. Exit if not +{ex['time_stop_min_r']:g}R after "
            f"{ex['time_stop_days']} sessions.")


def run(cfg: dict, with_news: bool = True, limit: int | None = None, force: bool = False) -> dict:
    out_cfg, jcfg = cfg["output"], cfg["journal"]
    universe = load_universe(cfg["universe"]["indexes"], out_cfg["data_dir"])
    if limit:
        universe = universe.head(limit)
    symbols = universe["symbol"].tolist()
    excluded = load_exclusions(cfg["universe"].get("exclude_file"))
    log.info("Universe: %d stocks (%d on the exclusion list)", len(symbols), len(excluded))

    expected = expected_session(cfg)     # last session that is complete right now
    prices, cutoff, nse_budget, nse_stats = latest_prices(cfg, symbols, expected)
    feats, benchmarks, vix = load_market_data(cfg, symbols, cfg["data"]["period"], prices,
                                              liquidity=liquidity_requirements(universe, cfg),
                                              cutoff=cutoff)
    if not feats:
        raise RuntimeError("No usable price data")
    last_ts = max(f.index[-1] for f in feats.values())
    session = pd.Timestamp(last_ts).date().isoformat()

    # journal: replay open trades with the new prices before adding today's picks
    jdf = J.update(J.load(jcfg["path"]), feats, cfg)
    # an older session counts as done too: incomplete prices can make a later run fall back to the day before
    scanned = J.last_session(jcfg["state_path"]) or ""
    duplicate = (not force) and scanned >= session

    # trade tracker: move every tracked BUY forward with the new prices (target / stoploss)
    tcfg = T.settings(cfg)
    trades = T.load(tcfg["path"]) if tcfg["enabled"] else None
    # the same picks tracked a second time with other exits, in its own files; never alerted on Telegram
    wide_cfg = {**cfg, "tracker": cfg.get("tracker_wide") or {"enabled": False}}
    wide = T.load(T.settings(wide_cfg)["path"]) if T.settings(wide_cfg)["enabled"] else None
    breadth = breadth_series(feats)

    def can_buy(ts):
        return regime_at(_bench_at(benchmarks, ts), breadth.get(ts, math.nan), _vix_at(vix, ts),
                         cfg)["allow_new_longs"]
    if wide:
        T.update(wide, tracker_prices(wide, feats, cfg), wide_cfg, cutoff=cutoff, can_buy=can_buy)
    if trades:
        T.update(trades, tracker_prices(trades, feats, cfg), cfg, cutoff=cutoff, can_buy=can_buy)
    dip = D7.run_all(cfg, feats, benchmarks, universe) if cfg.get("double7") else None      # US only
    stale = session < expected.isoformat() and scanned < expected.isoformat()

    regime = regime_at(_bench_at(benchmarks, last_ts),
                       breadth.get(last_ts, math.nan), _vix_at(vix, last_ts), cfg)
    log.info("Session %s | regime=%s breadth50=%.1f%% vix=%s size=%.2f", session,
             regime["regime"], regime["breadth_pct"], regime["vix"], regime["size_mult"])

    # global (international) risk: can shrink size, block new longs, or reject whole sectors
    gm = None
    if with_news and cfg.get("macro", {}).get("enabled"):
        try:
            gm = M.assess(cfg, sorted(set(universe["industry"].astype(str))))
            regime = M.apply(regime, gm, cfg)
            log.info("Global risk %s (%s): %s", gm["risk"], gm["method"], gm.get("summary"))
        except Exception as e:  # never let the global check break the scan
            log.exception("global check failed")
            gm = {"risk": "unknown", "summary": f"global check failed: {type(e).__name__}",
                  "sector_impacts": [], "method": "-", "moves": {}}
    neg_sectors = M.negative_sectors(gm)
    pos_sectors = {x["sector"] for x in (gm or {}).get("sector_impacts", []) if x["direction"] == "positive"}

    ranks = rs_rank_table(feats, cfg)
    rank_today = ranks.loc[last_ts] if last_ts in ranks.index else pd.Series(dtype=float)
    moms = momentum_rank_table(feats, cfg)
    mom_today = moms.loc[last_ts] if last_ts in moms.index else pd.Series(dtype=float)
    info = universe.set_index("symbol")
    current = {s: f for s, f in feats.items() if f.index[-1] == last_ts}
    regime["sectors"] = sector_stats([
        {"industry": info.at[s, "industry"],
         "above50": bool(f["close"].iloc[-1] > f["sma50"].iloc[-1])} for s, f in current.items()])

    delivery = fetch_delivery(date.fromisoformat(session)) if cfg["data"].get("delivery", True) else {}
    passed, rejected = [], []
    for s in symbols:
        if s not in feats:
            rejected.append({"symbol": s, "reasons": ["no_data_or_short_history"]})
            continue
        if s not in current:
            rejected.append({"symbol": s, "reasons": ["stale_data"]})
            continue
        f = current[s]
        m = metrics_at(arrays(f), len(f) - 1, cfg, rank_today.get(s), mom_today.get(s))
        if m is None:
            rejected.append({"symbol": s, "reasons": ["insufficient_history"]})
            continue
        ind = info.at[s, "industry"]
        ev = evaluate(m, cfg, regime["sectors"].get(ind), delivery.get(s), excluded.get(s.upper()))
        if ind in neg_sectors:
            if cfg["macro"].get("reject_negative_sectors", True):
                ev["reject_reasons"].append("global_sector_headwind")
            else:
                ev["flags"].append("global_sector_headwind")
        elif ind in pos_sectors:
            ev["flags"].append("global_sector_tailwind")
        row = {"symbol": s, "company": info.at[s, "company"], "industry": ind,
               "indexes": info.at[s, "indexes"], **m, **ev}
        if ev["reject_reasons"]:
            rejected.append({"symbol": s, "reasons": ev["reject_reasons"]})
        else:
            passed.append(row)

    # event risk on the survivors (network-heavy, so only here)
    ecfg, rcfg = cfg["events"], cfg.get("results", {})
    ref = date.fromisoformat(session)
    nse, nse_cal = None, None
    if rcfg.get("enabled") and with_news and passed:
        nse = NSEClient(delay=rcfg.get("request_delay_sec", 1.0))
        if rcfg.get("calendar", "nse") == "nse":
            try:   # official board-meeting dates for results; Yahoo dates are the fallback
                nse_cal = results_calendar(nse)
            except Exception as e:
                log.warning("NSE results calendar unavailable, using Yahoo dates: %s", e)
    survivors = []
    for p in passed:
        p["events"] = upcoming_events(p["symbol"], ref,
                                      max(ecfg["earnings_window_days"], ecfg["dividend_flag_days"]),
                                      *price_args(cfg).values(),
                                      **({"nse": nse_budget, "need_earnings": nse_cal is None}
                                         if nse_budget and cfg["data"]["nse_mcp"].get("dividends", True) else {}))
        if nse_cal is not None:
            p["events"] = [e for e in p["events"] if e["type"] != "earnings"] + [
                {"type": "earnings", "date": d, "source": "nse"}
                for d in nse_cal.get(p["symbol"].upper(), []) if d >= session]
        days = {}
        for e in p["events"]:
            dd = (date.fromisoformat(e["date"]) - ref).days
            days[e["type"]] = min(days.get(e["type"], 10 ** 6), dd)
        if "earnings" in days and days["earnings"] <= ecfg["earnings_window_days"]:
            if ecfg.get("reject_earnings", True):
                rejected.append({"symbol": p["symbol"], "reasons": ["earnings_in_hold_window"]})
                continue
            p["flags"].append("earnings_soon")
        if days.get("ex_dividend", 99) <= ecfg["dividend_flag_days"]:
            p["flags"].append("ex_dividend_soon")
        survivors.append(p)

    notes = []
    blocked = not regime["allow_new_longs"]
    if blocked:
        rejected += [{"symbol": p["symbol"], "reasons": ["regime_block"]} for p in survivors]
        notes.append(f"No new longs today ({regime['block_reason']}). "
                     "Setups shown as a watchlist only.")

    def choose(rows):
        if blocked:
            ranked = sorted(rows, key=lambda r: -r["score"])
            return ranked[:cfg["selection"]["top_n"]], []
        return select(rows, cfg)

    # news veto: check the would-be picks, drop negatives, re-select until the list is clean
    ncfg = cfg["news"]
    news_on = with_news and ncfg.get("enabled", False)
    vetoed, checked = [], set()
    codes = bse_code_map(out_cfg["data_dir"]) if news_on and survivors \
        and ncfg.get("sources", {}).get("bse", True) else {}
    while True:
        gone = {id(v) for v in vetoed}
        chosen, dropped = choose([p for p in survivors if id(p) not in gone])
        todo = [p for p in chosen if p["symbol"] not in checked]
        if not news_on or not todo or len(checked) >= ncfg.get("max_stocks", 15):
            break
        for p in todo:
            checked.add(p["symbol"])
            isin = info.at[p["symbol"], "isin"] if "isin" in info.columns else None
            p["news"] = check_stock(p["symbol"], p["company"], isin, cfg, codes)
            if p["news"]["keyword_alert"]:
                p["flags"].append("news_keyword_alert")
            if p["news"]["verdict"] == "positive":
                p["flags"].append("positive_news")
            if p["news"]["verdict"] == "negative" and ncfg.get("reject_negative", True):
                vetoed.append(p)
                rejected.append({"symbol": p["symbol"], "reasons": ["negative_news"]})
    for p in chosen:
        p.setdefault("news", {"verdict": "off" if not news_on else "unchecked", "items": []})
        if p["news"]["verdict"] == "unchecked":
            p["flags"].append("news_unchecked")
    if not blocked:
        rejected += dropped
    picks, watchlist = ([], chosen) if blocked else (chosen, [])

    for p in picks + watchlist + vetoed:
        use_fixed_levels(p, cfg)
    for p in picks + vetoed:
        p.update(size_position(p["trigger"], p["stop"], cfg, regime["size_mult"]))
        p["exit_plan"] = exit_plan_text(p, cfg)

    # quarterly results snapshot (information only; never changes the selection)
    if rcfg.get("enabled") and with_news:
        for p in picks + watchlist:
            try:
                p["results"] = get_snapshot(nse, p["symbol"], cfg)
            except Exception as e:
                p["results"] = {"error": f"{type(e).__name__}"}
            p["results_line"] = summary_line(p["results"])
            r = p["results"]
            if r.get("filed") and (ref - date.fromisoformat(r["filed"])).days <= 3:
                p["flags"].append("results_just_out")
            if r.get("loss") or (r.get("profit_yoy_pct") is not None and r["profit_yoy_pct"] < -10):
                p["flags"].append("profit_down_yoy")
            nxt = sorted(d for d in (nse_cal or {}).get(p["symbol"].upper(), []) if d >= session)
            p["next_results"] = nxt[0] if nxt else None

    # who is buying: shareholding changes and bulk/block deals (flags only; never changes the selection)
    if with_news and (cfg.get("ownership", {}).get("enabled") or cfg.get("deals", {}).get("enabled")):
        try:
            annotate(picks + watchlist,
                     nse or NSEClient(delay=cfg.get("ownership", {}).get("request_delay_sec", 1.0)), cfg, ref)
        except Exception as e:  # noqa: BLE001 - extra information must never break the scan
            log.warning("ownership/deals annotation failed: %s", e)

    if not duplicate:
        jdf = J.add_picks(jdf, picks, session, regime)
        if not blocked:   # log vetoed trades too, to measure whether the veto saves money
            jdf = J.add_picks(jdf, vetoed, session, regime, vetoed=True)
    J.save(jdf, jcfg["path"])
    if trades is not None:
        if not duplicate:
            trades = T.add_picks(trades, picks, session, tcfg["strategies"])
        T.save(trades, cfg)
    if wide is not None:
        if not duplicate:
            wide = T.add_picks(wide, picks, session, T.settings(wide_cfg)["strategies"])
        T.save(wide, wide_cfg)
    J.mark_session(jcfg["state_path"], max(session, scanned))

    if stale:
        notes.append(f"Price data is behind: latest session in the data is {session}, "
                     f"but {expected.isoformat()} was a trading day. The data source is lagging.")
    if duplicate:
        notes.append("Same session as the previous run; picks were not added to the journal again.")

    # breakout quality screen (information only; never changes the selection)
    screen = None
    if cfg.get("screen", {}).get("enabled"):
        try:
            screen = run_screen(current, info, cfg, excluded, fetch=with_news)
            log.info("Screen: %d breakouts, %d above 200 DMA, %d passed, %d ROE unknown",
                     screen["breakouts"], screen["above_200dma"], len(screen["passed"]),
                     len(screen["roe_unknown"]))
        except Exception as e:  # never let the screen break the scan
            log.exception("screen failed")
            screen = {"error": f"{type(e).__name__}: {e}"}

    # extra company checks when several stocks were found (information only; never changes the selection)
    quality = []
    if cfg.get("quality", {}).get("enabled") and with_news and not duplicate:
        try:
            qc = nse or NSEClient(delay=rcfg.get("request_delay_sec", 1.0))
            quality = Q.run(picks, (screen or {}).get("passed") or [], cfg, lambda s: get_snapshot(qc, s, cfg))
            if quality:
                Q.save(quality, session, cfg["quality"]["path"])
                log.info("Quality checks: %s", ", ".join(f"{r['symbol']} {r['score']}" for r in quality))
        except Exception:  # noqa: BLE001 - extra information must never break the scan
            log.exception("quality checks failed")

    result = {"session": session, "regime": regime, "picks": picks, "watchlist": watchlist,
              "nse_mcp": nse_stats,
              "rejected": rejected, "universe_size": len(symbols), "evaluated": len(current),
              "passed_gates": len(passed), "min_score": cfg["selection"]["min_score"],
              "currency": cfg["market"].get("currency", "₹"),
              "vix_label": cfg["market"].get("vix_label", "India VIX"),
              "double7": dip, "duplicate": duplicate, "note": " ".join(notes), "macro": gm,
              "screen": screen, "quality": quality,
              "stale": {"session": session, "expected": expected.isoformat()} if stale else None,
              "news_vetoed": [{"symbol": p["symbol"], "company": p["company"],
                               "reason": p["news"].get("reason"),
                               "headline": p["news"].get("key_headline"),
                               "method": p["news"].get("method")} for p in vetoed],
              "journal": J.summary(jdf),
              "tracker": {"summary": T.summary(trades), "lines": T.summary_lines(trades)}
              if trades is not None else None}
    report.write(result, out_cfg["dir"])
    log.info("Done: %d picks, %d passed gates, %d rejected", len(picks), len(passed), len(rejected))
    return result
