"""Run several rule variants on one price download and compare them side by side.

Variants are config overrides (deep-merged into config.yaml) listed in experiments.yaml.
Each breakout variant also reports expectancy for the first and second half of the
period separately: a change that only helps in one half is probably noise.
"""
import json
import logging
from datetime import date
from pathlib import Path

import pandas as pd

from .backtest import run_backtest
from . import combine as CB
from .config import deep_merge
from .dips import only_after_joining, run_dips
from .trade_stats import slot_account
from .membership import coverage, load_spells, only_while_member
from .data import download_prices
from .momentum import run_momentum
from .pipeline import load_market_data, market_symbols, price_args
from .trade import trade_stats
from .filters import liquidity_requirements
from .universe import load_universe

log = logging.getLogger(__name__)


def _subset(universe: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Rows of the downloaded universe that belong to this variant's `universe.indexes`."""
    keys = set(cfg["universe"]["indexes"])
    mask = universe["indexes"].astype(str).str.split(",").apply(lambda xs: bool(keys & {x.strip() for x in xs}))
    return universe[mask]


def _halves(tdf: pd.DataFrame, period: list[str]) -> tuple[dict, dict]:
    closed = tdf[tdf["status"] == "closed"] if not tdf.empty else tdf
    if closed.empty:
        return {"trades": 0}, {"trades": 0}
    mid = pd.Timestamp(period[0]) + (pd.Timestamp(period[1]) - pd.Timestamp(period[0])) / 2
    sd = pd.to_datetime(closed["signal_date"])
    return trade_stats(closed[sd < mid]), trade_stats(closed[sd >= mid])


def _members(feats: dict, spells: dict, cfg: dict) -> dict:
    g, sc = cfg["gates"], (cfg["universe"].get("liquidity_overrides") or {}).get("niftysmallcap250") or {}
    base = (g["min_median_turnover_cr"], g["min_avg_volume"])
    return only_while_member(feats, spells["index"], spells.get("smallcap"),
                             (sc.get("min_median_turnover_cr", base[0]), sc.get("min_avg_volume", base[1])), base)


def run_experiments(cfg: dict, spec: dict, universe: pd.DataFrame | None = None,
                    prices: dict | None = None, limit: int | None = None,
                    out_dir: str | None = None) -> dict:
    period = spec.get("period", cfg["backtest"]["period"])
    cfg = deep_merge(cfg, spec.get("config") or {})
    if spec.get("benchmarks"):          # replaces the market's own list
        cfg["market"]["benchmarks"] = dict(spec["benchmarks"])
    if universe is None:
        universe = load_universe(cfg["universe"]["indexes"], cfg["output"]["data_dir"])
    if limit:
        universe = universe.head(limit)
    symbols = universe["symbol"].tolist()
    today, spells, cover = set(symbols), None, None
    if spec.get("membership"):          # research: every stock that was ever a member, not only today's
        spells = {k: load_spells(v) for k, v in spec["membership"].items()}
        symbols += sorted(set(spells["index"]["symbol"]) - today)
    if prices is None:
        prices = download_prices(symbols + market_symbols(cfg), period=period,
                                 **price_args(cfg))
    cfg = deep_merge(cfg, {"backtest": {"period": period}})

    test_from = pd.Timestamp(spec["test_from"]) if spec.get("test_from") else None
    breakout, errors, logs = {}, {}, {}
    for name, over in (spec.get("breakout_variants") or {}).items():
        log.info("Breakout variant %s", name)
        try:
            vcfg = deep_merge(cfg, over)
            how, uni = vcfg["backtest"].get("stocks"), _subset(universe, vcfg)
            prepare = None
            if how == "joined":
                dates = dict(zip(uni["symbol"], uni["joined"]))
                prepare = lambda f, dates=dates: only_after_joining(f, dates)     # noqa: E731
            elif how == "members":
                extra = [s for s in symbols if s not in today]
                uni = pd.concat([uni, pd.DataFrame({"symbol": extra, "industry": extra, "indexes": ""})], ignore_index=True)
                prepare = lambda f: _members(f, spells, cfg)                      # noqa: E731
            res = run_backtest(vcfg, universe=uni, prices=prices, write=False, prepare=prepare,
                               start=spec.get("test_from"))
        except Exception as e:  # one broken variant shouldn't sink the whole run
            log.exception("variant %s failed", name)
            errors[name] = f"{type(e).__name__}: {e}"
            continue
        tdf = res.pop("trades_df")
        logs[name] = tdf
        h1, h2 = _halves(tdf, res["period"])
        done = tdf[tdf["status"].isin(["closed", "open"])] if len(tdf) else tdf
        if len(done) and done["pct_return"].notna().all():
            res["overall"]["account"] = slot_account(done, vcfg["sizing"]["max_open_positions"], vcfg["exits"]["cost_pct"],
                                                     cfg["momentum"].get("cash_yield_pct", 0), *res["period"])
            res["overall"]["open_at_end"] = int((done["status"] == "open").sum())
            net = done["pct_return"].astype(float) - vcfg["exits"]["cost_pct"]
            yr = pd.to_datetime(done["signal_date"])
            mid = pd.Timestamp(res["period"][0]) + (pd.Timestamp(res["period"][1]) - pd.Timestamp(res["period"][0])) / 2
            res["overall"].update(          # open trades included at their last price
                avg_pct_1st_half=round(float(net[yr < mid].mean()), 2), avg_pct_2nd_half=round(float(net[yr >= mid].mean()), 2),
                avg_pct_with_open=round(float(net.mean()), 2),
                avg_pct_by_signal_year={int(k): [round(float(v.mean()), 1), len(v)] for k, v in net.groupby(yr.dt.year)})
        monthly = None
        if name in {x for pair in (spec.get("blends") or {}).values() for x in pair} and len(done):
            monthly = CB.monthly(CB.daily_account(done, prices, vcfg["sizing"]["max_open_positions"], vcfg["exits"]["cost_pct"],
                                                  cfg["momentum"].get("cash_yield_pct", 0), *res["period"]))
        breakout[name] = {"equity_monthly": monthly, "overrides": over, "period": res["period"], "overall": res["overall"],
                          "by_setup": res["by_setup"], "first_half": h1, "second_half": h2,
                          "exit_reasons": res["exit_reasons"], "retest": res.get("retest") or {}, "by_year": res["by_year"]}

    momentum, dips = {}, {}
    joined = dict(zip(universe["symbol"], universe["joined"])) if "joined" in universe else {}
    if spec.get("momentum_variants") or spec.get("dip_variants"):
        feats, benchmarks, _ = load_market_data(cfg, symbols, period, prices,
                                                liquidity_requirements(universe, cfg))
        if spells:
            member_feats = _members(feats, spells, cfg)
            days = next(iter(benchmarks.values())).index[cfg["backtest"]["warmup_bars"]:]
            cover = coverage(feats, spells["index"], days)
            log.info("Index members with price data, %% by year: %s", cover)
            feats = {s: f for s, f in feats.items() if s in today}
        for name, over in (spec.get("momentum_variants") or {}).items():
            log.info("Momentum variant %s", name)
            try:
                vcfg = deep_merge(cfg, over)
                keep = set(_subset(universe, vcfg)["symbol"])
                use = {s: f for s, f in feats.items() if s in keep}
                if vcfg["momentum"].get("joined_only"):
                    use = only_after_joining(use, joined)
                if vcfg["momentum"].get("members_only"):
                    use = member_feats
                momentum[name] = {"overrides": over, "stocks": len(keep),
                                  **run_momentum(use,
                                                 benchmarks, vcfg, start=test_from)}
            except Exception as e:
                log.exception("variant %s failed", name)
                errors[name] = f"{type(e).__name__}: {e}"

        for name, over in (spec.get("dip_variants") or {}).items():
            log.info("Dip variant %s", name)
            try:
                use = only_after_joining(feats, joined) if over.get("joined_only") else feats
                if over.get("members_only"):
                    use = member_feats
                dips[name] = run_dips(use, cfg, over, dates_from=test_from, index_close=benchmarks[
                    cfg["market"].get("primary_benchmark", "nifty50")]["Close"])
                dips[name].pop("trades_df")
            except Exception as e:
                log.exception("variant %s failed", name)
                errors[name] = f"{type(e).__name__}: {e}"

    curves = {n: x.get("equity_monthly") for g in (breakout, momentum, dips) for n, x in g.items()}
    blends = {}
    for name, pair in (spec.get("blends") or {}).items():
        idle = [x for x in pair if x not in errors and not curves.get(x)]
        if idle:
            errors[name] = f"no trades in {', '.join(idle)}"
            continue
        try:
            blends[name] = CB.blend(*(curves[x] for x in pair)) | {"of": list(pair)}
        except Exception as e:  # noqa: BLE001
            log.exception("blend %s failed", name)
            errors[name] = f"{type(e).__name__}: {e}"
    checks = CB.verdicts(breakout, spec["pass_rule"]) if spec.get("pass_rule") else {}
    overlap = CB.overlaps(logs, spec["overlap"]) if spec.get("overlap") else {}
    result = {"blends": blends, "pass_check": checks, "overlap": overlap, "run_date": date.today().isoformat(), "period_setting": period,
              "symbols": len(symbols), "breakout": breakout, "momentum": momentum, "dips": dips, "member_price_coverage_pct": cover,
              "errors": errors}
    d = Path(out_dir or cfg["output"]["dir"])
    d.mkdir(parents=True, exist_ok=True)
    tag = spec.get("name") or ("blend" if not spec.get("breakout_variants") else "")
    stem = d / f"experiments_{result['run_date']}{'_' + tag if tag else ''}"
    stem.with_suffix(".json").write_text(json.dumps(result, indent=2, default=str))
    md = to_markdown(result)
    stem.with_suffix(".md").write_text(md)
    result["files"] = {"md": str(stem.with_suffix(".md")), "json": str(stem.with_suffix(".json"))}
    result["markdown"] = md
    return result


def _v(x, suffix=""):
    return "–" if x is None else f"{x}{suffix}"


def to_markdown(r: dict) -> str:
    L = [f"# Strategy experiments ({r['run_date']})", "",
         f"{r['symbols']} stocks, data period {r['period_setting']}. Same prices for every variant.", ""]
    if r["breakout"]:
        any_p = next(iter(r["breakout"].values()))["period"]
        L += [f"## Swing variants ({any_p[0]} to {any_p[1]})", "",
              "Expectancy is average R per trade after costs. **1st / 2nd half** splits the period "
              "in two: a real improvement should show up in both.", "",
              "| Variant | Trades | Win % | Avg win R | Avg loss R | Expectancy R | 1st half | 2nd half | Profit factor | Return % (1% risk) | Max DD % |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for name, b in r["breakout"].items():
            o, h1, h2 = b["overall"], b["first_half"], b["second_half"]
            L.append(f"| {name} | {o.get('trades', 0)} | {_v(o.get('win_rate_pct'))} | "
                     f"{_v(o.get('avg_win_r'))} | {_v(o.get('avg_loss_r'))} | **{_v(o.get('expectancy_r'))}** | "
                     f"{_v(h1.get('expectancy_r'))} ({h1.get('trades', 0)}) | "
                     f"{_v(h2.get('expectancy_r'))} ({h2.get('trades', 0)}) | {_v(o.get('profit_factor'))} | "
                     f"{_v(o.get('return_pct_simple'))} | {_v(o.get('max_drawdown_pct'))} |")
        L += ["", "In money terms: average return per trade after costs, and the total when no stock gets more "
              "than the maximum position size. Use this table to compare variants whose stops differ, because "
              "1R is a different amount of money in each.", "",
              "| Variant | Avg return % per trade | Total return % (position cap) | Max DD % (position cap) | Avg sessions held |",
              "|---|---|---|---|---|"]
        for name, b in r["breakout"].items():
            o = b["overall"]
            L.append(f"| {name} | **{_v(o.get('avg_return_pct'))}** | {_v(o.get('return_capped_pct'))} | "
                     f"{_v(o.get('max_drawdown_capped_pct'))} | {_v(o.get('avg_bars_held'))} |")
        watched = {n: b["retest"] for n, b in r["breakout"].items() if b.get("retest")}
        if watched:
            L += ["", "What happened to the breakouts that waited for a retest. **Missed** = never bought; the "
                  "average is what buying them at the breakout would have made, so a positive number is the cost of waiting.", "",
                  "| Variant | Breakouts watched | Bought | Failed first | No retest in time | Missed: winners / trades | Missed: avg return % |",
                  "|---|---|---|---|---|---|---|"]
            L += [f"| {n} | {w['signals']} | {w['bought']} | {w['failed_breakout']} | {w['expired']} | "
                  f"{w.get('missed_winners', 0)} / {w.get('missed_trades', 0)} | {_v(w.get('missed_avg_pct'))} |"
                  for n, w in watched.items()]
        L += ["", "Variant settings:", ""]
        L += [f"- **{n}**: `{json.dumps(b['overrides'])}`" for n, b in r["breakout"].items()]
        L.append("")
    L += CB.to_markdown(r)
    if r.get("member_price_coverage_pct"):
        L += ["Index members with price data, % by year (the rest left the market and is missing): "
              + ", ".join(f"{y}: {v}" for y, v in r["member_price_coverage_pct"].items()), ""]
    if r.get("dips"):
        p = next(iter(r["dips"].values()))["period"]
        L += [f"## Buy-the-dip rules ({p[0]} to {p[1]})", "",
              "All per-trade figures are after costs. No stoploss unless the variant sets one.", "",
              "| Variant | Trades | Win % | Avg % per trade | Avg win % | Avg loss % | Worst trade % | Avg sessions | 1st half avg % (win %) | 2nd half avg % (win %) | Return % a year | Max DD % | Invested % |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for name, d in r["dips"].items():
            o, h1, h2, a = d["overall"], d["first_half"], d["second_half"], d["account"]
            L.append(f"| {name} | {o['trades']} | {_v(o.get('win_rate_pct'))} | **{_v(o.get('avg_pct'))}** | "
                     f"{_v(o.get('avg_win_pct'))} | {_v(o.get('avg_loss_pct'))} | {_v(o.get('worst_pct'))} | {_v(o.get('avg_bars'))} | "
                     f"{_v(h1.get('avg_pct'))} ({_v(h1.get('win_rate_pct'))}) | {_v(h2.get('avg_pct'))} ({_v(h2.get('win_rate_pct'))}) | "
                     f"**{_v(a.get('cagr_pct'))}** | {_v(a.get('max_drawdown_pct'))} | {d['invested_pct']} |")
        L.append("")
    if r["momentum"]:
        first = next(iter(r["momentum"].values()))
        L += [f"## Monthly momentum rotation ({first['period'][0]} to {first['period'][1]})", "",
              "| Strategy | CAGR % | Volatility % | Max drawdown % | Worst year % | Return / vol | Months in cash % | Avg turnover % |",
              "|---|---|---|---|---|---|---|---|"]
        for name, m in r["momentum"].items():
            s = m["strategy"]
            L.append(f"| {name} | **{_v(s.get('cagr_pct'))}** | {_v(s.get('vol_pct'))} | "
                     f"{_v(s.get('max_drawdown_pct'))} | {_v(s.get('worst_year_pct'))} | "
                     f"{_v(s.get('return_over_vol'))} | {m['months_in_cash_pct']} | {m['avg_turnover_pct']} |")
        for k, s in first["benchmarks"].items():
            L.append(f"| {k} (buy & hold) | **{_v(s.get('cagr_pct'))}** | {_v(s.get('vol_pct'))} | "
                     f"{_v(s.get('max_drawdown_pct'))} | {_v(s.get('worst_year_pct'))} | "
                     f"{_v(s.get('return_over_vol'))} | – | – |")
        L += ["", "Per trade, after costs (a trade runs from the first buy to the full exit):", "",
              "| Strategy | Closed trades | Win % | Avg % | Avg win % | Avg loss % | Worst % | Avg sessions | Win % 1st / 2nd half | Exits |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for name, m in r["momentum"].items():
            t = m["trades"]
            L.append(f"| {name} | {t['trades']} | **{_v(t.get('win_rate_pct'))}** | {_v(t.get('avg_pct'))} | {_v(t.get('avg_win_pct'))} | "
                     f"{_v(t.get('avg_loss_pct'))} | {_v(t.get('worst_pct'))} | {_v(t.get('avg_bars'))} | "
                     f"{_v(m['trades_first_half'].get('win_rate_pct'))} / {_v(m['trades_second_half'].get('win_rate_pct'))} | {t.get('exits', {})} |")
        years = sorted({y for m in r["momentum"].values() for y in m["strategy"].get("yearly_pct", {})})
        rows = {n: m["strategy"].get("yearly_pct", {}) for n, m in r["momentum"].items()}
        rows.update({f"{k} B&H": s.get("yearly_pct", {}) for k, s in first["benchmarks"].items()})
        L += ["", "Calendar-year returns (%):", "",
              "| | " + " | ".join(str(y) for y in years) + " |",
              "|---|" + "---|" * len(years)]
        for n, yr in rows.items():
            L.append(f"| {n} | " + " | ".join(_v(yr.get(y, yr.get(str(y)))) for y in years) + " |")
        L += ["", "Variant settings:", ""]
        L += [f"- **{n}**: `{json.dumps(m['overrides'])}`" for n, m in r["momentum"].items()]
        L.append("")
    if r.get("errors"):
        L += ["## Variants that failed", ""] + [f"- **{k}**: {v}" for k, v in r["errors"].items()] + [""]
    L += ["## Read with care", "",
          "- **Survivorship bias:** " + ("the `members` variants use the real past index lists; the others use "
          "today's members for the whole period, which flatters them."
          if r.get("member_price_coverage_pct") else "every variant uses today's index members for the whole period, "
          "which flatters results, more so the further back the test goes."),
          "- **Picking the best of many variants overfits.** Prefer a variant that wins in both halves "
          "and for a reason you can explain.",
          "- Swing results: earnings, delivery % and the exclusion list are not applied historically.",
          "- Momentum results: costs and cash yield included; taxes are not.", ""]
    return "\n".join(L)
