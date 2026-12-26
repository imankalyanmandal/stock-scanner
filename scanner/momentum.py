"""Monthly factor rotation backtest: momentum, low volatility, or a blend of the two.

At each month-end close: rank the universe by the NSE-style momentum score
(filters.momentum_scores). Next session's open: hold the top `top_n` in equal weight,
keeping existing holdings while they rank within `exit_rank`. With `regime_filter`,
go fully to cash when Nifty 50 closed below its 200 DMA at month end.
Costs are charged per side on traded value; idle cash earns `cash_yield_pct`.
"""
import math

import numpy as np
import pandas as pd

from .filters import momentum_scores
from .indicators import sma
from .trade_stats import bar_exit, halves, net_pct, trade_stats


def _series_stats(eq: pd.Series) -> dict:
    eq = eq.dropna()
    if len(eq) < 2:
        return {}
    years = (eq.index[-1] - eq.index[0]).days / 365.25
    r = eq.pct_change().dropna()
    dd = eq / eq.cummax() - 1
    yearly = eq.groupby(eq.index.year).last()
    first = eq.iloc[0]
    yr = (yearly / yearly.shift(1).fillna(first) - 1) * 100
    cagr = (eq.iloc[-1] / first) ** (1 / years) - 1 if years > 0 else float("nan")
    vol = r.std() * math.sqrt(252)
    return {"cagr_pct": round(cagr * 100, 1), "vol_pct": round(vol * 100, 1),
            "max_drawdown_pct": round(float(dd.min()) * 100, 1),
            "return_over_vol": round(cagr / vol, 2) if vol else None,
            "total_return_pct": round((eq.iloc[-1] / first - 1) * 100, 1),
            "worst_year_pct": round(float(yr.min()), 1),
            "yearly_pct": {int(k): round(float(v), 1) for k, v in yr.items()}}


def sleeves_from(mc: dict) -> list[dict]:
    """Portfolio sleeves. Default: one sleeve using `momentum.score` (momentum)."""
    raw = mc.get("sleeves") or [{"score": mc.get("score", "momentum"), "weight": 1.0}]
    total = sum(float(x.get("weight", 1.0)) for x in raw) or 1.0
    return [{"score": x.get("score", "momentum"), "weight": float(x.get("weight", 1.0)) / total,
             "top_n": int(x.get("top_n", mc["top_n"])), "exit_rank": int(x.get("exit_rank", mc["exit_rank"])),
             "regime_filter": bool(x.get("regime_filter", mc.get("regime_filter", False)))} for x in raw]


def smoothness(feats: dict[str, pd.DataFrame], mom: pd.DataFrame) -> pd.DataFrame:
    """sign(12m return) x (% up days - % down days) over a year (Da, Gurun, Warachka). Higher = steadier rise."""
    out = {}
    for s, f in feats.items():
        r = f["close"].diff()
        up_less_down = (np.sign(r)).rolling(252, min_periods=200).mean()
        out[s] = np.sign(f["ret252"]) * up_less_down
    return pd.DataFrame(out).reindex(mom.index).where(mom.notna())


def risk_scale(close: pd.DataFrame, names: list[str], day, target_vol_pct: float, bars: int = 126) -> float:
    """Share of the account to invest: target volatility / the basket's own volatility over ~6 months, at most 1."""
    r = close.loc[:day, names].iloc[-bars - 1:].pct_change(fill_method=None).iloc[1:].mean(axis=1)
    vol = float(r.std() * math.sqrt(252) * 100)
    return min(1.0, target_vol_pct / vol) if vol > 0 else 1.0


def score_tables(feats: dict[str, pd.DataFrame], cfg: dict, kinds: set[str]) -> dict[str, pd.DataFrame]:
    """dates x symbols ranking scores (higher = better) for each requested kind.

    momentum : NSE-style z(6m ret/vol) + z(12m ret/vol)
    low_vol  : minus 1-year volatility of daily returns (NSE Low Volatility index style)
    blend    : z(momentum) * w + z(low_vol) * (1 - w), w = momentum.blend_momentum_weight
    """
    mom = momentum_scores(feats, cfg)                       # NaN where illiquid / no history
    vol = pd.DataFrame({s: f["vol252"] for s, f in feats.items()}).reindex(mom.index)
    low = (-vol).where(mom.notna())

    def z(df):
        return df.sub(df.mean(axis=1), axis=0).div(df.std(axis=1), axis=0)
    w = cfg["momentum"].get("blend_momentum_weight", 0.5)
    out = {}
    for k in kinds:
        if k == "momentum":
            out[k] = mom
        elif k == "low_vol":
            out[k] = low
        elif k == "blend":
            out[k] = w * z(mom) + (1 - w) * z(low)
        elif k == "smooth":         # research: "frog in the pan", half momentum, half a steady climb
            out[k] = 0.5 * z(mom) + 0.5 * z(smoothness(feats, mom))
        elif k == "high52":         # research: closeness to the 52-week high
            c = pd.DataFrame({s: f["close"] for s, f in feats.items()}).reindex(mom.index)
            top = pd.DataFrame({s: f["high"].rolling(252, min_periods=200).max() for s, f in feats.items()})
            out[k] = (c / top.reindex(mom.index)).where(mom.notna())
        else:
            raise ValueError(f"unknown score {k!r}")
    return out


def run_momentum(feats: dict[str, pd.DataFrame], benchmarks: dict[str, pd.DataFrame],
                 cfg: dict, start: str | None = None) -> dict:
    mc = cfg["momentum"]
    warmup = cfg["backtest"]["warmup_bars"]
    sleeves = sleeves_from(mc)
    tables = score_tables(feats, cfg, {sl["score"] for sl in sleeves})
    scores = next(iter(tables.values()))
    close = pd.DataFrame({s: f["close"] for s, f in feats.items()}).sort_index().ffill(limit=5)
    last = close.ffill()          # a held stock that stops trading is worth its last price until it is sold
    open_ = pd.DataFrame({s: f["open"] for s, f in feats.items()}).reindex(close.index)
    dates = close.index
    nifty = benchmarks[cfg["market"].get("primary_benchmark", "nifty50")]["Close"].astype(float).reindex(dates).ffill()
    nifty200 = sma(nifty, 200)

    per = pd.Series(dates.to_period("M"), index=dates)
    is_end = per != per.shift(-1)
    sig_dates = [d for d in dates[warmup:-1] if is_end[d] and scores.loc[d].notna().sum() >= min(10, mc["top_n"])]
    if start:
        sig_dates = [d for d in sig_dates if d >= pd.Timestamp(start)]
    if not sig_dates:
        raise RuntimeError("Not enough history for the momentum backtest")
    exec_for = {dates[dates.get_loc(d) + 1]: d for d in sig_dates}

    side = mc["cost_pct"] / 200
    cash_r = (1 + mc.get("cash_yield_pct", 0) / 100) ** (1 / 252) - 1
    cash, shares = 1.0, {}
    held = [set() for _ in sleeves]          # what each sleeve currently owns
    eq, log = {}, []
    tp_pct, sl_pct = mc.get("target_pct"), mc.get("stoploss_pct")      # research only: exits between rebalances
    high, low = (pd.DataFrame({s: f[k] for s, f in feats.items()}).reindex(close.index) for k in ("high", "low"))
    picks: dict[str, list] = {}
    book, trades = {}, []                    # average buying price per holding, and finished trades

    def finish(s, price, day, reason):
        b = book.pop(s)
        trades.append({"symbol": s, "bought": b["bought"], "sold": day, "net_pct": net_pct(b["avg"], price, side),
                       "bars": dates.get_loc(day) - dates.get_loc(b["bought"]), "reason": reason})
    first = dates.get_loc(sig_dates[0]) + 1
    for d in dates[first:]:
        cash *= 1 + cash_r
        if d in exec_for:
            sig = exec_for[d]
            below200 = bool(nifty[sig] < nifty200[sig])
            weights: dict[str, float] = {}
            in_cash = True
            for k, sl in enumerate(sleeves):
                if sl["regime_filter"] and below200:
                    held[k] = set()
                    continue
                in_cash = False
                ranked = tables[sl["score"]].loc[sig].dropna().sort_values(ascending=False)
                pos = {s: n + 1 for n, s in enumerate(ranked.index)}
                keep = sorted([s for s in held[k] if pos.get(s, 1e9) <= sl["exit_rank"]],
                              key=lambda s: pos[s])[:sl["top_n"]]
                new = [s for s in ranked.index if s not in keep][:sl["top_n"] - len(keep)]
                held[k] = set(keep + new)
                for s in keep + new:                 # rank order, so every run gives the same result
                    weights[s] = weights.get(s, 0.0) + sl["weight"] / len(held[k])
            scale = 1.0
            if mc.get("target_vol_pct") and weights:
                scale = risk_scale(close, list(weights), sig, mc["target_vol_pct"])
                weights = {s: x * scale for s, x in weights.items()}
            target = list(weights)

            def px(s):
                p = open_.at[d, s]
                return p if np.isfinite(p) else last[s].loc[:d].iloc[-2]
            value = cash + sum(n * px(s) for s, n in shares.items())
            traded = 0.0
            for s in list(shares):                       # sells and trims first
                p = px(s)
                cur = shares[s] * p
                want = value * weights.get(s, 0.0)
                if cur > want:
                    sell = cur - want
                    cash += sell * (1 - side)
                    traded += sell
                    shares[s] = want / p
                    if shares[s] <= 0:
                        del shares[s]
                        finish(s, p, d, "cash rule" if in_cash else "rank")
            for s in target:                             # then buys
                p = px(s)
                if not np.isfinite(p) or p <= 0:
                    continue
                buy = value * weights[s] - shares.get(s, 0.0) * p
                if buy <= 0:
                    continue
                buy = min(buy, cash / (1 + side))
                n0 = shares.get(s, 0.0)
                shares[s] = n0 + buy / p
                b = book.setdefault(s, {"avg": p, "bought": d})
                b["avg"] = (b["avg"] * n0 + p * buy / p) / shares[s]
                cash -= buy * (1 + side)
                traded += buy
            if len(weights) <= 100:
                picks[sig.date().isoformat()] = target
            log.append({"date": d.date().isoformat(), "invested_pct": round(100 * scale * bool(weights), 1), "holdings": len(shares), "in_cash": in_cash,
                        "turnover_pct": round(100 * traded / value, 1) if value else 0.0})
        if tp_pct or sl_pct:
            for s in list(shares):
                hit = bar_exit(book[s]["avg"], *(float(t.at[d, s]) for t in (open_, high, low)), tp_pct, sl_pct)
                if hit:                       # stays in cash until the next monthly rebalance
                    cash += shares.pop(s) * hit[0] * (1 - side)
                    finish(s, hit[0], d, hit[1])
                    for h in held:
                        h.discard(s)
        eq[d] = cash + sum(n * last.at[d, s] for s, n in shares.items())

    equity = pd.Series(eq)
    tdf = pd.DataFrame(trades)
    h1, h2 = halves(tdf, equity.index[0], equity.index[-1])
    out = {"strategy": _series_stats(equity),
           "trades": trade_stats(tdf), "trades_first_half": h1, "trades_second_half": h2, "open_at_end": len(shares),
           "rebalances": len(log), "picks": picks, "invested_pct_by_date": {x["date"]: x["invested_pct"] for x in log},
           "months_in_cash_pct": round(100 * sum(x["in_cash"] for x in log) / len(log), 1),
           "avg_turnover_pct": round(float(np.mean([x["turnover_pct"] for x in log])), 1),
           "period": [equity.index[0].date().isoformat(), equity.index[-1].date().isoformat()],
           "benchmarks": {}}
    for k, df in benchmarks.items():
        b = df["Close"].astype(float).reindex(equity.index).ffill()
        out["benchmarks"][k] = _series_stats(b / b.iloc[0])
    out["equity_monthly"] = {d.date().isoformat(): round(float(v), 4)
                             for d, v in equity.groupby(equity.index.to_period("M")).tail(1).items()}
    return out
