"""Paper trades for Larry Connors' Double 7s, kept apart from the breakout tracker.

After each close: a stock above its 200 DMA that closes at a 7-day low is bought at the next open; a held
stock that closes at a 7-day high is sold at the next open. At most `slots` trades at once, lowest RSI(2)
first. The signals come from dips.signals(), the same code as the backtest.

One config block per strategy, each with its own files: `double7` (plain) and `selective7`, which adds filters:
top_momentum (only the N strongest stocks), max_rsi2 (only sharp dips) and market_filter (main index above its
200 DMA). Filters only limit new buys; held trades are sold by the same rule.

Every session since the last run is replayed in order, so late or missed runs change nothing, and running
twice for one session adds nothing. Files: <path>.csv, <path>.json (also remembers the last session), <path>.html.
"""
import html
import json
import logging
import math
from datetime import datetime
from pathlib import Path

import pandas as pd

from .data import download_prices
from .dips import signals
from .tracker import _adjust_for_split, _clean

log = logging.getLogger(__name__)

COLS = ["id", "symbol", "company", "industry", "status", "signal_date", "rsi2", "entry_date", "entry_price",
        "last_date", "last_close", "current_pct", "exit_date", "exit_price", "result", "pnl_pct",
        "pnl_after_cost_pct", "index_pct", "days_held"]
HELD = ("OPEN", "SELL_NEXT_OPEN")
ACTIVE = HELD + ("BUY_NEXT_OPEN",)
DEFAULTS = {"enabled": False, "slots": 10, "path": "reports/double7", "title": "Double 7s paper trades",
            "top_momentum": None, "max_rsi2": None, "market_filter": False}
STRATEGIES = ("double7", "selective7")
MIN_COVERAGE = 0.8      # share of stocks that must have a bar before a session is processed
GONE_AFTER = 10         # sessions without a price before a trade is closed at its last close


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **(cfg.get("double7") or {})}


def run_all(cfg: dict, feats: dict, benchmarks: dict, universe: pd.DataFrame) -> dict[str, dict]:
    """Update every enabled strategy. Returns {config block: result}."""
    out = {}
    for name in STRATEGIES:
        view = {**cfg, "double7": cfg.get(name) or {}}
        if settings(view)["enabled"]:
            out[name] = run(view, feats, benchmarks, universe)
    return out


def describe(results: dict[str, dict]) -> str:
    lines = []
    for r in results.values():
        t = r["summary"]
        lines.append(f"{r['title']}: {t['open']} open, {t['to_buy']} to buy, {t['to_sell']} to sell at the next open, "
                     f"{t['closed']} closed, win {t['win_rate_pct']}%  ->  {r['path']}.{{csv,json,html}}")
    return "\n".join(lines)


def load(path: str) -> tuple[list[dict], str | None]:
    c, j = Path(f"{path}.csv"), Path(f"{path}.json")
    if not c.exists() or not j.exists():
        return [], None
    dates = {k: str for k in COLS if k.endswith("_date")}
    df = pd.read_csv(c, dtype={**dates, "symbol": str}, keep_default_na=False,
                     na_values={k: [""] for k in COLS if k != "symbol"})
    return [{k: _clean(r.get(k)) for k in COLS} for r in df.to_dict("records")], \
        json.loads(j.read_text(encoding="utf-8")).get("last_session")


def _close(r: dict, price: float, day: str, index_open, cost: float, result: str | None = None) -> None:
    g = price / r["entry_price"]
    side = cost / 200
    r.update(status="CLOSED", exit_date=day, exit_price=round(price, 2), pnl_pct=round((g - 1) * 100, 2),
             pnl_after_cost_pct=round((g * (1 - side) / (1 + side) - 1) * 100, 2),
             current_pct=round((g - 1) * 100, 2), result=result or ("PROFIT" if g > 1 else "LOSS"))
    try:
        a, b = float(index_open[pd.Timestamp(r["entry_date"])]), float(index_open[pd.Timestamp(day)])
        r["index_pct"] = round((b / a - 1) * 100, 2) if a > 0 and b > 0 else None
    except (KeyError, TypeError):
        r["index_pct"] = None


def step_sessions(rows: list[dict], last_session: str | None, table: dict, extra: dict, info: dict,
                  index_open, cfg: dict) -> str | None:
    """Replay every session after `last_session`. Returns the last session processed.

    extra: price frames for held stocks that left the universe.
    """
    s, cost = settings(cfg), float(cfg["exits"]["cost_pct"])
    close, open_ = table["close"], table["open"]
    have = close.notna().mean(axis=1)
    days = close.index[close.index > pd.Timestamp(last_session)] if last_session else close.index[-1:]
    frames = {}

    def bars(sym):
        if sym not in frames:
            if sym in close:
                frames[sym] = pd.DataFrame({"open": open_[sym], "close": close[sym], "sell": table["sell"][sym]})
            elif sym in extra:
                f = extra[sym]
                frames[sym] = f.assign(sell=f["close"] >= f["close"].rolling(7).max())[["open", "close", "sell"]]
            else:
                frames[sym] = pd.DataFrame(columns=["open", "close", "sell"])
            frames[sym] = frames[sym][frames[sym]["close"].notna()]
        return frames[sym]

    for r in rows:
        if r["status"] in HELD:
            _adjust_for_split(r, bars(r["symbol"]))
    done = last_session
    for ts in days:
        if have[ts] < MIN_COVERAGE:
            log.warning("double7: only %.0f%% of stocks have prices for %s; waiting for the rest",
                        have[ts] * 100, ts.date())
            break
        day = ts.date().isoformat()
        for r in rows:                                          # the open: fill yesterday's decisions
            if r["status"] not in ACTIVE:
                continue
            f = bars(r["symbol"])
            o = float(f.at[ts, "open"]) if ts in f.index else math.nan
            if r["status"] == "BUY_NEXT_OPEN":
                if o > 0:
                    r.update(status="OPEN", entry_date=day, entry_price=round(o, 4), days_held=-1)
                else:
                    r.update(status="CANCELLED", exit_date=day, result="NO PRICE")
            elif r["status"] == "SELL_NEXT_OPEN" and o > 0:
                r["days_held"] += 1
                _close(r, o, day, index_open, cost)
        for r in rows:                                          # the close: mark, then decide what to sell
            if r["status"] not in HELD:
                continue
            f = bars(r["symbol"])
            r["days_held"] = int(r["days_held"] or 0) + 1
            if ts in f.index:
                c = float(f.at[ts, "close"])
                r.update(last_date=day, last_close=round(c, 4), current_pct=round((c / r["entry_price"] - 1) * 100, 2))
                if bool(f.at[ts, "sell"]):
                    r["status"] = "SELL_NEXT_OPEN"
            elif int((close.index > pd.Timestamp(r["last_date"] or r["entry_date"])).sum()
                     - (close.index > ts).sum()) >= GONE_AFTER:
                log.warning("double7: no prices for %s, closed at its last price", r["symbol"])
                _close(r, float(r["last_close"] or r["entry_price"]), day, index_open, cost, "NO LONGER TRADED")
        held = {r["symbol"] for r in rows if r["status"] in HELD}
        free = s["slots"] - sum(r["status"] == "OPEN" for r in rows)
        b, r2 = table["buy"].loc[ts], table["rsi2"].loc[ts]
        want = sorted((x for x in b.index[b.to_numpy(bool)] if x not in held), key=lambda x: (r2[x], x))
        next_id = max([int(r["id"]) for r in rows] or [0]) + 1
        for x in want[:max(free, 0)]:
            m = info.get(x, {})
            rows.append({k: None for k in COLS} | {
                "id": next_id, "symbol": x, "company": m.get("company"), "industry": m.get("industry"),
                "status": "BUY_NEXT_OPEN", "signal_date": day, "rsi2": round(float(r2[x]), 1),
                "last_date": day, "last_close": round(float(close.at[ts, x]), 4)})
            next_id += 1
        done = day
    return done


def summary(rows: list[dict], slots: int) -> dict:
    c = [r for r in rows if r["status"] == "CLOSED"]
    wins = sum(r["pnl_after_cost_pct"] > 0 for r in c)
    net = sum(r["pnl_after_cost_pct"] for r in c)
    idx = [r["index_pct"] for r in c if r["index_pct"] is not None]
    return {"open": sum(r["status"] == "OPEN" for r in rows),
            "to_buy": sum(r["status"] == "BUY_NEXT_OPEN" for r in rows),
            "to_sell": sum(r["status"] == "SELL_NEXT_OPEN" for r in rows), "closed": len(c), "wins": wins,
            "win_rate_pct": round(100 * wins / len(c), 1) if c else None,
            "avg_pct": round(sum(r["pnl_pct"] for r in c) / len(c), 2) if c else None,
            "avg_after_cost_pct": round(net / len(c), 2) if c else None,
            "avg_index_pct": round(sum(idx) / len(idx), 2) if idx else None,
            "account_after_cost_pct": round(net / slots, 2)}


def run(cfg: dict, feats: dict, benchmarks: dict, universe: pd.DataFrame) -> dict:
    s = settings(cfg)
    rows, last = load(s["path"])
    missing = sorted({r["symbol"] for r in rows if r["status"] in ACTIVE} - set(feats))
    extra = {}
    if missing:
        try:
            raw = download_prices(missing, period="6mo", suffix=cfg["data"].get("symbol_suffix", ".NS"))
            extra = {x: f.rename(columns=str.lower) for x, f in raw.items()}
        except Exception as e:  # noqa: BLE001 - one unlisted stock must not stop the rest
            log.warning("double7: price download failed for %s: %s", missing, e)
    main = benchmarks[cfg["market"].get("primary_benchmark", "nifty50")]
    last = step_sessions(rows, last, signals(feats, cfg, {**s, "rule": "double7"}, main["Close"]), extra,
                         universe.set_index("symbol").to_dict("index"), main.get("Open"), cfg)
    save(rows, last, cfg)
    return {"summary": summary(rows, s["slots"]), "last_session": last, "path": s["path"], "title": s["title"]}


def save(rows: list[dict], last_session: str | None, cfg: dict) -> None:
    s, cost = settings(cfg), cfg["exits"]["cost_pct"]
    base = Path(s["path"])
    base.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=COLS).to_csv(f"{base}.csv", index=False)
    Path(f"{base}.json").write_text(json.dumps({
        "last_session": last_session, "rules": {"slots": s["slots"], "cost_pct": cost},
        "summary": summary(rows, s["slots"]), "trades": rows}, indent=2, default=str) + "\n", encoding="utf-8")
    Path(f"{base}.html").write_text(render_html(rows, last_session, s, cost, cfg["market"].get("index_label", "Nifty 50")), encoding="utf-8")


def render_html(rows: list[dict], last_session: str | None, s: dict, cost: float, index: str = "index") -> str:
    e, sm = html.escape, summary(rows, s["slots"])

    def num(v, pct=False):
        if v is None:
            return "<td class='n'>–</td>"
        cls = (" up" if v > 0 else " down" if v < 0 else "") if pct else ""
        return f"<td class='n{cls}'>{f'{v:+.2f}%' if pct else f'{v:,.2f}'}</td>"

    def table(head, body, empty):
        th = "".join(f"<th{'' if h[0] != '#' else ' class=n'}>{h.lstrip('#')}</th>" for h in head)
        return f"<div class='w'><table><tr>{th}</tr>{body or f'<tr><td colspan={len(head)}>{empty}</td></tr>'}</table></div>"

    def name(r):
        return f"<td><b>{e(r['symbol'])}</b><br><small>{e(r.get('company') or '')}</small></td>"
    buy = "".join(f"<tr>{name(r)}<td>{r['signal_date']}</td>{num(r['last_close'])}{num(r['rsi2'])}</tr>"
                  for r in rows if r["status"] == "BUY_NEXT_OPEN")
    held = "".join(f"<tr>{name(r)}<td>{r['entry_date']}</td>{num(r['entry_price'])}{num(r['last_close'])}"
                   f"{num(r['current_pct'], True)}<td class='n'>{r['days_held']}</td>"
                   f"<td>{'<b>Sell at next open</b>' if r['status'] == 'SELL_NEXT_OPEN' else 'Hold'}</td></tr>"
                   for r in sorted((r for r in rows if r["status"] in HELD), key=lambda r: r["status"] == "OPEN"))
    closed = "".join(f"<tr>{name(r)}<td>{r['entry_date']}</td>{num(r['entry_price'])}<td>{r['exit_date']}</td>"
                     f"{num(r['exit_price'])}{num(r['pnl_pct'], True)}{num(r['pnl_after_cost_pct'], True)}"
                     f"{num(r['index_pct'], True)}<td class='n'>{r['days_held']}</td></tr>"
                     for r in reversed(rows) if r["status"] == "CLOSED")

    def pct(v, sign="+"):
        return "–" if v is None else format(v, f"{sign}.2f") + "%"
    cards = "".join(f"<div class='c'><small>{k}</small><br><b>{v}</b></div>" for k, v in (
        ("Open", sm["open"] + sm["to_sell"]), ("Buy at next open", sm["to_buy"]), ("Closed", sm["closed"]),
        ("Win rate, after costs", "–" if sm["win_rate_pct"] is None else f"{sm['win_rate_pct']}%"),
        ("Average trade, after costs", pct(sm["avg_after_cost_pct"])),
        (f"{e(index)} over the same days", pct(sm["avg_index_pct"])),
        ("Closed trades on the account", pct(sm["account_after_cost_pct"]) if sm["closed"] else "–")))
    limits = [t for ok, t in ((s["top_momentum"], f"the stock is in the top {s['top_momentum']} by momentum"),
                              (s["max_rsi2"], f"the dip is sharp (RSI(2) below {s['max_rsi2']})"),
                              (s["market_filter"], f"the {e(index)} is above its 200-day average")) if ok]
    only = f" Buys only when {', '.join(limits[:-1])}{' and ' if limits[1:] else ''}{limits[-1]}." if limits else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(s["title"])}</title><style>
:root{{color-scheme:light dark;--line:#8884;--mute:#7a808a;--up:#0f8a4b;--down:#c2352b}}
@media (prefers-color-scheme:dark){{:root{{--up:#34c47c;--down:#f0675c}}}}
body{{font:15px/1.45 system-ui,sans-serif;max-width:1000px;margin:0 auto;padding:20px}}
small,.m{{color:var(--mute)}}h2{{margin-top:28px;font-size:18px}}.w{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%}}td,th{{padding:7px 9px;border-bottom:1px solid var(--line);text-align:left}}
.n{{text-align:right;font-variant-numeric:tabular-nums}}.up{{color:var(--up)}}.down{{color:var(--down)}}
.g{{display:flex;flex-wrap:wrap;gap:10px}}.c{{border:1px solid var(--line);border-radius:8px;padding:9px 13px}}
</style></head><body><h1>{e(s["title"])}</h1>
<p class="m">Prices up to {last_session or '–'}. Buys a stock above its 200-day average that closes at a 7-day low, sells
when it closes at a 7-day high, both at the next open. At most {s['slots']} trades, each {100 / s['slots']:g}% of the
account. No stoploss.{only} Costs assumed at {cost:g}% per round trip.</p><div class="g">{cards}</div>
<h2>Buy at the next open</h2>{table(["Stock", "Signal", "#Close", "#RSI(2)"], buy, "Nothing to buy")}
<h2>Held</h2>{table(["Stock", "Bought", "#Price", "#Last", "#Now", "#Sessions", "Action"], held, "No open trades")}
<h2>Closed</h2>{table(["Stock", "Bought", "#Price", "Sold", "#Price", "#P&L", "#After costs", f"#{e(index)}", "#Sessions"], closed, "No closed trades yet")}
</body></html>
"""
