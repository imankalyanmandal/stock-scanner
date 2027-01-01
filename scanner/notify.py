"""Telegram notifications.

Needs two environment variables (GitHub repo secrets in Actions):
  TELEGRAM_BOT_TOKEN  - from @BotFather
  TELEGRAM_CHAT_ID    - your chat id (see README)
If either is missing, notifications are skipped silently.
"""
import html
import logging
import os
from pathlib import Path

import requests

from .ownership import GOOD_FLAGS

log = logging.getLogger(__name__)
API = "https://api.telegram.org/bot{token}/{method}"
LAST: dict[str, str] = {}  # method -> "ok" / error text from the most recent calls
MAX_LEN = 4000  # Telegram limit is 4096 characters


def _creds() -> tuple[str, str] | None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    return (token, chat) if token and chat else None


def _call(method: str, data: dict, files: dict | None = None) -> bool:
    creds = _creds()
    if not creds:
        log.info("Telegram not configured; skipping %s", method)
        LAST[method] = "skipped: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set"
        return False
    token, chat = creds
    try:
        r = requests.post(API.format(token=token, method=method),
                          data={"chat_id": chat, **data}, files=files, timeout=30)
        if not r.ok:
            log.warning("Telegram %s failed: %s %s", method, r.status_code, r.text[:200])
        try:
            desc = r.json().get("description", "")
        except ValueError:
            desc = r.text[:200]
        LAST[method] = "ok" if r.ok else f"error {r.status_code}: {desc}"
        return r.ok
    except requests.RequestException as e:
        log.warning("Telegram %s error: %s", method, e)
        LAST[method] = f"error: {type(e).__name__}"
        return False


def format_summary(result: dict, max_picks: int = 5, report_url: str | None = None,
                   telegram_max: int = 10) -> str:
    e = html.escape
    reg = result["regime"]
    icon = {"strong": "🟢", "neutral": "🟡", "weak": "🔴"}.get(reg["regime"], "⚪")
    vix = f" · VIX {reg['vix']:.1f}" if reg.get("vix") is not None else ""
    lines = [f"📊 <b>Scan {e(result['session'])}</b>",
             f"{icon} Market: <b>{reg['regime'].upper()}</b> · breadth {reg['breadth_pct']}%{vix}"
             f" · size ×{reg.get('size_mult', 1)}"]
    for name, b in reg.get("benchmarks", {}).items():
        lines.append(f"   {e(name)}: {'↑' if b['above_20'] else '↓'}20DMA "
                     f"{'↑' if b['above_50'] else '↓'}50DMA")
    lines += macro_lines(result.get("macro"))
    if result.get("note"):
        lines.append(f"\n⚠️ {e(result['note'])}")

    picks = result["picks"]
    lines.append(f"\n<b>{len(picks)} picks</b> ({result.get('passed_gates', '–')} passed gates, "
                 f"{result.get('evaluated', '–')} scanned)")
    for i, p in enumerate(picks[:max_picks], 1):
        good = [f for f in p.get("flags", []) if f in GOOD_FLAGS]
        flags = [f for f in p.get("flags", []) if f != "blue_sky" and f not in GOOD_FLAGS]
        lines.append(
            f"\n{i}. <b>{e(p['symbol'])}</b> · {p['setup']} · score {p['score']} · RS {p.get('rs_rank', 0):.0f}\n"
            f"   Buy &gt; {p['trigger']:.2f} (skip &gt; {p['max_entry']:.2f})\n"
            f"   SL {p['stop']:.2f} | T1 {p['t1']:.2f} | Qty {p.get('qty', '–')}"
            + (f"\n   🟢 {e(', '.join(good))}" if good else "")
            + (f"\n   🚩 {e(', '.join(flags))}" if flags else ""))
        nw = p.get("news") or {}
        icon = {"positive": "🟢", "neutral": "⚪", "none": "⚪", "negative": "🔴"}.get(nw.get("verdict"), "")
        if nw.get("verdict") in ("positive", "neutral", "negative"):
            head = nw.get("key_headline") or (nw.get("items") or [{}])[0].get("title", "")
            lines.append(f"   📰 {icon} {nw['verdict']}" + (f": <i>{e(head[:110])}</i>" if head else ""))
        elif nw.get("verdict") == "none":
            lines.append("   📰 no news in the last 3 days")
        elif nw.get("verdict") == "unchecked":
            lines.append("   📰 news not checked")
        if p.get("results_line"):
            lines.append(f"   📊 {e(p['results_line'])}")
    if len(picks) > max_picks:
        lines.append(f"\n…and {len(picks) - max_picks} more in the full report")
    if not picks:
        watch = result.get("watchlist") or []
        lines.append("No trades today." + (
            " Watchlist: " + ", ".join(e(w["symbol"]) for w in watch) if watch else ""))
    for v in result.get("news_vetoed") or []:
        lines.append(f"🚫 <b>{e(v['symbol'])}</b> rejected on news: <i>{e((v.get('headline') or v.get('reason') or '')[:110])}</i>")
    lines += (result.get("tracker") or {}).get("lines") or []
    lines += screen_lines(result.get("screen"), telegram_max)
    lines += quality_lines(result.get("quality"))
    o = (result.get("journal") or {}).get("overall", {})
    if o.get("trades"):
        lines.append(f"\n📒 Journal: {o['trades']} closed · win {o['win_rate_pct']}% · "
                     f"avg win {o['avg_win_r']}R / loss {o['avg_loss_r']}R · "
                     f"expectancy {o['expectancy_r']}R")
    if report_url:
        lines.append(f'\n<a href="{e(report_url)}">Full report</a>')

    text = "\n".join(lines)
    return text if len(text) <= MAX_LEN else text[:MAX_LEN - 20] + "\n…(truncated)"


def quality_lines(rows: list[dict] | None, limit: int = 10) -> list[str]:
    """Company checks block, best first. Only there when the scan found several stocks."""
    if not rows:
        return []
    e = html.escape
    icon = {"yes": "✅", "no": "❌"}
    out = ["\n🧾 <b>Quality checks</b> (info only, latest quarter vs a year ago)"]
    for r in rows[:limit]:
        line = f"   <b>{e(r['symbol'])}</b> {e(r['score'])}"
        if r["checked"]:
            line += (f" · margin {icon.get(r['margin_ok'], '–')} · sales/expenses {icon.get(r['expenses_ok'], '–')}"
                     f" · sales {icon.get(r['sales_ok'], '–')} · sales/debt {icon.get(r['debt_ok'], '–')}"
                     + (" (debt free)" if r["debt_cr"] == 0 else ""))
        elif r["score"] == "n/a":
            line += " (financial company)"
        out.append(line)
    return out


def screen_lines(sc: dict | None, limit: int = 10) -> list[str]:
    """Breakout screen block: information only, separate from the picks."""
    if not sc:
        return []
    e = html.escape
    if "passed" not in sc:
        return [f"\n🔎 Breakout screen failed: {e(sc.get('error', '')[:150])}"]
    out = [f"\n🔎 <b>Breakout screen: {len(sc['passed'])} passed</b> (info only, not trade picks)",
           f"   {sc['breakouts']} volume breakouts · {sc['above_200dma']} above 200 DMA · "
           f"ROE &gt; {sc['roe_min_pct']:g}%"]
    for p in sc["passed"][:limit]:
        out.append(f"   <b>{e(p['symbol'])}</b> · vol {p['vol_ratio']:.1f}× · ROE {p['roe_pct']:.1f}%"
                   + (" (old)" if p.get("roe_stale") else "")
                   + (" 🚫 excluded" if p.get("excluded") else ""))
    if len(sc["passed"]) > limit:
        out.append(f"   …and {len(sc['passed']) - limit} more in the full report")
    if sc["roe_unknown"]:
        out.append("   ROE unknown: " + ", ".join(e(p["symbol"]) for p in sc["roe_unknown"][:limit]))
    return out


def macro_lines(gm: dict | None) -> list[str]:
    """Global risk block shared by the scan and pre-market messages."""
    if not gm:
        return []
    e = html.escape
    icon = {"low": "🟢", "elevated": "🟠", "high": "🔴"}.get(gm.get("risk"), "⚪")
    out = [f"🌍 Global: {icon} <b>{e(str(gm.get('risk', '?')).upper())}</b> ({e(gm.get('method', ''))})"
           + (f" · {e(gm['summary'][:160])}" if gm.get("summary") else "")]
    names = {"sp500": "S&P", "nasdaq": "Nasdaq", "brent": "Brent", "usdinr": "USD/INR",
             "nikkei": "Nikkei", "hangseng": "HSI"}
    mv = [f"{names[k]} {v['chg1_pct']:+.1f}%" for k, v in (gm.get("moves") or {}).items() if k in names]
    if mv:
        out.append("   " + " · ".join(mv))
    neg = [x["sector"] for x in gm.get("sector_impacts", []) if x["direction"] == "negative"]
    pos = [x["sector"] for x in gm.get("sector_impacts", []) if x["direction"] == "positive"]
    if neg:
        out.append(f"   Headwind: {e(', '.join(neg))}")
    if pos:
        out.append(f"   Tailwind: {e(', '.join(pos))}")
    return out


def send_scan(result: dict, cfg: dict, report_html: Path | None = None) -> dict:
    """Returns {method: "ok" | error} so the outcome can be saved with the report."""
    LAST.clear()
    tcfg = cfg.get("notify", {}).get("telegram", {})
    if not tcfg.get("enabled", True):
        return {"sendMessage": "skipped: notify.telegram.enabled is false"}
    text = format_summary(result, tcfg.get("max_picks", 5), os.getenv("REPORT_URL"),
                          cfg.get("screen", {}).get("telegram_max", 10))
    _call("sendMessage", {"text": text, "parse_mode": "HTML",
                          "disable_web_page_preview": "true"})
    if tcfg.get("send_report_file", True) and report_html and report_html.exists():
        with open(report_html, "rb") as fh:
            _call("sendDocument", {"caption": "Full report (open in browser)"},
                  files={"document": (report_html.name, fh, "text/html")})
    return dict(LAST)


def send_failure(error: str) -> None:
    run_url = os.getenv("RUN_URL", "")
    text = f"❌ <b>Stock scan failed</b>\n<code>{html.escape(error[:1500])}</code>"
    if run_url:
        text += f'\n<a href="{html.escape(run_url)}">View logs</a>'
    _call("sendMessage", {"text": text, "parse_mode": "HTML"})


def check(send_test: bool = False) -> dict:
    """Diagnose Telegram setup without revealing secrets: which vars exist and what the API says."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    out = {"token_set": bool(token), "chat_id_set": bool(chat),
           "token_looks_valid": bool(token) and ":" in token,
           "chat_id_looks_numeric": chat.lstrip("-").isdigit() if chat else False}
    if not token:
        return out
    try:
        r = requests.get(API.format(token=token, method="getMe"), timeout=20)
        j = r.json()
        out["getMe"] = "ok @" + j["result"].get("username", "?") if j.get("ok") \
            else f"error {r.status_code}: {j.get('description')}"
        if chat and not send_test:
            r = requests.post(API.format(token=token, method="getChat"), data={"chat_id": chat}, timeout=20)
            j = r.json()
            out["getChat"] = "ok" if j.get("ok") else f"error {r.status_code}: {j.get('description')}"
        elif chat:
            r = requests.post(API.format(token=token, method="sendMessage"),
                              data={"chat_id": chat, "text": "✅ Stock scanner: Telegram test message"},
                              timeout=20)
            j = r.json()
            out["sendMessage"] = "ok" if j.get("ok") else f"error {r.status_code}: {j.get('description')}"
    except (requests.RequestException, ValueError) as e:
        out["error"] = type(e).__name__
    return out


if __name__ == "__main__":
    import json
    import sys
    res = check(send_test="--send-test" in sys.argv)
    text = json.dumps(res, indent=2)
    print(text)
    target = [a for a in sys.argv[1:] if not a.startswith("--")]
    if target:
        Path(target[0]).parent.mkdir(parents=True, exist_ok=True)
        Path(target[0]).write_text(text + "\n")
