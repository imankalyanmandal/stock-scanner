"""Research only: backtest the ideas in the technical roadmap against the live rules. Changes no live code.

Every variant was fixed before any result was seen. "Worth it" = better Sharpe, better return in BOTH halves, and
a difference from the live rules that is unlikely to be luck (|t| or a 90% interval), without a deeper drawdown.
Usage: python research_roadmap.py config.yaml|config_us.yaml rotation|breakout out.json
"""
import inspect
import json
import logging
import sys

import numpy as np
import pandas as pd


from scanner import backtest as BT
from scanner import dips as D
from scanner import filters as F
from scanner import momentum as M
from scanner import pipeline as P
from scanner.config import deep_merge, load_config
from scanner.data import download_prices
from scanner.dips import only_after_joining
from scanner.experiments import _members
from scanner.indicators import atr, rsi, sma
from scanner.membership import load_spells
from scanner.universe import load_universe

log = logging.getLogger("roadmap")
FROM = pd.Timestamp("2016-12-28")


# ------------------------------------------------------------------ extra indicators (causal)
def add_columns(f: pd.DataFrame, bench: pd.Series | None) -> pd.DataFrame:
    o, h, l, c, v = (f[k] for k in ("open", "high", "low", "close", "volume"))
    lr = np.log(c).diff()
    x = {"down252": lr.clip(upper=0).rolling(252, min_periods=200).std() * np.sqrt(252),
         "r12_1": c.shift(21) / c.shift(252) - 1, "r6_1": c.shift(21) / c.shift(126) - 1,
         "atr_con": (atr(h, l, c, 5) / atr(h, l, c, 20)).shift(1)}           # judged on the bar before the breakout
    up, dn = v.where(c > c.shift(1), 0.0), v.where(c < c.shift(1), 0.0)
    x["ud50"] = up.rolling(50).sum() / dn.rolling(50).sum().replace(0, np.nan)
    hd, ld = h.diff(), -l.diff()
    pdm, mdm = hd.where((hd > ld) & (hd > 0), 0.0), ld.where((ld > hd) & (ld > 0), 0.0)
    w = dict(alpha=1 / 14, adjust=False, min_periods=14)
    x["di_ok"] = (pdm.ewm(**w).mean() > mdm.ewm(**w).mean()) & (f["adx"] > f["adx"].shift(3))
    if bench is not None:
        rs = c / bench.reindex(f.index).ffill()
        x["rs_high"] = rs >= rs.shift(1).rolling(63).max()
    else:
        x["rs_high"] = False
    x["ret1"] = (c / c.shift(1) - 1) * 100
    x["atrp_prev"] = (f["atr"] / c).shift(1) * 100
    x["stretch"] = (sma(c, 10) - c) / f["atr"]
    return f.assign(**x)


# ------------------------------------------------------------------ statistics
def halves(m: pd.Series) -> tuple[float, float]:
    mid = m.index[0] + (m.index[-1] - m.index[0]) / 2
    out = []
    for a, b in ((m.index[0], mid), (mid, m.index[-1])):
        x = m[(m.index >= a) & (m.index <= b)]
        out.append(round(((x.iloc[-1] / x.iloc[0]) ** (365.25 / (x.index[-1] - x.index[0]).days) - 1) * 100, 1))
    return tuple(out)


def account(eq: pd.Series, rf_pct: float, base: pd.Series | None = None) -> dict:
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    cagr = ((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1) * 100
    dd = float((eq / eq.cummax() - 1).min() * 100)
    m = eq.groupby(eq.index.to_period("M")).tail(1)
    r = m.pct_change().dropna()
    h1, h2 = halves(m)
    out = {"cagr": round(cagr, 1), "max_dd": round(dd, 1), "calmar": round(cagr / -dd, 2) if dd else None,
           "sharpe": round(float((r.mean() * 12 - rf_pct / 100) / (r.std() * 12 ** .5)), 2), "h1": h1, "h2": h2}
    if base is not None:
        b = base.groupby(base.index.to_period("M")).tail(1).pct_change().dropna()
        d = (pd.Series(r.values, r.index.to_period("M")) - pd.Series(b.values, b.index.to_period("M"))).dropna()
        out["t_vs_live"] = round(float(d.mean() / (d.std() / len(d) ** .5)), 2) if d.std() > 0 else 0.0
        out["extra_pct_year"] = round(float(d.mean() * 1200), 1)
    return out


# ------------------------------------------------------------------ monthly momentum
def scores(pool=False, skip=False, down=False, post=None):
    def f(feats, cfg):
        g, a6, a12, ok = cfg["gates"], {}, {}, {}
        for s, x in feats.items():
            vol = x["down252"] if down else x["vol252"]
            a6[s], a12[s] = x["r6_1" if skip else "ret126"] / vol, x["r12_1" if skip else "ret252"] / vol
            ok[s] = (x["close"] >= g["min_price"]) & (x["turnover_med20_cr"] >= x["req_turnover_cr"]) \
                & (x["vol_avg20"] >= x["req_avg_volume"])
        a6, a12 = pd.DataFrame(a6).replace([np.inf, -np.inf], np.nan), pd.DataFrame(a12).replace([np.inf, -np.inf], np.nan)
        ok = pd.DataFrame(ok).fillna(False).astype(bool)
        if pool:
            a6, a12 = a6.where(ok), a12.where(ok)

        def z(df):
            return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1), axis=0)
        t = ((z(a6) + z(a12)) / 2).where(ok)
        return post(t, feats) if post else t
    return f


def run_mom(feats, bench, cfg, score=None, cash=None, scale=None):
    """cash: dates -> True means no stocks. scale: function(day, names) -> share of the account invested."""
    keep = M.momentum_scores, M.sma, M.risk_scale, M._series_stats
    got = []
    try:
        if score:
            M.momentum_scores = score
        if cash is not None:        # run_momentum goes to cash when index < sma(index, 200)
            M.sma = lambda s, n: s + np.where(cash.reindex(s.index).fillna(False).astype(bool), 1.0, -1.0)
        v = cfg
        if scale:
            M.risk_scale = lambda close, names, day, target, bars=126: scale(day, names)
            v = deep_merge(cfg, {"momentum": {"target_vol_pct": 1}})
        M._series_stats = lambda e: (got.append(e), keep[3](e))[1]
        r = M.run_momentum(feats, bench, v, start=FROM)
    finally:
        M.momentum_scores, M.sma, M.risk_scale, M._series_stats = keep
    return got[0], r


def rotation(feats, bench, cfg, industry):
    out, rf = {}, cfg["momentum"]["cash_yield_pct"]
    main = bench[cfg["market"].get("primary_benchmark", "nifty50")]["Close"].astype(float)
    above = pd.DataFrame({s: (f["close"] > f["sma200"]).where(f["sma200"].notna() & f["turnover_med20_cr"].notna())
                          for s, f in feats.items()}).sort_index()
    br200 = above.astype(float).mean(axis=1) * 100
    above50 = pd.DataFrame({s: (f["close"] > f["sma50"]).where(f["sma50"].notna() & f["turnover_med20_cr"].notna())
                            for s, f in feats.items()}).sort_index()
    br50 = above50.astype(float).mean(axis=1) * 100
    ix = main.reindex(br200.index).ffill()
    below = ix < sma(ix, 200)
    full = (ix > sma(ix, 50)) & (br50 >= 50)

    def sector_cap(t, _):
        ind = pd.Series({s: industry.get(s, s) for s in t.columns})
        r = t.T.groupby(ind).rank(ascending=False, method="first").T
        return t.where(r <= 8)

    def absolute(t, fs):
        good = pd.DataFrame({s: (f["ret126"] > 0) & (f["close"] > f["sma200"]) for s, f in fs.items()})
        return t.where(good.reindex(index=t.index, columns=t.columns).fillna(False).astype(bool))
    n = cfg["momentum"]["top_n"]
    V = {"live": {},
         "audit1_mask_before_zscore": dict(score=scores(pool=True)),
         "skip_month": dict(score=scores(skip=True)),
         "downside_vol": dict(score=scores(down=True)),
         "P1_skip_plus_downside": dict(score=scores(skip=True, down=True)),
         "P5a_breadth45_replaces_index": dict(cash=br200 < 45),
         "P5b_breadth45_or_index": dict(cash=(br200 < 45) | below),
         "P5c_graduated_100_50_0": dict(cash=below, scale=lambda d, names: 1.0 if full.loc[:d].iloc[-1] else 0.5),
         "dual_momentum": dict(score=scores(post=absolute), scale=lambda d, names: min(1.0, len(names) / n)),
         "sector_cap_8_of_30": dict(score=scores(post=sector_cap))}
    base, marks = None, None
    for k, a in V.items():
        eq, r = run_mom(feats, bench, cfg, **a)
        if base is None:
            base, marks = eq, r["benchmarks"]
            own, _ = run_mom(feats, bench, cfg, score=scores(), cash=below)        # the harness must equal the live code
            assert np.allclose(own, eq), "harness differs from the live momentum"
        out[k] = {**account(eq, rf, None if k == "live" else base), "trades": r["trades"]["trades"],
                  "worst_trade": r["trades"]["worst_pct"], "months_cash": r["months_in_cash_pct"],
                  "turnover": r["avg_turnover_pct"], "worst_year": r["strategy"]["worst_year_pct"],
                  "y2018": r["strategy"]["yearly_pct"].get(2018)}
        log.info("momentum %s %s", k, out[k])
    return out, {k: {"cagr": b["cagr_pct"], "max_dd": b["max_drawdown_pct"]} for k, b in marks.items()}


# ------------------------------------------------------------------ Selective 7
def dips_with_cap():
    """run_dips plus an optional sector cap and the equity curve, built from the live source."""
    s = inspect.getsource(D.run_dips)
    for a, b in ((",\n                          key=lambda j: (R[i - 1, j], names[j]))[:free]",
                  ",\n                          key=lambda j: (R[i - 1, j], names[j]))\n            want = capped(want, held, names, s)[:free]"),
                 ('"trades_df": t}', '"trades_df": t, "equity": equity}')):
        assert s.count(a) == 1, a
        s = s.replace(a, b)

    def capped(want, held, names, st):
        cap = st.get("max_per_sector")
        if not cap:
            return want
        n, out = {}, []
        for x in held:
            n[st["industry"].get(x, x)] = n.get(st["industry"].get(x, x), 0) + 1
        for j in want:
            k = st["industry"].get(names[j], names[j])
            if n.get(k, 0) < cap:
                n[k] = n.get(k, 0) + 1
                out.append(j)
        return out
    ns = {**D.__dict__, "capped": capped, "signals": lambda *a: dip_signals(*a)}
    exec(s, ns)
    return ns["run_dips"]


def dip_signals(feats, cfg, s, index_close=None):
    t = D.signals(feats, cfg, s, index_close)
    buy, col = t["buy"], t["close"]

    def fr(k):
        return pd.DataFrame({x: f[k] for x, f in feats.items()}).reindex(index=col.index, columns=col.columns)
    for k in s.get("extra", ()):
        if k == "crash":
            buy = buy & (fr("gap_pct") > -5) & (fr("ret1") > -3.5 * fr("atrp_prev"))
        elif k == "ibs":
            buy = buy & (fr("close_loc") < 0.25)
        elif k == "slope":
            buy = buy & fr("sma200_rising").fillna(False).astype(bool)
        elif k == "stretch":
            buy = buy & (fr("stretch") >= 1.0)
    return {**t, "buy": buy}


def selective(feats, bench, cfg, industry):
    ix = bench[cfg["market"].get("primary_benchmark", "nifty50")]["Close"]
    live = {"rule": "double7", "top_momentum": 50, "max_rsi2": 5, "market_filter": True}
    V = {"live": {}, "crash_day_filter": {"extra": ["crash"]}, "ibs_below_0.25": {"extra": ["ibs"]},
         "sma200_rising": {"extra": ["slope"]}, "stretch_1_atr": {"extra": ["stretch"]},
         "sector_cap_2": {"max_per_sector": 2},
         "P3_crash_ibs_slope_cap": {"extra": ["crash", "ibs", "slope"], "max_per_sector": 2},
         "audit1_mask_before_zscore": {"pool": True}}
    run, out, base, rf = dips_with_cap(), {}, None, cfg["momentum"]["cash_yield_pct"]
    for k, a in V.items():
        keep = D.momentum_scores
        if a.get("pool"):
            D.momentum_scores = scores(pool=True)
        try:
            r = run(feats, cfg, {**live, **a, "industry": industry}, dates_from=FROM, index_close=ix)
        finally:
            D.momentum_scores = keep
        if base is None:
            base = r["equity"]
            assert D.run_dips(feats, cfg, live, dates_from=FROM, index_close=ix)["account"] == r["account"]
        o, t = r["overall"], r["trades_df"]
        out[k] = {**account(r["equity"], rf, None if k == "live" else base), "trades": o["trades"], "win": o["win_rate_pct"],
                  "avg": o["avg_pct"], "worst_trade": o["worst_pct"], "trades_under_-20": int((t["net_pct"] < -20).sum()),
                  "avg_h1": r["first_half"]["avg_pct"], "avg_h2": r["second_half"]["avg_pct"], "invested": r["invested_pct"]}
        log.info("selective7 %s %s", k, out[k])
    return out


# ------------------------------------------------------------------ breakouts
live_sim, live_metrics, live_evaluate, live_ranks = BT.simulate, BT.metrics_at, BT.evaluate, BT.rs_rank_table


def sim(A, i, plan, cfg, valid_days=None):
    base = live_sim(A, i, plan, cfg, valid_days)
    how = cfg["exits"].get("research")
    if not how or base["status"] not in ("closed", "open"):
        return base
    O, H, L, C, AT, S50 = (A[k] for k in ("open", "high", "low", "close", "atr", "sma50"))
    idx, n = A["_index"], len(C)
    fk = idx.get_loc(pd.Timestamp(base["fill_date"]))
    fill, a0 = float(max(O[fk], plan["trigger"])), float(A["atr"][i])
    fixed = "fixed" in how
    stop0 = fill * (1 - cfg["exits"]["stoploss_pct"] / 100) if fixed else fill - 3.5 * a0
    goal = fill * (1 + cfg["exits"]["target_pct"] / 100) if fixed else np.inf
    stop, top, px, why, due = stop0, H[fk], None, None, None
    for k in range(fk, n):
        if k > fk:
            if due:
                px, why = float(O[k]), due
                break
            if "chandelier" in how:
                stop = max(stop, top - 3.5 * AT[k - 1])
            if O[k] <= stop or O[k] >= goal:
                px, why = float(O[k]), "gap"
                break
        if L[k] <= stop:
            px, why = float(stop), "stop"
            break
        if H[k] >= goal:
            px, why = float(goal), "target"
            break
        top = max(top, H[k])
        if "squat" in how and k - fk <= 5 and C[k] < plan["base_high"] - 0.75 * a0:
            due = "squat"
        if "ma50" in how and k - fk >= 1 and C[k] < S50[k] and C[k - 1] < S50[k - 1]:
            due = "ma50"
    done = px is not None
    end, mark = (k if done else n - 1), (px if done else float(C[-1]))
    risk = fill - stop0
    day = lambda j: pd.Timestamp(idx[j]).date().isoformat()     # noqa: E731
    return {**base, "status": "closed" if done else "open", "fill_price": round(fill, 2), "exit_date": day(end) if done else None,
            "exit_price": round(mark, 2), "exit_reason": why, "r_multiple": round((mark - fill) / risk - cfg["exits"]["cost_pct"] / 100 * fill / risk, 3),
            "pct_return": round((mark / fill - 1) * 100, 2), "bars_held": int(end - fk), "risk_pct": round(risk / fill * 100, 3), "exit_i": end}


CHECKS = {"base_vol_below_0.85": lambda m: m["base_vol_ratio"] < 0.85, "atr5_atr20_below_0.85": lambda m: m["atr_con"] < 0.85,
          "up_down_volume_above_1": lambda m: m["ud50"] > 1, "macd_bullish": lambda m: m["macd_bull"],
          "bollinger_squeeze": lambda m: m["bb_squeeze"], "rs_line_63d_high": lambda m: m["rs_high"],
          "di_up_adx_rising": lambda m: m["di_ok"]}


def metrics(A, i, cfg, *a):
    m = live_metrics(A, i, cfg, *a)
    if m and m["setup"] == "breakout":
        j = i - (m["bo_day"] - 1)
        m.update(atr_con=float(A["atr_con"][j]), ud50=float(A["ud50"][i]), rs_high=bool(A["rs_high"][i]), di_ok=bool(A["di_ok"][i]))
    return m


def evaluate(m, cfg, *a):
    e = live_evaluate(m, cfg, *a)
    if m["setup"] == "breakout":
        e["reject_reasons"] += [k for k in cfg.get("checks", ()) if not CHECKS[k](m)]
    return e


def marked_account(t, feats, slots, cost, rf, start, end):
    """Daily value of an account that gives each buy 1/slots, with open trades at their closing price."""
    days = pd.DatetimeIndex(sorted({d for f in list(feats.values())[:40] for d in f.index}))
    days = days[(days >= start) & (days <= end)]
    day_rf, cash, held, eq = (1 + rf / 100) ** (1 / 252) - 1, 1.0, {}, {}
    t = t.assign(f=pd.to_datetime(t["fill_date"]), x=pd.to_datetime(t["exit_date"]))
    buys, sells = dict(tuple(t.groupby("f"))), dict(tuple(t.dropna(subset=["x"]).groupby("x")))
    cl = {s: feats[s]["close"] for s in t["symbol"].unique()}
    value = 1.0

    def sell(n, r):
        return held.pop(n)[0] * (1 + (r.pct_return - cost) / 100)
    for d in days:
        cash *= 1 + day_rf
        out = sells.get(d, t.iloc[:0])
        for n, r in zip(out.index, out.itertuples()):
            if n in held:
                cash += sell(n, r)
        b = buys.get(d, t.iloc[:0])
        for n, r in zip(b.index, b.itertuples()):
            amt = min(value / slots, cash)
            cash -= amt
            held[n] = [amt, r.symbol, r.fill_price, amt]
            if r.x == d:
                cash += sell(n, r)
        for h in held.values():
            p = cl[h[1]].get(d, np.nan)
            if p == p:
                h[3] = h[0] * p / h[2]
        value = eq[d] = cash + sum(h[3] for h in held.values())
    return pd.Series(eq)


def trade_row(t, cost):
    net = t["pct_return"].astype(float) - cost
    d = pd.to_datetime(t["signal_date"])
    mid = FROM + (d.max() - FROM) / 2
    return {"trades": len(t), "win": round(100 * float((net > 0).mean()), 1), "avg": round(float(net.mean()), 2),
            "median": round(float(net.median()), 2), "worst_trade": round(float(net.min()), 1), "avg_h1": round(float(net[d < mid].mean()), 2),
            "avg_h2": round(float(net[d >= mid].mean()), 2), "bars": round(float(t["bars_held"].mean())),
            "pct_per_100_days": round(float(net.sum() / max(t["bars_held"].sum(), 1) * 100), 2)}


def split_test(t, cost, ok, rng):
    """Do trades that pass a check beat those that fail it? 90% interval from resampling whole signal months."""
    net = (t["pct_return"].astype(float) - cost).to_numpy()
    d = pd.to_datetime(t["signal_date"])
    mon, ok = d.dt.to_period("M").astype(str).to_numpy(), np.asarray(ok, bool)
    mid = (FROM + (d.max() - FROM) / 2)
    groups = [np.flatnonzero(mon == m) for m in np.unique(mon)]
    diffs = []
    for _ in range(3000):
        k = np.concatenate([groups[g] for g in rng.integers(0, len(groups), len(groups))])
        a, b = net[k][ok[k]], net[k][~ok[k]]
        if len(a) and len(b):
            diffs.append(a.mean() - b.mean())
    h = (d < mid).to_numpy()

    def gap(w):
        a, b = net[w & ok], net[w & ~ok]
        return round(float(a.mean() - b.mean()), 2) if len(a) and len(b) else None
    return {"pass_n": int(ok.sum()), "fail_n": int((~ok).sum()), "pass_avg": round(float(net[ok].mean()), 2) if ok.any() else None,
            "fail_avg": round(float(net[~ok].mean()), 2) if (~ok).any() else None, "gap_h1": gap(h), "gap_h2": gap(~h),
            "gap_90pct": [round(float(x), 2) for x in np.percentile(diffs, [5, 95])] if diffs else None}


def breakout(cfg, uni, industry, prepare, feats0, bench, vix, exits):
    BT.load_market_data = lambda *a, **k: (feats0, bench, vix)
    BT.simulate, BT.metrics_at, BT.evaluate = sim, metrics, evaluate
    cost, rf, out, base = cfg["exits"]["cost_pct"], cfg["momentum"]["cash_yield_pct"], {}, None
    fixed = {"exits": {"mode": "fixed", **exits}}
    feats = prepare(feats0)

    def go(over):
        t = BT.run_backtest(deep_merge(cfg, deep_merge(fixed, over)), universe=uni, write=False, prepare=lambda _: feats, prices={}, start=str(FROM.date()))["trades_df"]
        return t[t["status"].isin(["closed", "open"])].reset_index(drop=True)
    V = {"live": {}, **{k: {"checks": [k]} for k in CHECKS},
         "P2_three_volume_checks": {"checks": list(CHECKS)[:3]},
         "exit_chandelier_3.5atr": {"exits": {"research": ["chandelier"]}}, "exit_two_closes_under_50dma": {"exits": {"research": ["ma50"]}},
         "exit_fixed_plus_squat": {"exits": {"research": ["fixed", "squat"]}},
         "P4_chandelier_plus_squat": {"exits": {"research": ["chandelier", "squat"]}},
         "check_harness": {"exits": {"research": ["fixed"]}}, "audit1_rs_rank_after_mask": {"pool": True}}
    end = max(f.index[-1] for f in feats.values())

    def pooled(fs, c):
        g, comp = c["gates"], pd.DataFrame({s: F.rs_composite(f, c) for s, f in fs.items()})
        ok = pd.DataFrame({s: (f["close"] >= g["min_price"]) & (f["turnover_med20_cr"] >= f["req_turnover_cr"]) & (f["vol_avg20"] >= f["req_avg_volume"])
                           for s, f in fs.items()}).reindex_like(comp).fillna(False).astype(bool)
        return comp.where(ok).rank(axis=1, pct=True) * 100
    every = {"sizing": {"max_open_positions": 10 ** 6}}
    res = {"five_slots": {}, "every_signal": {}, "pass_vs_fail": {}}
    for k, a in V.items():
        BT.rs_rank_table = pooled if a.get("pool") else live_ranks
        t = go(a)
        eq = marked_account(t, feats, cfg["sizing"]["max_open_positions"], cost, rf, FROM, end)
        base = eq if base is None else base
        res["five_slots"][k] = {**account(eq, rf, None if k == "live" else base), **trade_row(t, cost)}
        t = go(deep_merge(every, a))
        res["every_signal"][k] = trade_row(t, cost)
        if k == "live":
            allt = t
        log.info("breakout %s %s | %s", k, res["five_slots"][k], res["every_signal"][k])
    BT.rs_rank_table = live_ranks
    same = ("trades", "avg", "win")
    assert all(res["every_signal"]["check_harness"][x] == res["every_signal"]["live"][x] for x in same), "harness differs from live exits"
    arrs, rng = {}, np.random.default_rng(7)
    ms = []
    for r in allt.itertuples():
        A = arrs.setdefault(r.symbol, F.arrays(feats[r.symbol]))
        ms.append(metrics(A, feats[r.symbol].index.get_loc(pd.Timestamp(r.signal_date)), cfg))
    for k, fn in CHECKS.items():
        res["pass_vs_fail"][k] = split_test(allt, cost, [fn(m) for m in ms], rng)
        log.info("split %s %s", k, res["pass_vs_fail"][k])
    return res


# ------------------------------------------------------------------ main
def prepare_data(cfg, us, uni=None, prices=None, spells=None):
    cfg = deep_merge(cfg, {"backtest": {"period": "12y"}})
    uni = load_universe(cfg["universe"]["indexes"], cfg["output"]["data_dir"]) if uni is None else uni
    symbols, today = uni["symbol"].tolist(), set(uni["symbol"])
    if not us and spells is None:
        spells = {"index": load_spells("data/research/nifty_members/NIFTY500.csv"), "smallcap": load_spells("data/research/nifty_members/NIFTYSMALLCAP250.csv")}
    if spells:
        symbols += sorted(set(spells["index"]["symbol"]) - today)
    if prices is None:
        prices = download_prices(symbols + P.market_symbols(cfg), period="12y", **P.price_args(cfg))
    feats, bench, vix = P.load_market_data(cfg, symbols, "12y", prices, F.liquidity_requirements(uni, cfg))
    mk = cfg["market"]
    rs = bench.get(mk.get("rs_benchmark"), next(iter(bench.values())))["Close"].astype(float)
    feats = {s: add_columns(f, rs) for s, f in feats.items()}
    both_zero = sum(int(((f["close"].diff().abs().ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()) == 0).sum()) for f in feats.values())
    joined = dict(zip(uni["symbol"], uni["joined"])) if "joined" in uni else {}
    prepare = (lambda f: _members(f, spells, cfg)) if spells else (lambda f: only_after_joining(f, joined))
    extra = [s for s in symbols if s not in today]
    allu = pd.concat([uni, pd.DataFrame({"symbol": extra, "company": extra, "industry": extra, "indexes": ""})], ignore_index=True)
    return cfg, allu, feats, bench, vix, prepare, dict(zip(uni["symbol"], uni["industry"])), both_zero


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    us = "us" in sys.argv[1]
    cfg, uni, feats, bench, vix, prepare, industry, zero = prepare_data(load_config(sys.argv[1]), us)
    out = {"market": "US" if us else "India", "stocks": len(feats), "last_day": str(max(f.index[-1] for f in feats.values()).date()),
           "bars_where_rsi14_bug_applies": zero, "bars": sum(map(len, feats.values()))}
    if sys.argv[2] == "rotation":
        use = prepare(feats)
        out["momentum"], out["benchmarks"] = rotation(use, bench, cfg, industry)
        out["selective7"] = selective(use, bench, cfg, industry)
    else:
        ex = {"target_pct": 30, "stoploss_pct": 10} if us else {"target_pct": 50, "stoploss_pct": 15}
        out["breakout"] = {"exits": ex, **breakout(cfg, uni, industry, prepare, feats, bench, vix, ex)}
    json.dump(out, open(sys.argv[3], "w"), indent=1, default=str)
    print("RESULT " + json.dumps(out, default=str))


if __name__ == "__main__":
    main()
