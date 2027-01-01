"""Extra company checks when one scan finds several stocks. Information only: never adds or removes a pick.

Latest quarter against the same quarter last year, from the companies' NSE filings:
  margin    operating margin the same or higher (a dip up to `margin_tolerance_pp` still counts as the same)
  expenses  sales / total expenses (interest and depreciation included) higher
  sales     sales higher
  debt      sales / debt higher, or (almost) no debt. Debt is in the half-year and year-end filings only, so after a
            June or December quarter the latest balance sheet is compared with the one a year before it
Financial companies are marked "not applicable": these ratios don't describe lenders and insurers.
"""
import csv
import logging
from pathlib import Path

log = logging.getLogger(__name__)
COLUMNS = ["session", "symbol", "company", "industry", "found_by", "score", "passed", "checked", "quarter",
           "margin_pct", "margin_year_ago_pct", "margin_ok", "sales_to_expenses", "sales_to_expenses_year_ago",
           "expenses_ok", "sales_growth_pct", "sales_ok",
           "sales_to_debt", "sales_to_debt_year_ago", "debt_cr", "debt_year_ago_cr", "debt_date", "debt_ok", "note"]


def debt_check(s: dict, small_pct: float) -> tuple[dict, bool | None]:
    """(values to show, passed). None when a figure needed for the answer is missing."""
    d, d0, r, r0 = (s.get(k) for k in ("debt_cr", "debt_year_ago_cr", "debt_sales_cr", "debt_sales_year_ago_cr"))

    def ratio(sales, debt):
        return round(sales / debt, 2) if sales and debt else None
    now, before = ratio(r, d), ratio(r0, d0)
    shown = {"sales_to_debt": now, "sales_to_debt_year_ago": before, "debt_cr": d, "debt_year_ago_cr": d0,
             "debt_date": s.get("debt_date")}
    if d is None or not r:
        return shown, None
    if d <= r * small_pct / 100:
        return shown, True
    if d0 is None or not r0:
        return shown, None
    return shown, d0 > 0 and now > before


def check(row: dict, s: dict | None, cfg: dict) -> dict:
    """row: symbol, company, industry, found_by. s: results snapshot (scanner/results.py)."""
    s = s or {}
    out = {**dict.fromkeys(COLUMNS, ""), **{k: row.get(k, "") for k in ("symbol", "company", "industry", "found_by")},
           "quarter": s.get("quarter", "")}
    if row.get("industry") == "Financial Services" or s.get("bank"):
        return {**out, "score": "n/a", "note": "financial company: not applicable"}
    m, m0 = s.get("op_margin_pct"), s.get("op_margin_year_ago_pct")
    e, e0 = s.get("sales_to_expenses"), s.get("sales_to_expenses_year_ago")
    g = s.get("revenue_yoy_pct")
    tests = {"margin_ok": None if None in (m, m0) else round(m - m0, 2) >= -float(cfg["quality"]["margin_tolerance_pp"]),
             "expenses_ok": None if None in (e, e0) else e > e0,
             "sales_ok": None if g is None else g > 0}
    debt, tests["debt_ok"] = debt_check(s, float(cfg["quality"].get("small_debt_pct", 5)))
    done = [v for v in tests.values() if v is not None]
    values = {"margin_pct": m, "margin_year_ago_pct": m0, "sales_to_expenses": e, "sales_to_expenses_year_ago": e0,
              "sales_growth_pct": g, **debt, **{k: None if v is None else ("yes" if v else "no") for k, v in tests.items()}}
    out.update({k: "" if v is None else v for k, v in values.items()})
    out.update(passed=sum(done), checked=len(done), score=f"{sum(done)}/{len(done)}" if done else "no data")
    if len(done) < len(tests):
        out["note"] = "some figures missing" if done else str(s.get("error") or "no figures from a year ago")[:120]
    return out


def run(picks: list[dict], screened: list[dict], cfg: dict, snapshot) -> list[dict]:
    """Checks every stock this scan found, if there are at least `min_stocks`. snapshot(symbol) -> results snapshot."""
    found: dict[str, dict] = {}
    for rows, label in ((picks, "trade pick"), (screened, "breakout screen")):
        for r in rows:
            if r["symbol"] in found:
                found[r["symbol"]]["found_by"] += f" + {label}"
            else:
                found[r["symbol"]] = {**r, "found_by": label}
    if len(found) < int(cfg["quality"].get("min_stocks", 2)):
        return []
    out = []
    for s, r in found.items():
        snap = r.get("results")
        if not snap and r.get("industry") != "Financial Services":
            try:
                snap = snapshot(s)
            except Exception as e:  # noqa: BLE001 - one missing filing must not stop the others
                snap = {"error": type(e).__name__}
        out.append(check(r, snap, cfg))
    return sorted(out, key=lambda r: (-(r["passed"] or 0), -(r["checked"] or 0), r["symbol"]))


def save(rows: list[dict], session: str, path: str) -> None:
    """Adds this session's rows to the file; a session that is scanned again replaces its own rows."""
    p, old = Path(path), []
    if p.exists():
        with open(p, newline="", encoding="utf-8") as fh:
            old = [r for r in csv.DictReader(fh) if r["session"] != session]
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(old + [{**r, "session": session} for r in rows])
