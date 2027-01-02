"""Research helpers for the experiments: pass/fail check, overlap between strategies, and 50/50 blends."""
import pandas as pd

from .momentum import _series_stats


def daily_account(t: pd.DataFrame, prices: dict, slots: int, cost_pct: float, cash_yield_pct: float, start, end) -> pd.Series:
    """Daily account value of a trade list: each buy gets 1/slots of the account, open trades at the day's close.

    t: symbol, fill_date, fill_price, exit_date (blank = still open), pct_return (gross).
    """
    days = pd.DatetimeIndex(sorted(set().union(*(prices[s].index for s in t["symbol"].unique()))))
    days = days[(days >= pd.Timestamp(start)) & (days <= pd.Timestamp(end))]
    buys, closes = {}, {}
    for n, r in enumerate(t.itertuples()):
        out = pd.Timestamp(r.exit_date) if isinstance(r.exit_date, str) and r.exit_date else None
        buys.setdefault(pd.Timestamp(r.fill_date), []).append((n, r.symbol, float(r.fill_price), out, float(r.pct_return)))
        if r.symbol not in closes:
            closes[r.symbol] = prices[r.symbol]["Close"].astype(float).reindex(days).ffill()
    cash, held, eq = 1.0, {}, {}
    grow = (1 + cash_yield_pct / 100) ** (1 / 252)

    def sell(d, entered_before):
        nonlocal cash
        for n in [n for n, x in held.items() if x["out"] == d and (x["in"] < d) == entered_before]:
            x = held.pop(n)
            cash += x["paid"] * (1 + (x["ret"] - cost_pct) / 100)
    for d in days:
        cash *= grow
        value = cash + sum(x["now"] for x in held.values())         # yesterday's close sizes today's buys
        sell(d, True)
        for n, s, px, out, ret in buys.get(d, ()):
            paid = min(value / slots, cash)
            if paid > 0:
                cash -= paid
                held[n] = {"sym": s, "px": px, "out": out, "ret": ret, "paid": paid, "now": paid, "in": d}
        sell(d, False)
        for x in held.values():
            p = closes[x["sym"]].at[d]
            if p == p:
                x["now"] = x["paid"] * p / x["px"]
        eq[d] = cash + sum(x["now"] for x in held.values())
    return pd.Series(eq)


def monthly(equity: pd.Series) -> dict:
    return {d.date().isoformat(): round(float(v), 4) for d, v in equity.groupby(equity.index.to_period("M")).tail(1).items()}


def _by_month(curve: dict) -> pd.Series:
    s = pd.Series({pd.Timestamp(k): v for k, v in curve.items()}).sort_index()
    s.index = s.index.to_period("M")
    return s


def _stats(s: pd.Series) -> dict:
    x = _series_stats(s.set_axis(s.index.to_timestamp(how="end")))
    return {k: x.get(k) for k in ("cagr_pct", "max_drawdown_pct", "worst_year_pct")}


def blend(a: dict, b: dict) -> dict:
    """Half the money in each, evened out every month. Month-end values only, so drops inside a month are not seen."""
    r = pd.DataFrame({"a": _by_month(a), "b": _by_month(b)}).dropna()
    m = r.pct_change().dropna()
    both = pd.concat([pd.Series([1.0], index=r.index[:1]), (1 + m.mean(axis=1)).cumprod()])
    return {"first": _stats(r["a"]), "second": _stats(r["b"]), "together": _stats(both),
            "monthly_correlation": round(float(m["a"].corr(m["b"])), 2)}


def verdicts(variants: dict, rule: dict) -> dict:
    """rule: {min_trades, pairs: {variant: baseline}}. Figures are after costs, open trades at their last price."""
    out = {}
    for name, base in rule["pairs"].items():
        if name not in variants or base not in variants:
            continue
        o, b = variants[name]["overall"], variants[base]["overall"]
        n = o.get("trades", 0) + o.get("open_at_end", 0)
        avg, h1, h2, ref = (x if x is not None and x == x else None for x in (
            o.get("avg_pct_with_open"), o.get("avg_pct_1st_half"), o.get("avg_pct_2nd_half"), b.get("avg_pct_with_open")))
        why = []
        if n < rule["min_trades"]:
            why.append(f"only {n} trades")
        if h1 is None or h2 is None or h1 <= 0 or h2 <= 0:
            why.append("not profitable in both halves")
        if avg is None or ref is None or avg <= ref:
            why.append(f"no better than {base}")
        out[name] = {"trades": n, "win_rate_pct": o.get("win_rate_pct"), "avg_pct": avg, "first_half": h1, "second_half": h2,
                     "baseline": base, "baseline_avg_pct": ref, "passed": not why, "why": why}
    return out


def overlaps(logs: dict, rule: dict) -> dict:
    """% of a variant's signals that the other variant also gave, same stock within `days` calendar days."""
    out = {}
    for name, base in rule["pairs"].items():
        a, b = logs.get(name), logs.get(base)
        if a is None or b is None or a.empty or b.empty:
            continue
        other = {s: pd.to_datetime(g).to_numpy() for s, g in b.groupby("symbol")["signal_date"]}
        hit = [s in other and bool((abs(other[s] - pd.Timestamp(d).to_datetime64()) <= pd.Timedelta(days=rule["days"])).any())
               for s, d in zip(a["symbol"], a["signal_date"])]
        out[name] = {"signals": len(hit), "also_in": base, "shared_pct": round(100 * sum(hit) / len(hit), 1)}
    return out


def to_markdown(r: dict) -> list[str]:
    def v(x):
        return "–" if x is None else x
    L = []
    if r.get("pass_check"):
        L += ["## Pass check", "", "Average % per trade after costs, open trades at their last price. To pass: enough trades, "
              "profitable in both halves, and better than the baseline.", "",
              "| Variant | Trades | Win % | Avg % | 1st half | 2nd half | Baseline avg % | Result |", "|---|---|---|---|---|---|---|---|"]
        L += [f"| {n} | {x['trades']} | {v(x['win_rate_pct'])} | **{v(x['avg_pct'])}** | {v(x['first_half'])} | {v(x['second_half'])} | "
              f"{v(x['baseline_avg_pct'])} | {'PASS' if x['passed'] else 'FAIL: ' + ', '.join(x['why'])} |"
              for n, x in r["pass_check"].items()] + [""]
    if r.get("overlap"):
        L += ["## Overlap", "", "| Variant | Signals | Also found by | Shared % |", "|---|---|---|---|"]
        L += [f"| {n} | {x['signals']} | {x['also_in']} | {x['shared_pct']} |" for n, x in r["overlap"].items()] + [""]
    acc = {n: b["overall"]["account"] for n, b in (r.get("breakout") or {}).items()
           if b["overall"].get("account") and ((b["overrides"].get("sizing") or {}).get("max_open_positions") or 0) < 100}
    if acc and (r.get("blends") or r.get("pass_check")):
        L += ["## Account result", "", "Real account with a limited number of slots, after costs, idle cash earning interest.", "",
              "| Variant | Return % a year | Max DD % (closed trades) |", "|---|---|---|"]
        L += [f"| {n} | **{a['cagr_pct']}** | {a['max_drawdown_closed_pct']} |" for n, a in acc.items()] + [""]
    if r.get("blends"):
        L += ["## Half the money in each", "", "Evened out monthly, month-end values, no cost for evening out. A blend helps only if it "
              "beats the better half on return, or loses clearly less at its worst.", "",
              "| Blend | 1st alone: % a year (max DD) | 2nd alone: % a year (max DD) | Together: % a year (max DD) | Correlation |",
              "|---|---|---|---|---|"]
        f = lambda x: f"{v(x['cagr_pct'])} ({v(x['max_drawdown_pct'])})"     # noqa: E731
        L += [f"| {' + '.join(b['of'])} | {f(b['first'])} | {f(b['second'])} | **{f(b['together'])}** | {b['monthly_correlation']} |"
              for b in r["blends"].values()] + [""]
    return L
