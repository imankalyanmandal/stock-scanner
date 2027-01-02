"""Chart patterns on hand-drawn prices: each is found, near misses are not, and nothing looks ahead."""
import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from scanner import combine as CB
from scanner import patterns as P
from scanner.config import deep_merge, load_config
from scanner.experiments import run_experiments
from scanner.filters import arrays, evaluate, features, metrics_at
from test_scanner import CFG, _market, _universe, ohlc

ON = deep_merge(CFG, {"setups": {"patterns": {"enabled": True}}})
L = np.linspace


def find(kind, closes, vol, **over):
    """Detector result on the last bar; highs and lows sit 0.2% around each close."""
    c, v = np.asarray(closes, float), np.asarray(vol, float)
    s = {**P.DEFAULTS[kind], **over}
    x = P.FIND[kind](c * 1.002, c * .998, c, v, len(c) - 1, s)
    assert x is None or x[1] >= x[0]
    return x and x[0]


def flag_path(give_back=4.0, pole=120.0):
    c = np.r_[L(95, 100, 40), L(101, pole, 12), L(pole - 1, pole - give_back, 8), [pole + 1]]
    return c, np.r_[np.full(40, 1.), np.full(12, 3.), np.full(8, 1.), [4.]]


def cup_path(depth=.2, v_shape=False, handle=.05):
    x = L(-1, 1, 61)
    bowl = 100 * (1 - depth * (1 - (abs(x) if v_shape else x ** 2)))
    c = np.r_[L(70, 99, 60), bowl, 100 * (1 - handle * np.sin(L(.3, np.pi - .3, 8))), [101.5]]
    return c, np.ones(len(c))


def vcp_path(dips=(.20, .10, .05)):
    c, vol = list(L(70, 100, 60)), [3.] * 60
    for n, d in enumerate(dips):
        c += list(L(99, 100 * (1 - d), 6)) + list(L(100 * (1 - d) + 1, 99.5 - n * .2, 5))
        vol += [3. - n] * 11
    return np.r_[c, [101.]], np.r_[vol, [5.]]


def test_bull_flag():
    assert find("flag", *flag_path()) == pytest.approx(119 * 1.002)
    assert find("flag", *flag_path(give_back=12)) is None       # gave back too much
    assert find("flag", *flag_path(pole=110)) is None           # rise too small
    c, v = flag_path()
    assert find("flag", c, np.r_[np.full(40, 1.), np.full(12, 1.), np.full(9, 3.)]) is None      # loud flag
    assert find("flag", np.r_[c, 122.], np.r_[v, 4.]) is None   # the day after is not a second signal


def test_cup_and_handle():
    assert find("cup", *cup_path()) is not None
    assert find("cup", *cup_path(depth=.45)) is None
    assert find("cup", *cup_path(depth=.06)) is None
    assert find("cup", *cup_path(v_shape=True)) is None
    assert find("cup", *cup_path(handle=.16)) is None


def test_tightening_range():
    assert find("vcp", *vcp_path()) is not None
    assert find("vcp", *vcp_path((.10, .10, .10))) is None      # not shrinking
    assert find("vcp", *vcp_path((.45, .20, .05))) is None      # first dip too deep
    c, v = vcp_path()
    assert find("vcp", c, v[::-1]) is None                      # volume rising


def _flag_frame():
    c, _ = flag_path()
    c = np.r_[L(50, 95, 260) * (1 + .01 * np.sin(np.arange(260))), c]
    v = np.r_[np.full(260, 2e6), np.full(40, 2e6), np.full(12, 4e6), np.full(8, 1e6), [9e6]]
    d = ohlc(c, v)
    d.iloc[-1, d.columns.get_loc("High")] = c[-1] * 1.001
    return d


def test_signal_engine_uses_the_pattern_only_when_enabled():
    d = _flag_frame()
    off, on = features(d, CFG), features(d, ON)
    assert not any(k.startswith("pat_") for k in off)
    pd.testing.assert_frame_equal(off, on[off.columns])         # the live scan's numbers do not move
    i = len(d) - 1
    assert metrics_at(arrays(off), i, CFG, 90)["setup"] not in P.KINDS
    m = metrics_at(arrays(on), i, ON, 90)
    assert m["setup"] == "flag" and m["base_high"] == pytest.approx(on["pat_flag"].iloc[-1])
    assert m["room_r"] > 2                                      # the pole top is not resistance
    assert not {"breakout_low_volume", "breakout_weak_close", "base_too_deep"} & set(evaluate(m, ON)["reject_reasons"])


def test_confirm_keeps_only_breakouts_with_a_pattern():
    d = _flag_frame()
    both = deep_merge(ON, {"setups": {"patterns": {"role": "confirm"}}})
    none = deep_merge(both, {"setups": {"patterns": {"kinds": ["cup"]}}})
    i = len(d) - 1
    assert metrics_at(arrays(features(d, both)), i, both, 90)["setup"] == "breakout"
    assert metrics_at(arrays(features(d, none)), i, none, 90)["setup"] == "none"


def test_no_look_ahead():
    """Cutting off the future never changes an earlier day's answer."""
    rng = np.random.default_rng(3)
    hits = 0
    for seed in range(80):
        n = 420
        vol = rng.lognormal(14.5, .6, n)
        d = ohlc(100 * np.cumprod(1 + rng.normal(.0025, .02, n)), vol, seed=seed)
        full = P.add_columns(features(d, CFG), ON)
        for k in P.KINDS:
            for ts in full.index[230:][full[f"pat_{k}"].iloc[230:].notna()]:
                hits += 1
                cut = P.add_columns(features(d.loc[:ts], CFG), ON)
                assert cut[f"pat_{k}"].iloc[-1] == pytest.approx(full.at[ts, f"pat_{k}"])
    assert hits > 5


def test_daily_account_and_blend():
    ix = pd.bdate_range("2026-01-01", periods=60)
    px = {"A": pd.DataFrame({"Close": L(100, 120, 60)}, index=ix)}
    t = pd.DataFrame([{"symbol": "A", "fill_date": str(ix[0].date()), "fill_price": 100., "exit_date": str(ix[30].date()), "pct_return": 10.}])
    eq = CB.daily_account(t, px, 2, 0, 0, ix[0], ix[-1])
    assert eq.iloc[-1] == pytest.approx(1.05)                   # half the account made 10%
    assert eq.iloc[10] == pytest.approx(1 + .5 * (px["A"]["Close"].iloc[10] / 100 - 1))
    a = {"2026-01-30": 1., "2026-02-27": 1.1, "2026-03-31": 1.1}
    b = {"2026-01-30": 1., "2026-02-27": 1., "2026-03-31": .9}
    assert CB.blend(a, b)["monthly_correlation"] is not None


def test_pass_rule():
    good = {"trades": 120, "avg_pct_with_open": 3, "avg_pct_1st_half": 2, "avg_pct_2nd_half": 4}
    v = {"B": {"overall": {**good, "avg_pct_with_open": 1}}, "X": {"overall": good}, "Y": {"overall": {**good, "trades": 20, "avg_pct_2nd_half": -1}}}
    r = CB.verdicts(v, {"min_trades": 100, "pairs": {"X": "B", "Y": "B"}})
    assert r["X"]["passed"] and len(r["Y"]["why"]) == 2


@pytest.mark.parametrize("market", ["india", "us"])
@pytest.mark.parametrize("part", ["patterns", "patterns_combined"])
def test_specs_run_end_to_end(market, part, tmp_path):
    spec = yaml.safe_load(Path(f"experiments_{market}_{part}.yaml").read_text())
    for k in spec["breakout_variants"].values():
        k["backtest"] = {}                                      # synthetic stocks have no index history
    for g in ("momentum_variants", "dip_variants"):
        for x in spec.get(g, {}).values():
            for y in (x, x.get("momentum", {})):
                y.pop("members_only", None), y.pop("joined_only", None)
    spec.pop("membership", None), spec.pop("test_from")
    cfg = copy.deepcopy(load_config("config.yaml"))
    syms, uni = _universe(30)
    res = run_experiments(cfg, spec, universe=uni, prices=_market(syms), out_dir=str(tmp_path))
    assert not {k for k in res["errors"] if k in spec["breakout_variants"]}, res["errors"]
    assert set(res["breakout"]) == set(spec["breakout_variants"]) and "## Pass check" in res["markdown"]
    assert len(res["pass_check"]) == len(spec["pass_rule"]["pairs"])


def test_backtest_summary_when_nothing_was_bought():
    from scanner.backtest import summarize
    t = pd.DataFrame([{"symbol": "A", "status": "not_triggered", "setup": "cup", "regime": "strong", "size_mult": 1., "weight": 1.}])
    assert summarize(t, CFG)["overall"]["trades"] == 0
