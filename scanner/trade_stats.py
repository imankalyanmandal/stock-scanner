"""Shared by the momentum and dip backtests: per-trade figures, and a target / stoploss check on daily bars."""
import math

import pandas as pd


def bar_exit(entry: float, o: float, h: float, low: float, target_pct, stoploss_pct) -> tuple[float, str] | None:
    """(price, reason) if this bar hits the stoploss or target, else None.

    A gap through a level fills at the open. If one bar touches both, the stoploss counts: daily bars
    can't show which came first.
    """
    if not all(map(math.isfinite, (entry, o, h, low))):
        return None
    if stoploss_pct:
        stop = entry * (1 - stoploss_pct / 100)
        if low <= stop:
            return min(o, stop), "stoploss"
    if target_pct:
        goal = entry * (1 + target_pct / 100)
        if h >= goal:
            return max(o, goal), "target"
    return None


def net_pct(entry: float, exit_: float, side: float) -> float:
    return ((exit_ / entry) * (1 - side) / (1 + side) - 1) * 100


def trade_stats(d: pd.DataFrame) -> dict:
    if d.empty:
        return {"trades": 0}
    p = d["net_pct"]
    r = {"trades": len(d), "win_rate_pct": round(100 * float((p > 0).mean()), 1),
         "avg_pct": round(float(p.mean()), 2), "avg_win_pct": round(float(p[p > 0].mean()), 2),
         "avg_loss_pct": round(float(p[p <= 0].mean()), 2), "worst_pct": round(float(p.min()), 1),
         "avg_bars": round(float(d["bars"].mean()), 1)}
    if "reason" in d:
        r["exits"] = {str(k): int(v) for k, v in d["reason"].value_counts().items()}
    return r


def halves(d: pd.DataFrame, start, end) -> tuple[dict, dict]:
    if d.empty:
        return trade_stats(d), trade_stats(d)
    mid = start + (end - start) / 2
    return trade_stats(d[d["bought"] < mid]), trade_stats(d[d["bought"] >= mid])
