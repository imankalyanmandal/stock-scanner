"""Double 7s paper trades: must match the backtest and survive late, missed and repeated runs."""
import copy

import numpy as np
import pandas as pd
import pytest

from scanner import double7 as D7
from scanner.config import load_config
from scanner.dips import run_dips, signals
from scanner.filters import features, set_liquidity
from test_scanner import _universe, ohlc, uptrend

US = load_config("config_us.yaml")


def _setup(tmp_path, n=25, slots=4):
    cfg = copy.deepcopy(US)
    cfg["double7"].update(path=str(tmp_path / "d7"), slots=slots)
    cfg["momentum"]["cash_yield_pct"] = 0
    syms, uni = _universe(n)
    bench = ohlc(uptrend(420, start=5000, drift=0.0006, seed=5))
    feats = {s: features(ohlc(100 * np.cumprod(1 + np.random.default_rng(i).normal(0.0012, 0.013, 420)), seed=i),
                         cfg, bench["Close"]) for i, s in enumerate(syms)}
    set_liquidity(feats, None)
    return cfg, feats, {"sp500": bench}, uni


def _run_to(cfg, feats, bench, uni, day):
    return D7.run(cfg, {s: f[f.index <= day] for s, f in feats.items()}, bench, uni)


def test_daily_paper_trades_equal_the_backtest(tmp_path):
    cfg, feats, bench, uni = _setup(tmp_path)
    days = next(iter(feats.values())).index[330:]
    back = run_dips(feats, cfg, {"rule": "double7", "slots": 4}, dates_from=days[1])["trades_df"]
    for i, d in enumerate(days):
        if i % 5 == 3 and i < len(days) - 1:
            continue                                # a missed run: the next one catches up
        _run_to(cfg, feats, bench, uni, d)
        if i % 4 == 0:
            before = (tmp_path / "d7.csv").read_text()
            _run_to(cfg, feats, bench, uni, d)      # a backup run changes nothing
            assert (tmp_path / "d7.csv").read_text() == before
    rows, last = D7.load(cfg["double7"]["path"])
    closed = [r for r in rows if r["status"] == "CLOSED"]
    assert len(closed) > 10 and last == days[-1].date().isoformat()

    def key(sym, a, b):
        return sym, pd.Timestamp(a), pd.Timestamp(b)
    paper = {key(r["symbol"], r["entry_date"], r["exit_date"]): r for r in closed}
    assert set(paper) == {key(t.symbol, t.bought, t.sold) for t in back.itertuples()}
    for t in back.itertuples():
        r = paper[key(t.symbol, t.bought, t.sold)]
        assert r["pnl_after_cost_pct"] == pytest.approx(t.net_pct, abs=.02) and r["days_held"] == t.bars
        assert r["index_pct"] is not None
    assert max(sum(r["entry_date"] <= d.date().isoformat() < (r["exit_date"] or "9") for r in rows if r["entry_date"])
               for d in days) <= 4
    page = (tmp_path / "d7.html").read_text(encoding="utf-8")
    assert "Buy at the next open" in page and closed[-1]["symbol"] in page


def test_first_run_only_plans_the_next_open(tmp_path):
    cfg, feats, bench, uni = _setup(tmp_path)
    t = signals(feats, cfg, {"rule": "double7"})
    day = t["buy"].index[300:][t["buy"].iloc[300:].any(axis=1)][0]
    r = _run_to(cfg, feats, bench, uni, day)
    assert r["summary"]["to_buy"] > 0 and r["summary"]["open"] == r["summary"]["closed"] == 0


def test_half_published_prices_wait(tmp_path):
    cfg, feats, bench, uni = _setup(tmp_path)
    d0, d1 = next(iter(feats.values())).index[[350, 351]]
    _run_to(cfg, feats, bench, uni, d0)
    part = {s: f[f.index <= (d1 if i < 5 else d0)] for i, (s, f) in enumerate(feats.items())}
    assert D7.run(cfg, part, bench, uni)["last_session"] == d0.date().isoformat()
    assert _run_to(cfg, feats, bench, uni, d1)["last_session"] == d1.date().isoformat()


def test_split_and_delisting(tmp_path, monkeypatch):
    cfg, feats, bench, uni = _setup(tmp_path)
    monkeypatch.setattr(D7, "download_prices", lambda *a, **k: {})
    idx = next(iter(feats.values())).index
    sym, d = next(iter(feats)), idx[380]
    row = {k: None for k in D7.COLS} | {
        "id": 1, "symbol": sym, "status": "OPEN", "signal_date": "2020-01-01", "entry_date": idx[378].date().isoformat(),
        "entry_price": round(float(feats[sym].at[d, "close"]) * 10, 4), "last_date": d.date().isoformat(),
        "last_close": round(float(feats[sym].at[d, "close"]) * 10, 4), "days_held": 2}
    D7.save([row, {**row, "id": 2, "symbol": "GONE"}], d.date().isoformat(), cfg)
    _run_to(cfg, feats, bench, uni, idx[381])
    rows, _ = D7.load(cfg["double7"]["path"])
    assert abs(rows[0]["current_pct"]) < 15 and rows[1]["status"] == "OPEN"     # not a 90% "loss"
    _run_to(cfg, feats, bench, uni, idx[395])
    rows, _ = D7.load(cfg["double7"]["path"])
    assert rows[1]["status"] == "CLOSED" and rows[1]["result"] == "NO LONGER TRADED"


def test_india_scan_has_no_double7():
    assert not D7.settings(load_config("config.yaml"))["enabled"]
