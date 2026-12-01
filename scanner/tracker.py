"""Trade tracker: every stock sent on Telegram becomes a BUY that is followed until it exits.

Rules (config.yaml -> tracker):
  * Entry: the buy-stop from the scan. The trade fills on the first session whose high reaches
    `buy_above` (at the open if it gaps above it). If it opens above `skip_above` the trade is
    skipped, and if it never fills within `wait_sessions` sessions it is marked NOT_TRIGGERED.
  * Once bought: target = entry + target_pct %, stoploss = entry - stoploss_pct %.
    Checked from the session after entry. A gap through either level exits at the open; if one
    bar touches both, the stoploss is assumed to have hit first (conservative).
  * A stock that already has a WAITING or OPEN trade is not added again.

Everything lives in one set of files: <path>.csv, <path>.json and <path>.html.
"""
import html
import json
import logging
import math
from datetime import datetime
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

COLS = ["id", "action", "symbol", "company", "industry", "setup", "recommended_on", "buy_above",
        "skip_above", "status", "sessions_waited", "entry_date", "entry_price", "target",
        "stoploss", "last_date", "last_close", "current_pct", "exit_date", "exit_price",
        "result", "pnl_pct", "days_held", "alerted"]
ACTIVE = ("WAITING", "OPEN")
CLOSED = ("TARGET_HIT", "STOPLOSS_HIT")
DEFAULTS = {"enabled": True, "target_pct": 15.0, "stoploss_pct": 5.0, "wait_sessions": 5,
            "path": "reports/trades"}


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
        r["sessions_waited"] = int(r.get("sessions_waited") or 0)
    return rows


def add_picks(rows: list[dict], picks: list[dict], session: str) -> list[dict]:
    """Add today's Telegram picks as BUY rows (skipping stocks already being tracked)."""
    active = {r["symbol"] for r in rows if r["status"] in ACTIVE}
    next_id = max([int(r["id"]) for r in rows] or [0]) + 1
    for p in picks:
        if p["symbol"] in active:
            log.info("tracker: %s already tracked, not added again", p["symbol"])
            continue
        rows.append({k: None for k in COLS} | {
            "id": next_id, "action": "BUY", "symbol": p["symbol"], "company": p.get("company"),
            "industry": p.get("industry"), "setup": p.get("setup"), "recommended_on": session,
            "buy_above": round(float(p["trigger"]), 2),
            "skip_above": round(float(p.get("max_entry") or p["trigger"]), 2),
            "status": "WAITING", "sessions_waited": 0, "alerted": False})
        active.add(p["symbol"])
        next_id += 1
    return rows


def _open_trade(r: dict, price: float, day: str, s: dict) -> None:
    r.update(status="OPEN", entry_date=day, entry_price=round(price, 2),
             target=round(price * (1 + s["target_pct"] / 100), 2),
             stoploss=round(price * (1 - s["stoploss_pct"] / 100), 2))


def _close_trade(r: dict, price: float, day: str, status: str, held: int) -> None:
    pnl = (price / r["entry_price"] - 1) * 100
    r.update(status=status, exit_date=day, exit_price=round(price, 2), pnl_pct=round(pnl, 2),
             result="PROFIT" if pnl > 0 else "LOSS", days_held=held, current_pct=round(pnl, 2),
             alerted=False)


def update(rows: list[dict], prices: dict, cfg: dict, cutoff=None) -> list[dict]:
    """Walk each active trade forward over sessions it hasn't seen yet.

    prices: {symbol: DataFrame with open/high/low/close columns, DatetimeIndex}.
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
        seen = pd.Timestamp(r.get("last_date") or r["recommended_on"])
        bars = f[f.index > seen]
        if cut is not None:
            bars = bars[bars.index <= cut]
        for ts, b in bars.iterrows():
            day = pd.Timestamp(ts).date().isoformat()
            o, h, l, c = (float(b[k]) for k in ("open", "high", "low", "close"))
            if any(math.isnan(x) for x in (o, h, l, c)):
                continue
            if r["status"] == "WAITING":
                r["sessions_waited"] = int(r.get("sessions_waited") or 0) + 1
                if o > r["skip_above"]:
                    r.update(status="SKIPPED_GAP", exit_date=day, result="SKIPPED")
                elif h >= r["buy_above"]:
                    _open_trade(r, max(o, r["buy_above"]), day, s)
                    r["days_held"] = 0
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
    return {"open": sum(r["status"] == "OPEN" for r in rows),
            "waiting": sum(r["status"] == "WAITING" for r in rows),
            "closed": len(closed), "wins": len(wins), "losses": len(closed) - len(wins),
            "win_rate_pct": round(100 * len(wins) / len(closed), 1) if closed else None,
            "total_pnl_pct": round(total, 2),
            "avg_pnl_pct": round(total / len(closed), 2) if closed else None,
            "not_bought": sum(r["status"] in ("NOT_TRIGGERED", "SKIPPED_GAP") for r in rows)}


def save(rows: list[dict], cfg: dict) -> dict[str, Path]:
    s = settings(cfg)
    base = Path(s["path"])
    base.parent.mkdir(parents=True, exist_ok=True)
    paths = {k: base.with_name(f"{base.name}.{k}") for k in ("csv", "json", "html")}
    pd.DataFrame(rows, columns=COLS).to_csv(paths["csv"], index=False)
    payload = {"updated": datetime.now().isoformat(timespec="seconds"),
               "rules": {"target_pct": s["target_pct"], "stoploss_pct": s["stoploss_pct"],
                         "wait_sessions": s["wait_sessions"]},
               "summary": summary(rows), "trades": rows}
    paths["json"].write_text(json.dumps(payload, indent=2, default=str) + "\n")
    paths["html"].write_text(render_html(rows, s))
    return paths


# ---------------------------------------------------------------- Telegram text

def exit_message(r: dict, rows: list[dict]) -> str:
    e = html.escape
    win = r["status"] == "TARGET_HIT"
    head = (f"✅ <b>Trade profitable: {e(r['symbol'])}</b>" if win
            else f"🛑 <b>Stoploss hit: {e(r['symbol'])}</b>")
    why = "target +{:g}% reached".format((r["target"] / r["entry_price"] - 1) * 100) if win \
        else "stoploss −{:g}% reached".format((1 - r["stoploss"] / r["entry_price"]) * 100)
    sm = summary(rows)
    word = "Profit" if r["pnl_pct"] > 0 else "Loss"
    return "\n".join([
        head,
        f"{e(r.get('company') or '')}",
        f"Bought {r['entry_price']:.2f} on {r['entry_date']} → sold {r['exit_price']:.2f} "
        f"on {r['exit_date']} ({why})",
        f"<b>{word}: {r['pnl_pct']:+.2f}%</b> in {r['days_held']} sessions",
        "",
        f"📒 All closed trades: {sm['closed']} · {sm['wins']} won / {sm['losses']} lost · "
        f"total <b>{sm['total_pnl_pct']:+.2f}%</b> · avg {sm['avg_pnl_pct']:+.2f}% per trade",
        f"Still open: {sm['open']} · waiting to trigger: {sm['waiting']}",
    ])


def summary_lines(rows: list[dict], max_rows: int = 8) -> list[str]:
    """Short block for the daily scan message."""
    e = html.escape
    act = [r for r in rows if r["status"] in ACTIVE]
    if not act:
        return []
    out = ["\n📌 <b>Tracked trades</b>"]
    for r in act[:max_rows]:
        if r["status"] == "OPEN":
            pct = r.get("current_pct") or 0
            now = f" · now {r['last_close']:.2f} ({pct:+.2f}%)" if r.get("last_close") is not None else ""
            out.append(f"   {'🟢' if pct >= 0 else '🔴'} {e(r['symbol'])} bought {r['entry_price']:.2f}"
                       f"{now} · T {r['target']:.2f} / SL {r['stoploss']:.2f}")
        else:
            out.append(f"   ⏳ {e(r['symbol'])} waiting: buy above {r['buy_above']:.2f}")
    if len(act) > max_rows:
        out.append(f"   …and {len(act) - max_rows} more")
    sm = summary(rows)
    if sm["closed"]:
        out.append(f"   Closed: {sm['closed']} · win {sm['win_rate_pct']}% · total {sm['total_pnl_pct']:+.2f}%")
    return out


# ---------------------------------------------------------------- HTML

STATUS_LABEL = {"WAITING": ("Waiting to buy", "wait"), "OPEN": ("Bought · open", "open"),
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
    done = sorted([r for r in rows if r["status"] not in ACTIVE],
                  key=lambda r: (r.get("exit_date") or ""), reverse=True)

    def card(label, value, cls=""):
        return f'<div class="card"><div class="lbl">{label}</div><div class="val {cls}">{value}</div></div>'

    tot = sm["total_pnl_pct"]
    cards = "".join([
        card("Open trades", sm["open"]),
        card("Waiting to buy", sm["waiting"]),
        card("Closed", sm["closed"]),
        card("Win rate", f"{sm['win_rate_pct']}%" if sm["win_rate_pct"] is not None else "–"),
        card("Total P&amp;L (sum)", f"{tot:+.2f}%" if sm["closed"] else "–",
             "up" if tot > 0 else "down" if tot < 0 else ""),
        card("Avg per trade", f"{sm['avg_pnl_pct']:+.2f}%" if sm["avg_pnl_pct"] is not None else "–",
             "up" if (sm["avg_pnl_pct"] or 0) > 0 else "down" if (sm["avg_pnl_pct"] or 0) < 0 else ""),
    ])

    def name(r):
        return (f'<div class="sym">{e(r["symbol"])}</div>'
                f'<div class="co">{e(r.get("company") or "")}</div>')

    open_html = "".join(
        f"<tr><td>{name(r)}</td><td>{e(r['entry_date'] or '')}</td><td class='num'>{_f(r['entry_price'])}</td>"
        f"<td class='num'>{_f(r['last_close'])}</td>{_pct_cell(r.get('current_pct'))}"
        f"<td class='num'>{_f(r['target'])}</td><td class='num'>{_f(r['stoploss'])}</td>"
        f"<td class='prog'>{_progress(r)}</td><td class='num'>{r.get('days_held') or 0}</td></tr>"
        for r in open_rows) or '<tr><td colspan="9" class="empty">No open trades</td></tr>'

    wait_html = "".join(
        f"<tr><td>{name(r)}</td><td>{e(r['recommended_on'])}</td><td class='num'>{_f(r['buy_above'])}</td>"
        f"<td class='num'>{_f(r['skip_above'])}</td><td class='num'>{_f(r.get('last_close'))}</td>"
        f"<td class='num'>{r.get('sessions_waited') or 0} / {s['wait_sessions']}</td></tr>"
        for r in wait_rows) or '<tr><td colspan="6" class="empty">Nothing waiting</td></tr>'

    done_html = "".join(
        f"<tr><td>{name(r)}</td><td>{_pill(r['status'])}</td><td>{e(r['recommended_on'])}</td>"
        f"<td>{e(r.get('entry_date') or '–')}</td><td class='num'>{_f(r.get('entry_price'))}</td>"
        f"<td>{e(r.get('exit_date') or '–')}</td><td class='num'>{_f(r.get('exit_price'))}</td>"
        f"{_pct_cell(r.get('pnl_pct'))}<td class='num'>{r.get('days_held') if r.get('days_held') is not None else '–'}</td></tr>"
        for r in done) or '<tr><td colspan="9" class="empty">No closed trades yet</td></tr>'

    updated = datetime.now().strftime("%d %b %Y, %H:%M")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Swing trades tracker</title>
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
<h1>Swing trades tracker</h1>
<div class="sub">Every stock recommended on Telegram, tracked from buy to exit · updated {updated}</div>
<div class="rules"><span>Action: BUY on buy-stop trigger</span><span>Target +{s['target_pct']:g}%</span>
<span>Stoploss −{s['stoploss_pct']:g}%</span><span>Cancel if not bought in {s['wait_sessions']} sessions</span></div>
<div class="cards">{cards}</div>
<h2>Open trades</h2>
<div class="tbl"><table><thead><tr><th>Stock</th><th>Bought on</th><th class="num">Entry</th><th class="num">Last close</th>
<th class="num">Change</th><th class="num">Target</th><th class="num">Stoploss</th><th>Stoploss → target</th><th class="num">Sessions</th></tr></thead>
<tbody>{open_html}</tbody></table></div>
<h2>Waiting to buy</h2>
<div class="tbl"><table><thead><tr><th>Stock</th><th>Recommended</th><th class="num">Buy above</th><th class="num">Skip if opens above</th>
<th class="num">Last close</th><th class="num">Sessions waited</th></tr></thead><tbody>{wait_html}</tbody></table></div>
<h2>Closed &amp; cancelled</h2>
<div class="tbl"><table><thead><tr><th>Stock</th><th>Result</th><th>Recommended</th><th>Bought</th><th class="num">Entry</th>
<th>Exited</th><th class="num">Exit</th><th class="num">P&amp;L</th><th class="num">Sessions</th></tr></thead><tbody>{done_html}</tbody></table></div>
<div class="foot">Prices are daily (open/high/low/close). If a stock opens beyond the target or stoploss the exit is at the open;
if one day touches both, the stoploss is counted first. Total P&amp;L is the simple sum of each closed trade's %.</div>
</div></body></html>
"""
