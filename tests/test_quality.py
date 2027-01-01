"""Company checks for scans that find several stocks."""
import csv

from scanner import notify, quality, results
from scanner.config import load_config

CFG = {"quality": {"min_stocks": 2, "margin_tolerance_pp": 0.5}}
GOOD = {"quarter": "Q2 FY27", "op_margin_pct": 20.0, "op_margin_year_ago_pct": 18.0, "sales_to_expenses": 1.2,
        "sales_to_expenses_year_ago": 1.1, "revenue_yoy_pct": 12.0}


def row(s, industry="Capital Goods"):
    return {"symbol": s, "company": s, "industry": industry}


def test_runs_only_when_several_stocks_are_found():
    def never(s):
        raise AssertionError("looked up a single stock")
    assert quality.run([], [row("A")], CFG, never) == [] and quality.run([], [], CFG, never) == []
    assert quality.run([row("A")], [row("A")], CFG, never) == []            # the same stock in both lists is one stock
    out = quality.run([row("A")], [row("A"), row("B")], CFG, lambda s: GOOD)
    assert {r["symbol"]: r["found_by"] for r in out} == {"A": "trade pick + breakout screen", "B": "breakout screen"}


def test_checks():
    def score(**k):
        return quality.check(row("A"), {**GOOD, **k}, CFG)
    assert score()["score"] == "3/3"
    assert score(op_margin_pct=17.5)["margin_ok"] == "yes" and score(op_margin_pct=17.4)["margin_ok"] == "no"
    assert score(sales_to_expenses=1.1)["expenses_ok"] == "no" and score(revenue_yoy_pct=-1.0)["score"] == "2/3"
    r = score(op_margin_pct=None)
    assert r["score"] == "2/2" and r["margin_ok"] == "" and r["note"] == "some figures missing"
    assert quality.check(row("A"), {"error": "x"}, CFG)["score"] == "no data"


def test_financials_and_failed_lookups():
    def snap(s):
        if s == "BAD":
            raise OSError("NSE down")
        return {**GOOD, "bank": s == "LENDER"}
    out = quality.run([], [row("NBFC", "Financial Services"), row("LENDER"), row("BAD"), row("OK")], CFG, snap)
    assert out[0]["symbol"] == "OK"
    assert {r["symbol"]: r["score"] for r in out} == {"OK": "3/3", "NBFC": "n/a", "LENDER": "n/a", "BAD": "no data"}
    text = "\n".join(notify.quality_lines(out))
    assert "<b>OK</b> 3/3 · margin ✅" in text and "NBFC</b> n/a (financial company)" in text
    assert notify.quality_lines([]) == []


def test_file_keeps_history_without_repeats(tmp_path):
    p = str(tmp_path / "q.csv")
    a = quality.run([], [row("A"), row("B")], CFG, lambda s: GOOD)
    for day in ("2027-01-04", "2027-01-05", "2027-01-05"):
        quality.save(a, day, p)
    rows = list(csv.DictReader(open(p, encoding="utf-8")))
    assert [r["session"] for r in rows] == ["2027-01-04"] * 2 + ["2027-01-05"] * 2


def test_sales_to_total_expenses():
    assert results._sales_to_expenses({"revenue": 120.0, "expenses": 100.0}) == 1.2
    assert results._sales_to_expenses({"revenue": 120.0, "total_income": 125.0, "pbt": 25.0}) == 1.2
    assert results._sales_to_expenses({"revenue": 120.0}) is None


def test_india_only():
    assert load_config("config.yaml")["quality"]["enabled"] and not load_config("config_us.yaml")["quality"]["enabled"]


def test_scan_writes_the_file_and_leaves_picks_alone(monkeypatch, tmp_path):
    from scanner import pipeline
    from test_scanner import END, _cfg, _market, _universe
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a, **k: [])
    monkeypatch.setattr(pipeline, "results_calendar", lambda c: {})
    monkeypatch.setattr(pipeline, "get_snapshot", lambda c, s, cfg: dict(GOOD))
    picks = {}
    for on in (False, True):
        cfg = _cfg(tmp_path / str(on))
        for k in ("news", "macro"):
            cfg[k]["enabled"] = False
        cfg["quality"]["enabled"] = on
        res = pipeline.run(cfg, with_news=True)
        picks[on] = [(p["symbol"], p["trigger"], p["qty"]) for p in res["picks"]]
        assert bool(res["quality"]) == on
    assert picks[True] == picks[False] and len(picks[True]) >= 2
    rows = list(csv.DictReader(open(tmp_path / "True" / "quality.csv", encoding="utf-8")))
    assert {r["session"] for r in rows} == {END} and {p[0] for p in picks[True]} <= {r["symbol"] for r in rows}


def test_margin_leaves_out_one_off_items():
    """A one-time charge lowers profit before tax, not what the business earns from operations."""
    q = {"revenue": 100.0, "expenses": 80.0, "finance_costs": 2.0, "depreciation": 5.0, "other_income": 3.0, "pbt": 23.0}
    hit = {**q, "pbt": 13.0}
    assert results._margin(q) == results._margin(q, True) == results._margin(hit, True) == 27.0
    assert results._margin(hit) == 17.0
