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


def slot_account(t: pd.DataFrame, slots: int, cost_pct: float, cash_yield_pct: float, start, end) -> dict:
    """Compound an account over a trade list: each buy gets 1/slots of the account, idle cash earns interest.

    t: fill_date, exit_date (blank = still open), pct_return (gross). Open trades count at their last price.
    The account is valued only when a trade closes, so the worst drop leaves out swings inside open trades.
    """
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    rows = [(pd.Timestamp(r.fill_date),
             pd.Timestamp(r.exit_date) if isinstance(r.exit_date, str) and r.exit_date else end,
             float(r.pct_return)) for r in t.itertuples()]
    # sales free their slot before that day's buys, except a trade bought and sold on one day
    ev = sorted([(a, 1, 0, n) for n, (a, _, _) in enumerate(rows)]
                + [(b, 2 if a == b else 0, 1, n) for n, (a, b, _) in enumerate(rows)])
    cash, held, day, curve = 1.0, {}, start, [1.0]
    for d, _, is_sale, n in ev:
        cash *= (1 + cash_yield_pct / 100) ** (max((d - day).days, 0) / 365.25)
        day = max(d, day)
        if is_sale:
            cash += held.pop(n) * (1 + (rows[n][2] - cost_pct) / 100)
            curve.append(cash + sum(held.values()))
        else:
            held[n] = min((cash + sum(held.values())) / slots, cash)
            cash -= held[n]
    cash *= (1 + cash_yield_pct / 100) ** (max((end - day).days, 0) / 365.25)
    value = cash + sum(held.values())
    c = pd.Series(curve + [value])
    years = (end - start).days / 365.25
    return {"final_multiple": round(value, 3), "cagr_pct": round((value ** (1 / years) - 1) * 100, 1),
            "max_drawdown_closed_pct": round(float((c / c.cummax() - 1).min()) * 100, 1)}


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
