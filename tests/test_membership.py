"""Historical index membership (research backtests)."""
import copy

import numpy as np
import pandas as pd
import yaml

from scanner.membership import coverage, load_spells, member_mask, only_while_member
from test_scanner import _universe, ohlc, uptrend

CFG = yaml.safe_load(open("config.yaml", encoding="utf-8"))
LIST = "data/research/nifty_members/NIFTY500.csv"


def test_real_list_has_about_500_members_on_any_day():
    sp, days = load_spells(LIST), pd.bdate_range("2017-01-02", "2026-11-30", freq="60B")
    n = sum(member_mask(days, g).astype(int) for _, g in sp.groupby("symbol"))
    assert n.between(499, 506).all()


def test_mask_and_coverage():
    idx = pd.bdate_range("2024-01-01", periods=10)
    sp = pd.DataFrame({"symbol": ["A", "A", "B"], "start": [idx[0], idx[6], idx[0]],
                       "end": [idx[3], pd.Timestamp.max, pd.Timestamp.max]})
    f = pd.DataFrame({"close": 1.0, "turnover_med20_cr": 99.0}, index=idx)
    out = only_while_member({"A": f, "C": f}, sp, sp[sp.start == idx[6]], (25, 3e5), (10, 1e5))
    assert set(out) == {"A"}
    assert out["A"]["turnover_med20_cr"].notna().tolist() == [True] * 3 + [False] * 3 + [True] * 4
    assert out["A"]["req_turnover_cr"].tolist() == [10] * 6 + [25] * 4
    assert coverage({"A": f}, sp, idx) == {2024: 35.0}      # 7 of A's days, none of B's: mean of 50/0 %


def test_members_variant_uses_dropped_stocks(tmp_path):
    from scanner.experiments import run_experiments
    syms, uni = _universe(40)
    uni = uni.assign(indexes="nifty50")
    n, data = 700, {}
    for i, s in enumerate(syms):
        data[s] = ohlc(100 * np.cumprod(1 + np.random.default_rng(i).normal(0.0008, 0.013, n)), seed=i)
    gone = ohlc(uptrend(n, drift=0.004, seed=3), seed=3).iloc[:560]     # the strongest stock, then it vanishes
    data["GONE"] = gone
    for k in CFG["market"]["benchmarks"].values():
        data[k] = ohlc(uptrend(n, start=5000, drift=0.0006, seed=5))
    data[CFG["market"]["vix_symbol"]] = ohlc(np.full(n, 15.0))
    p = tmp_path / "m.csv"
    pd.DataFrame({"current_symbol": syms + ["GONE"], "start": "2000-01-01", "end": ""}).to_csv(p, index=False)
    cfg = copy.deepcopy(CFG)
    cfg["output"]["dir"] = str(tmp_path)
    v = {"momentum": {"top_n": 5, "exit_rank": 8, "regime_filter": False}}
    r = run_experiments(cfg, {"membership": {"index": str(p)}, "momentum_variants": {
        "today": v, "members": {"momentum": {**v["momentum"], "members_only": True}}}}, universe=uni, prices=data)
    assert not r["errors"] and "Index members with price data" in r["markdown"]
    a, b = (pd.Series(r["momentum"][k]["equity_monthly"]) for k in ("today", "members"))
    assert np.isfinite(b).all() and b.iloc[-1] != a.iloc[-1] and b.pct_change().min() > -.3
