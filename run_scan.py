"""Run one scan now.  Usage: python run_scan.py [--config config.yaml] [--no-news] [--limit N] [--no-notify] [--force]"""
import argparse
import json
import logging
from datetime import datetime
import traceback
from pathlib import Path

from scanner import journal as J
from scanner import notify
from scanner import tracker as T
from scanner.config import load_config
from scanner.pipeline import run


def setup_logging(log_dir: str) -> None:
    Path(log_dir).mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(), logging.FileHandler(Path(log_dir) / "scanner.log")],
    )


def send_exit_alerts(cfg: dict) -> str:
    """One Telegram message per tracked trade that hit its target or stoploss."""
    tcfg = T.settings(cfg)
    if not tcfg["enabled"]:
        return "skipped: tracker disabled"
    rows = T.load(tcfg["path"])
    todo = [r for r in rows if r["status"] in T.CLOSED and not r["alerted"]]
    sent = 0
    for r in todo:
        if notify._call("sendMessage", {"parse_mode": "HTML", "text": T.exit_message(r, rows)}):
            r["alerted"] = True
            sent += 1
    if todo:
        T.save(rows, cfg)
    return f"{sent}/{len(todo)} sent"


def delete_daily_reports(out_dir: str, keep: str | None = None) -> list[Path]:
    """Remove the per-day scan_<date>.{html,csv,json} files once they have gone out on Telegram.

    keep: a session date whose files stay (used when this run's Telegram send failed).
    """
    removed = []
    for p in Path(out_dir).glob("scan_*"):
        if p.suffix in (".html", ".csv", ".json") and not (keep and p.stem == f"scan_{keep}"):
            p.unlink()
            removed.append(p)
    return removed


def scan_and_notify(cfg: dict, with_news: bool = True, limit: int | None = None,
                    send: bool = True, force: bool = False) -> dict:
    # a market with Telegram switched off (config_us.yaml) never sends anything, not even exit alerts
    send = send and cfg.get("notify", {}).get("telegram", {}).get("enabled", True)
    try:
        res = run(cfg, with_news=with_news, limit=limit, force=force)
    except Exception as e:
        if send:
            notify.send_failure(f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=3)}")
        raise
    st = res.get("stale")
    state_path = cfg["journal"]["state_path"]
    if st and res.get("duplicate"):
        # nothing new to scan: the data source hasn't published the expected session yet
        if not send:
            status = {"sendMessage": "skipped: notifications off"}
        elif J.read_state(state_path).get("stale_warned_for") == st["expected"]:
            status = {"sendMessage": f"skipped: data still behind ({st['session']} < "
                                     f"{st['expected']}), already warned"}
        else:
            notify.LAST.clear()
            notify._call("sendMessage", {"parse_mode": "HTML", "text": (
                "⚠️ <b>No scan yet:</b> price data is behind.\n"
                f"Latest session in the data: {st['session']}. Expected: {st['expected']} "
                "(a trading day).\nThe next scheduled run will try again.")})
            status = {"sendMessage": "stale-data warning: " + notify.LAST.get("sendMessage", "?")}
            J.write_state(state_path, stale_warned_for=st["expected"])
    elif res.get("duplicate"):
        logging.getLogger("run_scan").info("Session %s already scanned; no alert sent "
                                           "(use --force to resend)", res["session"])
        status = {"sendMessage": "skipped: session already alerted (run with --force to resend)"}
    elif not send:
        status = {"sendMessage": "skipped: notifications off"}
    else:
        html_path = Path(cfg["output"]["dir"]) / f"scan_{res['session']}.html"
        status = notify.send_scan(res, cfg, html_path)
    if send:
        status["exit_alerts"] = send_exit_alerts(cfg)
        if cfg["output"].get("delete_daily_reports", True):
            failed = str(status.get("sendMessage", "")).startswith("error")
            removed = delete_daily_reports(cfg["output"]["dir"],
                                           keep=res["session"] if failed else None)
            status["deleted_daily_files"] = len(removed)
    res["notify"] = status
    out = Path(cfg["output"]["dir"]) / "last_notify.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"session": res["session"], "at": datetime.now().isoformat(timespec="seconds"),
                               **status}, indent=2) + "\n")
    return res


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    ap.add_argument("--no-news", action="store_true")
    ap.add_argument("--no-notify", action="store_true", help="don't send Telegram messages")
    ap.add_argument("--limit", type=int, help="scan only the first N stocks (debugging)")
    ap.add_argument("--force", action="store_true",
                    help="alert even if this session was already scanned")
    args = ap.parse_args()
    cfg = load_config(args.config)
    setup_logging(cfg["output"]["log_dir"])
    res = scan_and_notify(cfg, with_news=not args.no_news, limit=args.limit,
                          send=not args.no_notify, force=args.force)
    print(f"\nSession {res['session']} | regime {res['regime']['regime']} | "
          f"{len(res['picks'])} picks")
    for p in res["picks"]:
        print(f"  {p['symbol']:<12} {p['setup']:<9} score {p['score']:>5}  RS {p['rs_rank']:>3.0f}  "
              f"buy>{p['trigger']:.2f} SL {p['stop']:.2f} T1 {p['t1']:.2f} qty {p['qty']}  "
              f"{' '.join(p['flags'])}")
    o = res["journal"]["overall"]
    if o.get("trades"):
        print(f"Journal: {o['trades']} closed, win {o['win_rate_pct']}%, "
              f"expectancy {o['expectancy_r']}R")
    tr = res.get("tracker")
    if tr:
        t = tr["summary"]
        print(f"Tracker: {t['open']} open, {t['waiting']} waiting, {t['closed']} closed, "
              f"total {t['total_pnl_pct']:+.2f}%  ->  {T.settings(cfg)['path']}.{{csv,json,html}}")

    d7 = res.get("double7")
    if d7:
        t = d7["summary"]
        print(f"Double 7s: {t['open']} open, {t['to_buy']} to buy, {t['to_sell']} to sell at the next open, "
              f"{t['closed']} closed, win {t['win_rate_pct']}%  ->  {d7['path']}.{{csv,json,html}}")


if __name__ == "__main__":
    main()
