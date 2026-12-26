"""Target / stoploss exits and per-trade figures in the momentum and dip backtests."""
import copy

import numpy as np
import pytest
import yaml

from scanner.data import _span
from scanner.dips import run_dips
from scanner.momentum import run_momentum
from scanner.trade_stats import bar_exit
from test_double7 import _setup as dip_setup
from test_rotation import _feats, _setup


def test_bar_exit():
    assert bar_exit(100, 100, 110, 95, 30, 10) is None
    assert bar_exit(100, 100, 131, 99, 30, 10) == (130, "target")
    assert bar_exit(100, 100, 101, 89, 30, 10) == (90, "stoploss")
    assert bar_exit(100, 85, 88, 80, 30, 10) == (85, "stoploss")       # gap down: worse than the stop
    assert bar_exit(100, 135, 140, 134, 30, 10) == (135, "target")     # gap up: better than the target
    assert bar_exit(100, 100, 131, 89, 30, 10) == (90, "stoploss")     # both in one bar: assume the worse
    assert bar_exit(100, 100, 200, 1, None, None) is None


def test_period():
    assert _span("10y") == {"period": "10y"} and _span("6mo") == {"period": "6mo"} and "start" in _span("12y")


def test_momentum_trades_and_stops(tmp_path):
    cfg, raw, bench, _ = _setup(tmp_path, regime=False)
    feats = _feats(raw, bench, cfg)
    base = run_momentum(feats, bench, cfg)
    assert base["trades"]["trades"] > 5 and set(base["trades"]["exits"]) == {"rank"}
    c = copy.deepcopy(cfg)
    c["momentum"].update(target_pct=10, stoploss_pct=5, cost_pct=0)
    r = run_momentum(feats, bench, c)
    assert {"target", "stoploss"} <= set(r["trades"]["exits"]) and r["trades"]["trades"] > base["trades"]["trades"]
    far = copy.deepcopy(cfg)
    far["momentum"].update(target_pct=900, stoploss_pct=99)            # never reached: nothing may change
    assert run_momentum(feats, bench, far)["equity_monthly"] == base["equity_monthly"]


def test_dip_stops(tmp_path):
    cfg, feats, _, _ = dip_setup(tmp_path)
    s = {"rule": "double7", "cost_pct": 0}
    base, far = run_dips(feats, cfg, s), run_dips(feats, cfg, {**s, "target_pct": 900, "stoploss_pct": 99})
    assert far["overall"] == base["overall"] and far["account"] == base["account"]
    t = run_dips(feats, cfg, {**s, "stoploss_pct": 3})["trades_df"]
    hit = t[t.reason == "stoploss"].net_pct
    assert len(hit) and hit.max() == pytest.approx(-3) and np.isfinite(t.net_pct).all()


def test_spec_files_are_the_same_test():
    a, b = (yaml.safe_load(open(f"experiments_{m}_ten_years.yaml")) for m in ("us", "india"))
    assert list(a["momentum_variants"]) == list(b["momentum_variants"]) and list(a["dip_variants"]) == list(b["dip_variants"])
