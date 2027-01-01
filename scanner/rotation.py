"""Paper portfolio for monthly momentum rotation (config `momentum` + `rotation`).

At each month's last close: rank the stocks (momentum_scores, the backtest's own ranking), hold the top
`top_n`, keep a holding while it ranks within `exit_rank`, and go to cash when the main index closes below its
200 DMA. Trades happen at the next session's open, back to equal weights.

An equal-weight portfolio of every eligible stock runs beside it with the same costs: the honest yardstick.
Every session since the last run is replayed in order, so late, missed or repeated runs change nothing.
Prices are adjusted for splits and dividends; holdings are rescaled when Yahoo revises them.

Files: <path>.csv (holdings and closed trades), <path>_value.csv (daily value), <path>.html, <path>.json (state).
"""
import copy
import html
import json
import logging
import math
from datetime import timedelta
from pathlib import Path

import pandas as pd

from .data import download_prices
from .indicators import sma
from .market_calendar import is_trading_day
from .momentum import score_tables, sleeves_from

log = logging.getLogger(__name__)

DEFAULTS = {"capital": 1000000, "path": "reports/momentum", "title": "Momentum paper portfolio"}
COLS = ["symbol", "company", "industry", "status", "rank", "bought", "avg_price", "shares", "last_date",
        "last_price", "value", "weight_pct", "pnl_pct", "sold", "sell_price"]
MIN_COVERAGE = 0.8


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **(cfg.get("rotation") or {})}


def _new_book(capital: float) -> dict:
    return {"cash": float(capital), "held": {}, "plan": None, "closed": []}


def new_state(cfg: dict) -> dict:
    c = settings(cfg)["capital"]
    return {"last_session": None, "planned_from": None, "main": _new_book(c), "equal_weight": _new_book(c),
            "values": [], "rebalances": []}


def _plan(book: dict, scores: pd.Series, sleeve: dict, below200: bool) -> dict:
    """Same choice as momentum.run_momentum(): keep what still ranks within exit_rank, then fill up."""
    if sleeve["regime_filter"] and below200:
        return {"cash": True, "want": {}}
    ranked = scores.dropna().sort_values(ascending=False)
    pos = {s: n + 1 for n, s in enumerate(ranked.index)}
    keep = sorted((s for s in book["held"] if pos.get(s, 1e9) <= sleeve["exit_rank"]),
                  key=lambda s: pos[s])[:sleeve["top_n"]]
    kept = set(keep)
    new = [s for s in ranked.index if s not in kept][:sleeve["top_n"] - len(keep)]
    return {"cash": False, "want": {s: pos[s] for s in keep + new}}


def _execute(book: dict, price, day: str, side: float) -> float:
    """Trade to equal weights at `price(symbol)`. Returns traded value / portfolio value."""
    want, held = book["plan"]["want"], book["held"]
    book["plan"] = None
    value = book["cash"] + sum(h["shares"] * price(s) for s, h in held.items())
    goal, traded = (value / len(want) if want else 0.0), 0.0
    for s in list(held):
        p, h = price(s), held[s]
        cur, target = h["shares"] * p, goal if s in want else 0.0
        if cur > target:
            book["cash"] += (cur - target) * (1 - side)
            traded += cur - target
            h["shares"] = target / p
            if target <= 0:
                book["closed"].append({"symbol": s, "bought": h["bought"], "avg_price": h["avg_price"], "sold": day,
                                       "sell_price": p, "pnl_pct": (p / h["avg_price"] - 1) * 100})
                del held[s]
    for s, rank in want.items():
        p = price(s)
        if not (p > 0):
            continue
        h = held.get(s) or {"shares": 0.0, "avg_price": p, "bought": day}
        buy = min(goal - h["shares"] * p, book["cash"] / (1 + side))
        if buy > 0:
            n = buy / p
            h["avg_price"] = (h["avg_price"] * h["shares"] + p * n) / (h["shares"] + n)
            h["shares"] += n
            book["cash"] -= buy * (1 + side)
            traded += buy
        if h["shares"] > 0:
            held[s] = {**h, "rank": rank}
    return traded / value if value else 0.0


def replay(state: dict, feats: dict, extra: dict, benchmarks: dict, cfg: dict) -> dict:
    """Move both portfolios forward over every session not seen yet. The first run plans from the latest close."""
    mk, mc = cfg["market"], cfg["momentum"]
    sleeve = sleeves_from(mc)
    if len(sleeve) != 1:
        raise ValueError("the paper portfolio supports one momentum sleeve")
    sleeve = sleeve[0]
    everything = {**sleeve, "top_n": 10 ** 6, "exit_rank": 10 ** 6, "regime_filter": False}
    scores = score_tables(feats, cfg, {sleeve["score"]})[sleeve["score"]]
    frames = {**extra, **feats}
    close = pd.DataFrame({s: f["close"] for s, f in frames.items()}).sort_index()
    open_ = pd.DataFrame({s: f["open"] for s, f in frames.items()}).reindex(close.index)
    have = close[list(feats)].notna().mean(axis=1)
    last = close.ffill()
    days = close.index
    index = benchmarks[mk.get("primary_benchmark", "nifty50")]["Close"].astype(float).reindex(days).ffill()
    index200 = sma(index, 200)
    marks = {k: b["Close"].astype(float).reindex(days).ffill() for k, b in benchmarks.items()}
    holidays = {str(h) for h in mk.get("holidays", [])}
    side = mc["cost_pct"] / 200
    cash_r = (1 + mc.get("cash_yield_pct", 0) / 100) ** (1 / 252) - 1
    books = {"main": sleeve, "equal_weight": everything}

    def plan(ts):
        for name, sl in books.items():
            row = scores.loc[ts]
            state[name]["plan"] = _plan(state[name], row, sl, bool(index[ts] < index200[ts]))
        state["planned_from"] = ts.date().isoformat()

    def month_ends_after(ts):
        d = ts.date() + timedelta(days=1)
        while not is_trading_day(d, holidays):
            d += timedelta(days=1)
        return d.month != ts.month

    # prices revised for a split or dividend: keep each holding's value, change its share count
    if state["last_session"]:
        seen = pd.Timestamp(state["last_session"])
        for name in books:
            for s, h in state[name]["held"].items():
                # Compare the session before the last one: on an ex-date Yahoo revises only the days before it
                old, at = h.get("anchor_price"), h.get("anchor_date")
                if not old:
                    old, at = h.get("last_price"), state["last_session"]
                at = pd.Timestamp(at)
                new = last.at[at, s] if s in last and at in last.index and seen in last.index else math.nan
                if old and new > 0 and abs(new / old - 1) > 1e-9:
                    h["shares"] *= old / new
                    h["avg_price"] *= new / old
                    h["anchor_price"], h["anchor_date"] = float(new), at.date().isoformat()   # a repeat run must not redo it
                    if last.at[seen, s] > 0:
                        h["last_price"] = float(last.at[seen, s])
        todo = days[days > seen]
    else:
        todo = days[-1:]

    for ts in todo:
        if have[ts] < MIN_COVERAGE:
            log.warning("rotation: only %.0f%% of stocks have prices for %s; waiting for the rest",
                        have[ts] * 100, ts.date())
            break
        day, i = ts.date().isoformat(), days.get_loc(ts)
        first = state["last_session"] is None
        if not first:
            before = days[i - 1]
            # planned too early: the market opened on a day the holiday list calls closed. Plan again at month end
            if state["planned_from"] and state["rebalances"] and before.month == ts.month:
                for name in books:
                    state[name]["plan"] = None
            # an unlisted holiday can hide a month end until the next month starts; the plan is the same
            if before.month != ts.month and state["planned_from"] != before.date().isoformat():
                plan(before)
            due = state["main"]["plan"] is not None

            def price(s):
                o = open_.at[ts, s] if s in open_ else math.nan
                return float(o) if o > 0 else float(last[s].iloc[i - 1]) if s in last else math.nan
            for name in books:
                b = state[name]
                b["cash"] *= 1 + cash_r
                if b["plan"] is not None:
                    in_cash = b["plan"]["cash"]
                    turnover = _execute(b, price, day, side)
                    if name == "main":
                        state["rebalances"].append({"date": day, "signal": state["planned_from"], "in_cash": in_cash,
                                                    "holdings": len(b["held"]), "turnover_pct": round(100 * turnover, 1)})
            for name in books:
                for s, h in state[name]["held"].items():
                    h["last_price"], h["last_date"] = float(last.at[ts, s]), day
                    k = i if h["bought"] == day or i == 0 else i - 1
                    h["anchor_price"], h["anchor_date"] = float(last[s].iloc[k]), days[k].date().isoformat()
            row = {"date": day, **{n: round(_value(state[n]), 2) for n in books},
                   **{k: round(float(m[ts]), 2) for k, m in marks.items()}, "rebalanced": due}
            state["values"].append(row)
        else:
            c = settings(cfg)["capital"]
            state["values"].append({"date": day, "main": c, "equal_weight": c,
                                    **{k: round(float(m[ts]), 2) for k, m in marks.items()}, "rebalanced": False})
        if first or month_ends_after(ts):
            plan(ts)
        state["last_session"] = day
    return state


def _value(book: dict) -> float:
    return book["cash"] + sum(h["shares"] * h["last_price"] for h in book["held"].values())


def rows(state: dict, info: dict) -> list[dict]:
    b, value, out = state["main"], _value(state["main"]), []
    want = b["plan"]["want"] if b["plan"] else None
    for s, h in sorted(b["held"].items(), key=lambda x: x[1]["rank"]):
        v = h["shares"] * h["last_price"]
        out.append({"symbol": s, "status": "SELL_NEXT_OPEN" if want is not None and s not in want else "HOLD",
                    "rank": (want or {}).get(s, h["rank"]), "bought": h["bought"], "avg_price": h["avg_price"],
                    "shares": h["shares"], "last_date": h["last_date"], "last_price": h["last_price"], "value": v,
                    "weight_pct": 100 * v / value, "pnl_pct": (h["last_price"] / h["avg_price"] - 1) * 100})
    for s, rank in (want or {}).items():
        if s not in b["held"]:
            out.append({"symbol": s, "status": "BUY_NEXT_OPEN", "rank": rank})
    out += [{**c, "status": "SOLD"} for c in reversed(b["closed"])]
    for r in out:
        m = info.get(r["symbol"], {})
        r.update(company=m.get("company"), industry=m.get("industry"))
        for k in ("avg_price", "shares", "last_price", "value", "weight_pct", "pnl_pct", "sell_price"):
            if r.get(k) is not None:
                r[k] = round(r[k], 2)
    return [{k: r.get(k) for k in COLS} for r in out]


def summary(state: dict) -> dict:
    v = state["values"]
    a, z = v[0], v[-1]
    keys = [k for k in z if k not in ("date", "rebalanced")]
    peak, dd = 0.0, 0.0
    for x in v:
        peak = max(peak, x["main"])
        dd = min(dd, x["main"] / peak - 1)
    p = state["main"]["plan"]
    return {"since": a["date"], "to": z["date"], "value": z["main"], "holdings": len(state["main"]["held"]),
            "return_pct": {k: round((z[k] / a[k] - 1) * 100, 2) for k in keys}, "max_drawdown_pct": round(dd * 100, 2),
            "next": None if p is None else "go to cash" if p["cash"] else f"rebalance to {len(p['want'])} stocks"}


def load(cfg: dict) -> dict:
    p = Path(f"{settings(cfg)['path']}.json")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else new_state(cfg)


def run(cfg: dict, feats: dict, benchmarks: dict, universe: pd.DataFrame, cutoff=None) -> dict:
    state = load(cfg)
    held = {s for b in ("main", "equal_weight") for s in state[b]["held"]}
    held |= {s for b in ("main", "equal_weight") if state[b]["plan"] for s in state[b]["plan"]["want"]}
    missing, extra = sorted(held - set(feats)), {}
    if missing:         # left the index since they were bought: still needed to value and sell them
        raw = download_prices(missing, period="6mo", suffix=cfg["data"].get("symbol_suffix", ".NS"))
        extra = {s: f.rename(columns=str.lower) for s, f in raw.items()}
        if cutoff is not None:
            extra = {s: f[f.index <= pd.Timestamp(cutoff)] for s, f in extra.items()}
        for b in ("main", "equal_weight"):      # no prices at all: keep the last known one until it is sold
            for s, h in state[b]["held"].items():
                if s not in feats and s not in extra:
                    log.warning("rotation: no prices for %s, valued at its last price", s)
                    extra[s] = pd.DataFrame({"open": [math.nan], "close": [h["last_price"]]},
                                            index=[pd.Timestamp(h["last_date"])])
    before = copy.deepcopy(state)
    replay(state, feats, extra, benchmarks, cfg)
    if state != before:
        save(state, universe.set_index("symbol").to_dict("index"), cfg)
    return {"summary": summary(state), "path": settings(cfg)["path"]}


def save(state: dict, info: dict, cfg: dict) -> None:
    base = Path(settings(cfg)["path"])
    base.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows(state, info), columns=COLS).to_csv(f"{base}.csv", index=False)
    pd.DataFrame(state["values"]).rename(columns={"main": "momentum"}).to_csv(f"{base}_value.csv", index=False)
    Path(f"{base}.json").write_text(json.dumps(state, indent=1) + "\n", encoding="utf-8")
    Path(f"{base}.html").write_text(render_html(state, info, cfg), encoding="utf-8")


def render_html(state: dict, info: dict, cfg: dict) -> str:
    e, sm, s = html.escape, summary(state), settings(cfg)
    mc, cur = cfg["momentum"], cfg["market"].get("currency", "₹")
    names = {"main": "Momentum", "equal_weight": "All stocks, equal weight", "nifty50": "Nifty 50", "nifty500": "Nifty 500"}

    def pct(v):
        if v is None:
            return "<td class=n>–</td>"
        return f"<td class='n {'up' if v > 0 else 'down' if v < 0 else ''}'>{v:+.2f}%</td>"

    def num(v):
        return "<td class=n>–</td>" if v is None else f"<td class=n>{v:,.2f}</td>"

    def table(head, body, empty):
        th = "".join(f"<th{' class=n' if h[0] == '#' else ''}>{h.lstrip('#')}</th>" for h in head)
        return f"<div class=w><table><tr>{th}</tr>{body or f'<tr><td colspan={len(head)}>{empty}</td></tr>'}</table></div>"

    def who(r):
        return f"<td><b>{e(r['symbol'])}</b><br><small>{e(r['company'] or '')}</small></td>"
    all_rows = rows(state, info)
    held = "".join(f"<tr><td class=n>{r['rank']}</td>{who(r)}<td>{r['bought']}</td>{num(r['avg_price'])}{num(r['last_price'])}"
                   f"{pct(r['pnl_pct'])}{num(r['weight_pct'])}<td>{'<b>Sell</b>' if r['status'] != 'HOLD' else 'Hold'}</td></tr>"
                   for r in all_rows if r["status"] in ("HOLD", "SELL_NEXT_OPEN"))
    buys = "".join(f"<tr><td class=n>{r['rank']}</td>{who(r)}<td>{e(r['industry'] or '')}</td></tr>"
                   for r in all_rows if r["status"] == "BUY_NEXT_OPEN")
    sold = "".join(f"<tr>{who(r)}<td>{r['bought']}</td>{num(r['avg_price'])}<td>{r['sold']}</td>{num(r['sell_price'])}"
                   f"{pct(r['pnl_pct'])}</tr>" for r in all_rows if r["status"] == "SOLD")
    cmp_ = "".join(f"<tr><td>{e(names.get(k, k))}</td>{pct(v)}</tr>" for k, v in sm["return_pct"].items())
    p = state["main"]["plan"]
    todo = ("No trades planned. The next check is the month's last close." if p is None else
            "The main index is below its 200-day average: hold cash from the next open." if p["cash"] else
            f"Trade to {len(p['want'])} equal positions at the next open (planned from the {state['planned_from']} close).")
    cash = 100 * state["main"]["cash"] / sm["value"]
    cards = "".join(f"<div class=c><small>{k}</small><br><b>{v}</b></div>" for k, v in (
        ("Value", f"{cur}{sm['value']:,.0f}"), ("Return", f"{sm['return_pct']['main']:+.2f}%"),
        ("Worst drop", f"{sm['max_drawdown_pct']:.2f}%"), ("Holdings", sm["holdings"]), ("Cash", f"{cash:.0f}%")))
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(s['title'])}</title><style>
:root{{color-scheme:light dark;--line:#8884;--mute:#7a808a;--up:#0f8a4b;--down:#c2352b}}
@media (prefers-color-scheme:dark){{:root{{--up:#34c47c;--down:#f0675c}}}}
body{{font:15px/1.45 system-ui,sans-serif;max-width:1000px;margin:0 auto;padding:20px}}
small,.m{{color:var(--mute)}}h2{{margin-top:28px;font-size:18px}}.w{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:7px 9px;border-bottom:1px solid var(--line);text-align:left}}
.n{{text-align:right;font-variant-numeric:tabular-nums}}.up{{color:var(--up)}}.down{{color:var(--down)}}
.g{{display:flex;flex-wrap:wrap;gap:10px}}.c{{border:1px solid var(--line);border-radius:8px;padding:9px 13px}}
</style></head><body><h1>{e(s['title'])}</h1>
<p class=m>{sm['since']} to {sm['to']}. Top {mc['top_n']} stocks by 6- and 12-month momentum, checked once a month. A holding stays
while it ranks in the top {mc['exit_rank']}. Costs {mc['cost_pct']:g}% per round trip; idle cash earns {mc.get('cash_yield_pct', 0):g}% a year. Before tax.</p>
<div class=g>{cards}</div><h2>Next</h2><p>{todo}</p>
<h2>Compared with</h2>{table(["Since " + sm["since"], "#Return"], cmp_, "")}
{'<h2>Buy at the next open</h2>' + table(["#Rank", "Stock", "Industry"], buys, "") if buys else ''}
<h2>Holdings</h2>{table(["#Rank", "Stock", "Bought", "#Avg price", "#Last", "#P&L", "#Weight %", "Action"], held, "All in cash")}
<h2>Sold</h2>{table(["Stock", "Bought", "#Avg price", "Sold", "#Price", "#P&L"], sold, "Nothing sold yet")}
</body></html>
"""
