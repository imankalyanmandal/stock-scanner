"""Writes JSON (full detail), CSV (picks) and a readable HTML report."""
import html
import json
import math
from collections import Counter
from pathlib import Path

import pandas as pd

from .ownership import GOOD_FLAGS

SCREEN_COLS = ["symbol", "company", "industry", "close", "bo_day", "base_high", "vol_ratio", "sma200",
               "above_200dma_pct", "roe_pct", "roe_source", "roe_fetched", "roe_stale", "status",
               "excluded"]
CSV_COLS = ["symbol", "company", "industry", "setup", "score", "close", "trigger", "max_entry",
            "stop", "t1", "risk_per_share", "stop_atr", "room_r", "qty", "position_value",
            "risk_amount", "rs_rank", "setup_vol_ratio", "setup_close_loc", "below_high_pct",
            "rsi", "delivery_pct", "flags", "events", "exit_plan"]


def _fmt(v, nd=2):
    if v is None:
        return "–"
    if isinstance(v, float):
        if math.isnan(v):
            return "–"
        if math.isinf(v):
            return "∞"
        return f"{v:,.{nd}f}"
    return html.escape(str(v))


def _events(p):
    return ", ".join(f"{e['type']} {e['date']}" for e in p.get("events", []))


def write(result: dict, out_dir: str) -> dict[str, Path]:
    d = Path(out_dir)
    d.mkdir(parents=True, exist_ok=True)
    stem = f"scan_{result['session']}"
    paths = {"json": d / f"{stem}.json", "csv": d / f"{stem}.csv", "html": d / f"{stem}.html"}
    paths["json"].write_text(json.dumps(result, indent=2, default=str))
    rows = [{**{k: p.get(k) for k in CSV_COLS}, "flags": ";".join(p.get("flags", [])),
             "events": _events(p)} for p in result["picks"]]
    pd.DataFrame(rows, columns=CSV_COLS).to_csv(paths["csv"], index=False)
    paths["html"].write_text(_html(result))
    sc = result.get("screen")
    if sc and "passed" in sc:
        paths["screen"] = d / f"screen_{result['session']}.csv"
        rows = [{**p, "status": s} for s, key in (("passed", "passed"), ("roe_unknown", "roe_unknown"))
                for p in sc[key]]
        pd.DataFrame(rows, columns=SCREEN_COLS).to_csv(paths["screen"], index=False)
    return paths


def _indicator_line(p):
    if "macd_bull" not in p:
        return ""
    yes = lambda x: "yes" if x else "no"
    return (f"MACD bullish {yes(p['macd_bull'])} · Supertrend {'up' if p['supertrend_up'] else 'down'} · "
            f"ADX {_fmt(p.get('adx'), 0)} · BB squeeze before move {yes(p['bb_squeeze'])} · "
            f"RSI {_fmt(p.get('rsi'), 0)} · 20/50/200 DMA {_fmt(p['sma20'])} / {_fmt(p['sma50'])} / "
            f"{_fmt(p['sma200'])}")


def _setup_line(p):
    if p["setup"] == "breakout":
        return (f"Breakout day {p['bo_day']} over {_fmt(p['base_high'])} · base depth "
                f"{_fmt(p['base_depth_pct'], 1)}% · contraction {_fmt(p['contraction'])} · "
                f"breakout volume {_fmt(p['setup_vol_ratio'])}×")
    if p["setup"] == "pullback":
        return (f"Pullback {p['pb_bars']} bars from {_fmt(p['pb_high'])}, depth "
                f"{_fmt(p['pb_depth_atr'], 1)} ATR · 20 DMA touch {_fmt(p['touch_offset_atr'])} ATR · "
                f"pullback volume {_fmt(p['setup_vol_ratio'])}×")
    return ""


def _card(p, watch=False, cur="₹"):
    flags = " ".join(f"<span class='flag{' good' if f in GOOD_FLAGS else ''}'>{html.escape(f)}</span>"
                     for f in p["flags"])
    own, dl = p.get("ownership") or {}, p.get("deals") or {}
    who = "".join([
        f"<div class=m><b>Ownership ({html.escape(str(own.get('prev_quarter', '')))} → "
        f"{html.escape(str(own.get('quarter', '')))}): {html.escape(own['verdict'])}</b> · "
        f"{html.escape('; '.join(own.get('reasons', [])) or 'no big changes')}</div>"
        if own.get("verdict") not in (None, "none", "error") else "",
        f"<div class=m><b>Bulk/block deals: {html.escape(dl['verdict'])}</b> · net ₹{dl['net_cr']:,.1f} cr · "
        f"{html.escape('; '.join(dl.get('lines', [])))}</div>" if dl.get("deals") else ""])
    comps = " · ".join(f"{k} {v}" for k, v in p["components"].items())
    nw = p.get("news") or {}
    news = "".join(
        f"<li><a href='{html.escape(i.get('link', ''))}'>{html.escape(i['title'])}</a> "
        f"<span class=m>{html.escape(i.get('source', ''))} · {_fmt(i.get('age_hours'), 0)}h ago</span></li>"
        for i in nw.get("items", [])[:6])
    verdict = nw.get("verdict", "off")
    news_line = (f"<div class=m><b>News: {html.escape(verdict)}</b>"
                 + (f" ({html.escape(nw.get('method', ''))}) · {html.escape(nw.get('reason', ''))}"
                    if verdict not in ("off", "unchecked") else "")
                 + (f" · sources {html.escape(', '.join(f'{k} {v}' for k, v in nw.get('sources', {}).items()))}"
                    if nw.get("sources") else "") + "</div>")
    size = "" if watch else (
        f"<td>{p.get('qty', 0)}</td><td>{_fmt(p.get('position_value'), 0)}</td>"
        f"<td>{_fmt(p.get('risk_amount'), 0)}</td>")
    size_h = "" if watch else f"<th>Qty</th><th>Value {cur}</th><th>Risk {cur}</th>"
    return f"""
<div class=card>
  <div class=hd><b>{html.escape(p['symbol'])}</b> <span class=m>{html.escape(str(p['company']))} ·
  {html.escape(str(p['industry']))}</span><span class=score>{p['score']}</span></div>
  <div class=row><span class=tag>{p['setup']}</span> {flags}</div>
  <table><tr><th>Close</th><th>Buy-stop</th><th>Skip above</th><th>Stop</th><th>T1</th>
  <th>Risk/sh</th><th>Stop ATR</th><th>Room R</th>{size_h}<th>RS rank</th></tr>
  <tr><td>{_fmt(p['close'])}</td><td><b>{_fmt(p['trigger'])}</b></td><td>{_fmt(p['max_entry'])}</td>
  <td>{_fmt(p['stop'])}</td><td>{_fmt(p['t1'])}</td><td>{_fmt(p['risk_per_share'])}</td>
  <td>{_fmt(p['stop_atr'], 1)}</td><td>{_fmt(p['room_r'], 1)}</td>{size}<td>{_fmt(p['rs_rank'], 0)}</td></tr></table>
  <div class=m>{_setup_line(p)}</div>
  {who}
  <div class=m>{_indicator_line(p)}</div>
  {'' if watch else f"<div class=plan>{html.escape(p.get('exit_plan', ''))}</div>"}
  <div class=m>Score parts: {comps}</div>
  <div class=m>Events: {html.escape(_events(p)) or 'none in window'}</div>
  {f"<div class=m><b>Results:</b> {html.escape(p['results_line'])}"
   f"{' · next results ' + html.escape(p['next_results']) if p.get('next_results') else ''}</div>"
   if p.get('results_line') else ''}
  {news_line}
  {f'<ul class=news>{news}</ul>' if news else ''}
</div>"""


def _macro(gm):
    if not gm:
        return ""
    mv = " · ".join(f"{html.escape(k)} {v['chg1_pct']:+.2f}% (5d {v['chg5_pct']:+.1f}%)"
                    for k, v in (gm.get("moves") or {}).items())
    sec = "".join(f"<li>{html.escape(x['direction'])}: <b>{html.escape(x['sector'])}</b>, "
                  f"{html.escape(x.get('reason', ''))}</li>" for x in gm.get("sector_impacts", []))
    heads = "".join(f"<li>{html.escape(h)}</li>" for h in gm.get("top_headlines", []))
    return (f"<h2>Global risk: {html.escape(str(gm.get('risk', '?')).upper())}</h2>"
            f"<p>{html.escape(gm.get('summary', ''))} <span class=m>(via {html.escape(gm.get('method', ''))}; "
            f"rules said {html.escape(str(gm.get('rule_risk', '–')))}: "
            f"{html.escape(', '.join(gm.get('rule_reasons', [])) or 'nothing unusual')})</span></p>"
            f"<p class=m>{mv}</p>"
            + (f"<ul>{sec}</ul>" if sec else "")
            + (f"<details><summary>Top global headlines</summary><ul>{heads}</ul></details>" if heads else ""))


def _screen(sc):
    if not sc:
        return ""
    if "passed" not in sc:
        return f"<h2>Breakout screen</h2><p class=warn>Screen failed: {html.escape(sc.get('error', ''))}</p>"

    def row(p):
        roe = _fmt(p.get("roe_pct"), 1) + (" (old)" if p.get("roe_stale") else "")
        note = f" <span class=flag>excluded: {html.escape(p['excluded'])}</span>" if p.get("excluded") else ""
        return (f"<tr><td style='text-align:left'><b>{html.escape(p['symbol'])}</b>{note}</td>"
                f"<td>{_fmt(p['close'])}</td><td>{_fmt(p['vol_ratio'])}×</td>"
                f"<td>{_fmt(p['above_200dma_pct'], 1)}%</td><td>{roe}</td></tr>")
    head = "<tr><th>Stock</th><th>Close</th><th>Volume</th><th>Above 200 DMA</th><th>ROE %</th></tr>"
    rows = "".join(row(p) for p in sc["passed"] + sc["roe_unknown"])
    return (f"<h2>Breakout screen</h2><p>{sc['checked']} stocks checked · {sc['breakouts']} volume "
            f"breakouts · {sc['above_200dma']} above 200 DMA · <b>{len(sc['passed'])} with ROE &gt; "
            f"{sc['roe_min_pct']:g}%</b> · {len(sc['roe_unknown'])} ROE unknown</p>"
            + (f"<table>{head}{rows}</table>" if rows else "")
            + "<p class=m>Information only: separate from the swing picks and not in the journal. "
            "Stocks with unknown ROE (shown as –) did not pass.</p>")


def _vetoed(v):
    if not v:
        return ""
    rows = "".join(f"<li><b>{html.escape(x['symbol'])}</b>: {html.escape(x.get('headline') or '')} "
                   f"<span class=m>({html.escape(x.get('reason') or '')}; {html.escape(x.get('method') or '')})</span></li>"
                   for x in v)
    return f"<h2>Rejected on negative news</h2><ul>{rows}</ul>"


def _journal(j):
    if not j:
        return ""
    o = j.get("overall", {})
    if not o.get("trades"):
        counts = ", ".join(f"{k} {v}" for k, v in j.get("counts", {}).items()) or "no trades yet"
        return f"<h2>Live journal</h2><p class=m>No closed trades yet ({html.escape(counts)}).</p>"
    rows = "".join(
        f"<tr><td>{html.escape(k)}</td><td>{v['trades']}</td><td>{v['win_rate_pct']}%</td>"
        f"<td>{v['avg_win_r']}</td><td>{v['avg_loss_r']}</td><td>{v['expectancy_r']}</td>"
        f"<td>{v['total_r']}</td></tr>"
        for k, v in {"all": o, **j.get("by_setup", {})}.items() if v.get("trades"))
    opens = "".join(f"<li>{html.escape(t['symbol'])} (from {t['session']}): "
                    f"{_fmt(t.get('r_multiple'))}R open</li>" for t in j.get("open", []))
    v = j.get("news_vetoed", {})
    veto = (f"<p class=m>Trades vetoed on news, had they been taken: {v['trades']} closed, "
            f"expectancy {v['expectancy_r']}R (negative = the veto saved money).</p>"
            if v.get("trades") else "")
    return (veto + f"<h2>Live journal</h2><table><tr><th></th><th>Trades</th><th>Win</th><th>Avg win R</th>"
            f"<th>Avg loss R</th><th>Expectancy R</th><th>Total R</th></tr>{rows}</table>"
            f"{f'<ul>{opens}</ul>' if opens else ''}")


def _html(r: dict) -> str:
    reg = r["regime"]
    bench = "".join(
        f"<li><b>{html.escape(k)}</b>: {_fmt(v['close'])} · "
        f"{'above' if v['above_20'] else 'below'} 20 DMA · "
        f"{'above' if v['above_50'] else 'below'} 50 DMA</li>"
        for k, v in reg["benchmarks"].items())
    rej = Counter(reason.split(":")[0] if reason.startswith("excluded") else reason
                  for x in r.get("rejected", []) for reason in x["reasons"])
    rej_html = "".join(f"<li>{html.escape(k)}: {v}</li>" for k, v in rej.most_common(20))
    cards = "".join(_card(p, cur=r.get("currency", "₹")) for p in r["picks"])
    watch = "".join(_card(p, watch=True) for p in r.get("watchlist", []))
    note = f"<p class=warn>{html.escape(r['note'])}</p>" if r.get("note") else ""
    return f"""<!doctype html><html><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Scan {r['session']}</title><style>
:root{{--bg:#fafaf8;--fg:#1d1d1b;--m:#6b6b66;--card:#fff;--line:#e4e2dc;--acc:#1f6f50;--warn:#a3471c}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151514;--fg:#ecebe6;--m:#9a9a93;--card:#1f1f1d;--line:#33332f;--acc:#5fc29a;--warn:#e8925f}}}}
body{{background:var(--bg);color:var(--fg);font:14px/1.5 system-ui,sans-serif;padding:16px;max-width:1000px;margin:auto}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px;margin:12px 0;overflow-x:auto}}
.hd{{display:flex;gap:8px;align-items:baseline}} .score{{margin-left:auto;font-weight:700;color:var(--acc);font-size:18px}}
.m{{color:var(--m);font-size:12px}} .tag{{background:var(--acc);color:var(--bg);border-radius:4px;padding:1px 6px;font-size:12px}}
.flag{{border:1px solid var(--warn);color:var(--warn);border-radius:4px;padding:0 5px;font-size:11px}}
.flag.good{{border-color:var(--acc);color:var(--acc)}}
.plan{{margin:6px 0;padding:6px 8px;border-left:3px solid var(--acc);font-size:13px}}
table{{border-collapse:collapse;margin:8px 0;font-size:12px}} th,td{{padding:3px 8px;border-bottom:1px solid var(--line);text-align:right}}
.warn{{color:var(--warn);font-weight:600}} a{{color:var(--acc)}} .news{{margin:6px 0 0;padding-left:18px}}
</style></head><body>
<h1>Stock scan · session {r['session']}</h1>
{note}
<p><b>Market:</b> {reg['regime'].upper()} · breadth {reg['breadth_pct']}% above 50 DMA ·
{r.get("vix_label", "India VIX")} {_fmt(reg.get('vix'), 1)} · position size ×{reg['size_mult']}
· {len(r['picks'])} picks · {r.get('passed_gates', '–')} passed all gates of {r.get('evaluated', '–')} evaluated</p>
<ul>{bench}</ul>
{_macro(r.get('macro'))}
{cards or '<p>No trades today.</p>'}
{f'<h2>Watchlist (not tradeable today)</h2>{watch}' if watch else ''}
{_screen(r.get('screen'))}
{_vetoed(r.get('news_vetoed'))}
{_journal(r.get('journal'))}
<details><summary>Why stocks were rejected</summary><ul>{rej_html}</ul></details>
<p class=m>Screening output only, not investment advice. Levels are mechanical estimates.</p>
</body></html>"""
