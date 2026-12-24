"""Paper trades: every stock sent on Telegram is followed as a BUY until it exits.

Each pick is paper-traded once per strategy in config.yaml -> tracker.strategies, so they can be compared:
  * breakout: the buy-stop from the scan. Fills on the first session whose high reaches `buy_above`
    (at the open if it gaps above it). Skipped if it opens above `skip_above`; NOT_TRIGGERED if it
    never fills within `wait_sessions` sessions.
  * retest: WATCHING until the price comes back to the breakout level and holds (scanner/retest.py).
    It then gets a buy-stop for the next session (WAITING). BREAKOUT_FAILED if it closes well below
    the level first, NOT_TRIGGERED if there is no confirmed retest in time.
Once bought, both use target = entry + target_pct %, stoploss = entry - stoploss_pct %, checked from
the entry day on, exactly as the backtest's exits.mode = fixed. A gap through either level exits at the
open; if one bar touches both, the stoploss is assumed to have hit first (conservative).
A stock that is already active under a strategy is not added to that strategy again.

Everything lives in one set of files: <path>.csv, <path>.json and <path>.html.
"""
import html
import json
import logging
import math
from datetime import datetime
from pathlib import Path

import pandas as pd

from . import retest as RT

log = logging.getLogger(__name__)

COLS = ["id", "action", "symbol", "company", "industry", "setup", "strategy", "recommended_on", "buy_above",
        "skip_above", "status", "sessions_waited", "entry_date", "entry_price", "target",
        "stoploss", "last_date", "last_close", "current_pct", "exit_date", "exit_price",
        "result", "pnl_pct", "days_held", "alerted", "level", "level_atr", "retest_low", "retested"]
ACTIVE = ("WATCHING", "WAITING", "OPEN")
CLOSED = ("TARGET_HIT", "STOPLOSS_HIT")
NOT_BOUGHT = ("NOT_TRIGGERED", "SKIPPED_GAP", "BREAKOUT_FAILED")
DEFAULTS = {"enabled": True, "target_pct": 15.0, "stoploss_pct": 5.0, "wait_sessions": 5,
            "strategies": ["breakout", "retest"], "path": "reports/trades"}


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **(cfg.get("tracker") or {})}


def _clean(v):
    if v is None:
        return None
    if isinstance(v, float) and math.isnan(v):
        return None
    if hasattr(v, "item"):          # numpy scalar -> python
        v = v.item()
    return v


def load(path: str) -> list[dict]:
    p = Path(f"{path}.csv")
    if not p.exists():
        return []
    df = pd.read_csv(p, dtype={"recommended_on": str, "entry_date": str, "last_date": str,
                               "exit_date": str})
    rows = [{k: _clean(r.get(k)) for k in COLS} for r in df.to_dict("records")]
    for r in rows:
        r["alerted"] = str(r.get("alerted")).lower() in ("true", "1")
        r["retested"] = str(r.get("retested")).lower() in ("true", "1")
        r["strategy"] = r.get("strategy") or "breakout"
        r["sessions_waited"] = int(r.get("sessions_waited") or 0)
    return rows


def add_picks(rows: list[dict], picks: list[dict], session: str,
              strategies=("breakout",)) -> list[dict]:
    """Add today's Telegram picks, one row per strategy (skipping those already being tracked)."""
    active = {(r["symbol"], r["strategy"]) for r in rows if r["status"] in ACTIVE}
    next_id = max([int(r["id"]) for r in rows] or [0]) + 1
    for p in picks:
        for strat in strategies:
            if (p["symbol"], strat) in active:
                log.info("tracker: %s already tracked (%s), not added again", p["symbol"], strat)
                continue
            row = {k: None for k in COLS} | {
                "id": next_id, "action": "BUY", "symbol": p["symbol"], "company": p.get("company"),
                "industry": p.get("industry"), "setup": p.get("setup"), "strategy": strat,
                "recommended_on": session, "sessions_waited": 0, "alerted": False, "retested": False}
            if strat == "retest":
                if p.get("setup") != "breakout" or not p.get("base_high") or not p.get("atr"):
                    continue    # only a breakout has a level to retest
                row.update(status="WATCHING", level=round(float(p["base_high"]), 2),
                           level_atr=round(float(p["atr"]), 4))
            else:
                row.update(status="WAITING", buy_above=round(float(p["trigger"]), 2),
                           skip_above=round(float(p.get("max_entry") or p["trigger"]), 2))
            rows.append(row)
            active.add((p["symbol"], strat))
            next_id += 1
    return rows


def _watch(r: dict, bar, day: str, cfg: dict, can_buy: bool) -> None:
    """Move a retest row forward by one session that did not buy it."""
    w = {"level": r["level"], "level_atr": r["level_atr"], "retest_low": r["retest_low"],
         "retested": r["retested"], "waited": r["sessions_waited"]}
    state, plan = RT.step(w, bar, cfg, can_buy=can_buy)
    r.update(sessions_waited=w["waited"], retested=w["retested"], retest_low=round(w["retest_low"], 2),
             status="WATCHING", buy_above=None, skip_above=None)
    if state == "confirmed":
        r.update(status="WAITING", buy_above=round(plan["trigger"], 2),
                 skip_above=round(plan["max_entry"], 2))
    elif state == "failed":
        r.update(status="BREAKOUT_FAILED", exit_date=day, result="NOT BOUGHT")
    elif state == "expired":
        r.update(status="NOT_TRIGGERED", exit_date=day, result="NOT BOUGHT")


def _open_trade(r: dict, price: float, day: str, s: dict) -> None:
    r.update(status="OPEN", entry_date=day, entry_price=round(price, 2),
             target=round(price * (1 + s["target_pct"] / 100), 2),
             stoploss=round(price * (1 - s["stoploss_pct"] / 100), 2))


def _close_trade(r: dict, price: float, day: str, status: str, held: int) -> None:
    pnl = (price / r["entry_price"] - 1) * 100
    r.update(status=status, exit_date=day, exit_price=round(price, 2), pnl_pct=round(pnl, 2),
             result="PROFIT" if pnl > 0 else "LOSS", days_held=held, current_pct=round(pnl, 2),
             alerted=False)


def _adjust_for_split(r: dict, f) -> None:
    """Rescale a trade's levels when the stock split since the last run (tracker.adjust_splits).

    Yahoo rewrites the whole price history after a split, so the close stored for `last_date` no longer
    matches. Small differences (dividends, data fixes) are left alone.
    """
    if not r.get("last_date") or not r.get("last_close"):
        return
    ts = pd.Timestamp(r["last_date"])
    if ts not in f.index or not float(f.at[ts, "close"]) > 0:
        return
    k = float(f.at[ts, "close"]) / float(r["last_close"])
    if 0.8 < k < 1.25:
        return
    log.info("tracker: %s split, levels x %.4f", r["symbol"], k)
    for c in ("buy_above", "skip_above", "entry_price", "target", "stoploss", "last_close", "level", "retest_low"):
        if r.get(c) is not None:
            r[c] = round(float(r[c]) * k, 2)
    if r.get("level_atr") is not None:
        r["level_atr"] = round(float(r["level_atr"]) * k, 4)


def update(rows: list[dict], prices: dict, cfg: dict, cutoff=None, can_buy=None) -> list[dict]:
    """Walk each active trade forward over sessions it hasn't seen yet.

    prices: {symbol: DataFrame with open/high/low/close columns, DatetimeIndex}; retest rows also
    need volume, vol_avg50 and atr.
    can_buy: function(date) -> False when the market regime blocked new longs that day, so a retest
    is not confirmed in a weak market (breakout picks are already filtered by the scan).
    Returns the trades that closed in this update.
    """
    s = settings(cfg)
    cut = pd.Timestamp(cutoff) if cutoff is not None else None
    closed_now = []
    for r in rows:
        if r["status"] not in ACTIVE:
            continue
        f = prices.get(r["symbol"])
        if f is None or not len(f):
            log.warning("tracker: no prices for %s", r["symbol"])
            continue
        if s.get("adjust_splits"):
            _adjust_for_split(r, f)
        seen = pd.Timestamp(r.get("last_date") or r["recommended_on"])
        bars = f[f.index > seen]
        if cut is not None:
            bars = bars[bars.index <= cut]
        for ts, b in bars.iterrows():
            day = pd.Timestamp(ts).date().isoformat()
            o, h, l, c = (float(b[k]) for k in ("open", "high", "low", "close"))
            if any(math.isnan(x) for x in (o, h, l, c)):
                continue
            retest = r["strategy"] == "retest"
            ok = can_buy is None or can_buy(ts)
            if r["status"] == "WATCHING":
                _watch(r, b, day, cfg, ok)
            elif r["status"] == "WAITING":
                r["sessions_waited"] = int(r.get("sessions_waited") or 0) + 1
                if o > r["skip_above"]:
                    r.update(status="SKIPPED_GAP", exit_date=day, result="SKIPPED")
                elif h >= r["buy_above"]:
                    _open_trade(r, max(o, r["buy_above"]), day, s)
                    r["days_held"] = 0
                    if l <= r["stoploss"]:
                        _close_trade(r, r["stoploss"], day, "STOPLOSS_HIT", 0)
                    elif h >= r["target"]:
                        _close_trade(r, r["target"], day, "TARGET_HIT", 0)
                    if r["status"] in CLOSED:
                        closed_now.append(r)
                elif retest:          # the buy-stop was good for this session only: back to watching
                    r["sessions_waited"] -= 1      # _watch() counts this session itself
                    _watch(r, b, day, cfg, ok and r["sessions_waited"] + 1 <= RT.settings(cfg)["wait_sessions"])
                elif r["sessions_waited"] >= s["wait_sessions"]:
                    r.update(status="NOT_TRIGGERED", exit_date=day, result="NOT BOUGHT")
            elif r["status"] == "OPEN":
                held = int(r.get("days_held") or 0) + 1
                r["days_held"] = held
                sl, tg = r["stoploss"], r["target"]
                if o <= sl:
                    _close_trade(r, o, day, "STOPLOSS_HIT", held)
                elif o >= tg:
                    _close_trade(r, o, day, "TARGET_HIT", held)
                elif l <= sl:
                    _close_trade(r, sl, day, "STOPLOSS_HIT", held)
                elif h >= tg:
                    _close_trade(r, tg, day, "TARGET_HIT", held)
                if r["status"] in CLOSED:
                    closed_now.append(r)
            r["last_date"] = day
            r["last_close"] = round(c, 2)
            if r["status"] == "OPEN":
                r["current_pct"] = round((c / r["entry_price"] - 1) * 100, 2)
            if r["status"] not in ACTIVE:
                break
    return closed_now


def summary(rows: list[dict]) -> dict:
    closed = [r for r in rows if r["status"] in CLOSED]
    wins = [r for r in closed if (r["pnl_pct"] or 0) > 0]
    total = sum(r["pnl_pct"] or 0 for r in closed)
    return {"watching": sum(r["status"] == "WATCHING" for r in rows),
            "open": sum(r["status"] == "OPEN" for r in rows),
            "waiting": sum(r["status"] == "WAITING" for r in rows),
            "closed": len(closed), "wins": len(wins), "losses": len(closed) - len(wins),
            "win_rate_pct": round(100 * len(wins) / len(closed), 1) if closed else None,
            "total_pnl_pct": round(total, 2),
            "avg_pnl_pct": round(total / len(closed), 2) if closed else None,
            "not_bought": sum(r["status"] in NOT_BOUGHT for r in rows)}


def by_strategy(rows: list[dict]) -> dict[str, dict]:
    """The same summary for each strategy, in the order they first appear."""
    return {s: summary([r for r in rows if r["strategy"] == s])
            for s in dict.fromkeys(r["strategy"] for r in rows)}


def save(rows: list[dict], cfg: dict) -> dict[str, Path]:
    s = settings(cfg)
    base = Path(s["path"])
    base.parent.mkdir(parents=True, exist_ok=True)
    paths = {k: base.with_name(f"{base.name}.{k}") for k in ("csv", "json", "html")}
    pd.DataFrame(rows, columns=COLS).to_csv(paths["csv"], index=False)
    payload = {"updated": datetime.now().isoformat(timespec="seconds"),
               "rules": {"target_pct": s["target_pct"], "stoploss_pct": s["stoploss_pct"],
                         "wait_sessions": s["wait_sessions"]},
               "summary": summary(rows), "by_strategy": by_strategy(rows), "trades": rows}
    paths["json"].write_text(json.dumps(payload, indent=2, default=str) + "\n")
    paths["html"].write_text(render_html(rows, s))
    return paths


# ---------------------------------------------------------------- Telegram text

def exit_message(r: dict, rows: list[dict]) -> str:
    e = html.escape
    win = r["status"] == "TARGET_HIT"
    head = (f"✅ <b>Trade profitable: {e(r['symbol'])}</b>" if win
            else f"🛑 <b>Stoploss hit: {e(r['symbol'])}</b>")
    why = "target +{:g}% reached".format(round((r["target"] / r["entry_price"] - 1) * 100, 1)) if win \
        else "stoploss −{:g}% reached".format(round((1 - r["stoploss"] / r["entry_price"]) * 100, 1))
    sm = summary([x for x in rows if x["strategy"] == r["strategy"]])
    word = "Profit" if r["pnl_pct"] > 0 else "Loss"
    return "\n".join([
        head,
        f"{e(r.get('company') or '')} · paper trade, {e(r['strategy'])} entry",
        f"Bought {r['entry_price']:.2f} on {r['entry_date']} → sold {r['exit_price']:.2f} "
        f"on {r['exit_date']} ({why})",
        f"<b>{word}: {r['pnl_pct']:+.2f}%</b> in {r['days_held']} sessions",
        "",
        f"📒 {e(r['strategy'].capitalize())} trades closed: {sm['closed']} · {sm['wins']} won / {sm['losses']} lost · "
        f"total <b>{sm['total_pnl_pct']:+.2f}%</b> · avg {sm['avg_pnl_pct']:+.2f}% per trade",
        f"Still open: {sm['open']} · waiting: {sm['waiting'] + sm['watching']}",
    ])


def summary_lines(rows: list[dict], max_rows: int = 12) -> list[str]:
    """Short block for the daily scan message."""
    e = html.escape
    act = [r for r in rows if r["status"] in ACTIVE]
    if not act:
        return []
    out = ["\n📌 <b>Paper trades</b>"]
    act.sort(key=lambda r: ("OPEN", "WAITING", "WATCHING").index(r["status"]))
    for r in act[:max_rows]:
        if r["status"] == "OPEN":
            pct = r.get("current_pct") or 0
            now = f" · now {r['last_close']:.2f} ({pct:+.2f}%)" if r.get("last_close") is not None else ""
            out.append(f"   {'🟢' if pct >= 0 else '🔴'} {e(r['symbol'])} ({e(r['strategy'])}) bought {r['entry_price']:.2f}"
                       f"{now} · T {r['target']:.2f} / SL {r['stoploss']:.2f}")
        elif r["status"] == "WATCHING":
            out.append(f"   👀 {e(r['symbol'])} waiting for a retest of {r['level']:.2f}")
        else:
            out.append(f"   ⏳ {e(r['symbol'])} {'retest held' if r['strategy'] == 'retest' else 'waiting'}: buy above {r['buy_above']:.2f}")
    if len(act) > max_rows:
        out.append(f"   …and {len(act) - max_rows} more")
    for name, sm in by_strategy(rows).items():
        if sm["closed"]:
            out.append(f"   {e(name.capitalize())} closed: {sm['closed']} · win {sm['win_rate_pct']}% · total {sm['total_pnl_pct']:+.2f}%")
    return out


# ---------------------------------------------------------------- HTML

STATUS_LABEL = {"WATCHING": ("Waiting for retest", "wait"), "BREAKOUT_FAILED": ("Breakout failed first", "muted"),
                "WAITING": ("Waiting to buy", "wait"), "OPEN": ("Bought · open", "open"),
                "TARGET_HIT": ("Target hit", "win"), "STOPLOSS_HIT": ("Stoploss hit", "loss"),
                "NOT_TRIGGERED": ("Not triggered", "muted"), "SKIPPED_GAP": ("Skipped (gap up)", "muted")}


def _f(v, nd=2, sign=False):
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "–"
    return f"{v:+,.{nd}f}" if sign else f"{v:,.{nd}f}"


def _pill(status):
    label, cls = STATUS_LABEL.get(status, (status, "muted"))
    return f'<span class="pill {cls}">{html.escape(label)}</span>'


def _pct_cell(v):
    if v is None:
        return "<td class=\"num\">–</td>"
    cls = "up" if v > 0 else "down" if v < 0 else ""
    return f'<td class="num {cls}">{_f(v, sign=True)}%</td>'


def _progress(r):
    """Where the last close sits between stoploss (0%) and target (100%)."""
    if r["status"] != "OPEN" or r.get("last_close") is None:
        return ""
    span = r["target"] - r["stoploss"]
    pos = max(0.0, min(1.0, (r["last_close"] - r["stoploss"]) / span)) * 100
    entry = (r["entry_price"] - r["stoploss"]) / span * 100
    return (f'<div class="bar"><div class="entry" style="left:{entry:.1f}%"></div>'
            f'<div class="dot" style="left:{pos:.1f}%"></div></div>'
            f'<div class="barlbl"><span>SL {_f(r["stoploss"])}</span><span>T {_f(r["target"])}</span></div>')


def render_html(rows: list[dict], s: dict) -> str:
    e = html.escape
    sm = summary(rows)
    open_rows = [r for r in rows if r["status"] == "OPEN"]
    wait_rows = [r for r in rows if r["status"] == "WAITING"]
    watch_rows = [r for r in rows if r["status"] == "WATCHING"]
    done = sorted([r for r in rows if r["status"] not in ACTIVE],
                  key=lambda r: (r.get("exit_date") or ""), reverse=True)

    def card(label, value, cls=""):
        return f'<div class="card"><div class="lbl">{label}</div><div class="val {cls}">{value}</div></div>'

    tot = sm["total_pnl_pct"]
    cards = "".join([
        card("Open trades", sm["open"]),
        card("Waiting to buy", sm["waiting"] + sm["watching"]),
        card("Closed", sm["closed"]),
        card("Win rate", f"{sm['win_rate_pct']}%" if sm["win_rate_pct"] is not None else "–"),
        card("Total P&amp;L (sum)", f"{tot:+.2f}%" if sm["closed"] else "–",
             "up" if tot > 0 else "down" if tot < 0 else ""),
        card("Avg per trade", f"{sm['avg_pnl_pct']:+.2f}%" if sm["avg_pnl_pct"] is not None else "–",
             "up" if (sm["avg_pnl_pct"] or 0) > 0 else "down" if (sm["avg_pnl_pct"] or 0) < 0 else ""),
    ])

    def name(r):
        return (f'<div class="sym">{e(r["symbol"])}</div>'
                f'<div class="co">{e(r.get("company") or "")} · {e(r["strategy"])}</div>')

    open_html = "".join(
        f"<tr><td>{name(r)}</td><td>{e(r['entry_date'] or '')}</td><td class='num'>{_f(r['entry_price'])}</td>"
        f"<td class='num'>{_f(r['last_close'])}</td>{_pct_cell(r.get('current_pct'))}"
        f"<td class='num'>{_f(r['target'])}</td><td class='num'>{_f(r['stoploss'])}</td>"
        f"<td class='prog'>{_progress(r)}</td><td class='num'>{r.get('days_held') or 0}</td></tr>"
        for r in open_rows) or '<tr><td colspan="9" class="empty">No open trades</td></tr>'

    wait_html = "".join(
        f"<tr><td>{name(r)}</td><td>{e(r['recommended_on'])}</td><td class='num'>{_f(r['buy_above'])}</td>"
        f"<td class='num'>{_f(r['skip_above'])}</td><td class='num'>{_f(r.get('last_close'))}</td>"
        f"<td class='num'>{'next session only' if r['strategy'] == 'retest' else str(r.get('sessions_waited') or 0) + ' / ' + str(s['wait_sessions'])}</td></tr>"
        for r in wait_rows) or '<tr><td colspan="6" class="empty">Nothing waiting</td></tr>'

    done_html = "".join(
        f"<tr><td>{name(r)}</td><td>{_pill(r['status'])}</td><td>{e(r['recommended_on'])}</td>"
        f"<td>{e(r.get('entry_date') or '–')}</td><td class='num'>{_f(r.get('entry_price'))}</td>"
        f"<td>{e(r.get('exit_date') or '–')}</td><td class='num'>{_f(r.get('exit_price'))}</td>"
        f"{_pct_cell(r.get('pnl_pct'))}<td class='num'>{r.get('days_held') if r.get('days_held') is not None else '–'}</td></tr>"
        for r in done) or '<tr><td colspan="9" class="empty">No closed trades yet</td></tr>'

    watch_html = "".join(
        f"<tr><td>{name(r)}</td><td>{e(r['recommended_on'])}</td><td class='num'>{_f(r['level'])}</td>"
        f"<td class='num'>{_f(r.get('last_close'))}</td><td>{'Yes' if r['retested'] else 'Not yet'}</td>"
        f"<td class='num'>{r.get('sessions_waited') or 0}</td></tr>"
        for r in watch_rows) or '<tr><td colspan="6" class="empty">Nothing on watch</td></tr>'
    strat_html = "".join(
        f"<tr><td class='sym'>{e(k.capitalize())}</td><td class='num'>{v['watching'] + v['waiting']}</td>"
        f"<td class='num'>{v['open']}</td><td class='num'>{v['closed']}</td><td class='num'>{v['wins']}</td>"
        f"<td class='num'>{v['not_bought']}</td>{_pct_cell(v['avg_pnl_pct'])}"
        f"{_pct_cell(v['total_pnl_pct'] if v['closed'] else None)}</tr>"
        for k, v in by_strategy(rows).items()) or '<tr><td colspan="8" class="empty">No paper trades yet</td></tr>'

    title = e(s.get("title") or "Swing trades tracker")
    source = "picked by the scan" if s.get("title") else "recommended on Telegram"
    updated = datetime.now().strftime("%d %b %Y, %H:%M")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
:root{{--bg:#f6f7f9;--panel:#fff;--ink:#1b1f24;--mute:#6b7280;--line:#e5e7eb;--up:#0f8a4b;--down:#c2352b;
--wait:#b7791f;--open:#2563eb;--chip:#f1f3f6}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0f1115;--panel:#171a21;--ink:#e7e9ee;--mute:#9aa1ad;--line:#262b35;
--up:#34c47c;--down:#f0675c;--wait:#e0a943;--open:#6b9cff;--chip:#20242d}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);
font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif}}
.wrap{{max-width:1100px;margin:0 auto;padding:28px 18px 60px}}
h1{{font-size:22px;margin:0 0 4px}}.sub{{color:var(--mute);margin-bottom:22px}}
.rules{{display:flex;gap:8px;flex-wrap:wrap;margin:10px 0 22px}}
.rules span{{background:var(--chip);border:1px solid var(--line);border-radius:999px;padding:3px 10px;font-size:12.5px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:28px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}}
.lbl{{color:var(--mute);font-size:12px;text-transform:uppercase;letter-spacing:.04em}}
.val{{font-size:24px;font-weight:650;margin-top:4px;font-variant-numeric:tabular-nums}}
h2{{font-size:16px;margin:28px 0 10px}}
.tbl{{background:var(--panel);border:1px solid var(--line);border-radius:12px;overflow-x:auto}}
table{{width:100%;border-collapse:collapse;min-width:640px}}
th,td{{padding:10px 12px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}}
th{{font-size:12px;color:var(--mute);font-weight:600;text-transform:uppercase;letter-spacing:.03em;background:var(--chip)}}
tr:last-child td{{border-bottom:none}}
.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}
.up{{color:var(--up)}}.down{{color:var(--down)}}
.sym{{font-weight:650}}.co{{color:var(--mute);font-size:12px}}
.empty{{color:var(--mute);text-align:center;padding:22px}}
.pill{{display:inline-block;border-radius:999px;padding:2px 9px;font-size:12px;font-weight:600;white-space:nowrap}}
.pill.win{{background:color-mix(in srgb,var(--up) 15%,transparent);color:var(--up)}}
.pill.loss{{background:color-mix(in srgb,var(--down) 15%,transparent);color:var(--down)}}
.pill.wait{{background:color-mix(in srgb,var(--wait) 15%,transparent);color:var(--wait)}}
.pill.open{{background:color-mix(in srgb,var(--open) 15%,transparent);color:var(--open)}}
.pill.muted{{background:var(--chip);color:var(--mute)}}
.prog{{min-width:150px}}
.bar{{position:relative;height:6px;border-radius:3px;background:linear-gradient(90deg,var(--down),var(--line) 35%,var(--line) 65%,var(--up))}}
.bar .dot{{position:absolute;top:50%;width:12px;height:12px;border-radius:50%;background:var(--ink);
border:2px solid var(--panel);transform:translate(-50%,-50%)}}
.bar .entry{{position:absolute;top:-3px;width:2px;height:12px;background:var(--mute)}}
.barlbl{{display:flex;justify-content:space-between;font-size:11px;color:var(--mute);margin-top:4px}}
.foot{{color:var(--mute);font-size:12px;margin-top:26px}}
</style></head><body><div class="wrap">
<h1>{title}</h1>
<div class="sub">Paper trades: every stock {source}, tracked from buy to exit · updated {updated}</div>
<div class="rules"><span>Breakout: buy the breakout</span><span>Retest: wait for the breakout level to hold</span><span>Target +{s['target_pct']:g}%</span>
<span>Stoploss −{s['stoploss_pct']:g}%</span><span>Breakout cancelled if not bought in {s['wait_sessions']} sessions</span></div>
<div class="cards">{cards}</div>
<h2>Which strategy is working</h2>
<div class="tbl"><table><thead><tr><th>Strategy</th><th class="num">Waiting</th><th class="num">Open</th><th class="num">Closed</th>
<th class="num">Won</th><th class="num">Not bought</th><th class="num">Avg per trade</th><th class="num">Total P&amp;L</th></tr></thead>
<tbody>{strat_html}</tbody></table></div>
<h2>Open trades</h2>
<div class="tbl"><table><thead><tr><th>Stock</th><th>Bought on</th><th class="num">Entry</th><th class="num">Last close</th>
<th class="num">Change</th><th class="num">Target</th><th class="num">Stoploss</th><th>Stoploss → target</th><th class="num">Sessions</th></tr></thead>
<tbody>{open_html}</tbody></table></div>
<h2>Waiting to buy</h2>
<div class="tbl"><table><thead><tr><th>Stock</th><th>Recommended</th><th class="num">Buy above</th><th class="num">Skip if opens above</th>
<th class="num">Last close</th><th class="num">Sessions waited</th></tr></thead><tbody>{wait_html}</tbody></table></div>
<h2>Waiting for a retest</h2>
<div class="tbl"><table><thead><tr><th>Stock</th><th>Recommended</th><th class="num">Breakout level</th><th class="num">Last close</th>
<th>Retested</th><th class="num">Sessions waited</th></tr></thead><tbody>{watch_html}</tbody></table></div>
<h2>Closed &amp; cancelled</h2>
<div class="tbl"><table><thead><tr><th>Stock</th><th>Result</th><th>Recommended</th><th>Bought</th><th class="num">Entry</th>
<th>Exited</th><th class="num">Exit</th><th class="num">P&amp;L</th><th class="num">Sessions</th></tr></thead><tbody>{done_html}</tbody></table></div>
<div class="foot">Prices are daily (open/high/low/close). If a stock opens beyond the target or stoploss the exit is at the open;
if one day touches both, the stoploss is counted first. Prices are paper fills before brokerage and taxes. Total P&amp;L is the simple sum of each closed trade's %.</div>
</div></body></html>
"""
