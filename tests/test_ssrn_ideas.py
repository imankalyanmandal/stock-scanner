"""Research variants of the momentum ranking: smooth climbers, 52-week high, risk-based sizing."""
import copy

import numpy as np
import pandas as pd
import pytest

from scanner.momentum import risk_scale, run_momentum, score_tables, smoothness
from test_rotation import _feats, _setup


def test_smooth_beats_jumpy():
    idx = pd.bdate_range("2024-01-01", periods=300)
    steady = pd.Series(100 * 1.002 ** np.arange(300), index=idx)
    r = np.full(300, -0.0005)
    r[::30] = 0.075                                     # the same kind of gain from a few jumps
    jumpy = pd.Series(100 * np.cumprod(1 + r), index=idx)
    feats = {k: pd.DataFrame({"close": c, "ret252": c / c.shift(252) - 1}) for k, c in (("S", steady), ("J", jumpy))}
    s = smoothness(feats, pd.DataFrame(1.0, index=idx, columns=["S", "J"])).iloc[-1]
    assert s["S"] == pytest.approx(1) and s["J"] < -0.8


def test_risk_scale():
    idx = pd.bdate_range("2024-01-01", periods=200)
    c = lambda sd: pd.DataFrame({"A": 100 * np.cumprod(1 + np.random.default_rng(1).normal(0, sd, 200))}, index=idx)  # noqa: E731
    assert risk_scale(c(0.002), ["A"], idx[-1], 15) == 1.0                    # calm: fully invested, no borrowing
    assert risk_scale(c(0.02), ["A"], idx[-1], 15) == pytest.approx(15 / (2 * 252 ** .5), rel=.15)
    x = c(0.02)
    y = x.copy()
    y.iloc[150:] *= 5
    assert risk_scale(x, ["A"], idx[140], 15) == risk_scale(y, ["A"], idx[140], 15)     # never looks ahead


def test_variants_run(tmp_path):
    cfg, raw, bench, _ = _setup(tmp_path, regime=False)
    feats = _feats(raw, bench, cfg)
    base = run_momentum(feats, bench, cfg)
    for over in ({"score": "smooth"}, {"score": "high52"}, {"target_vol_pct": 3}):
        c = copy.deepcopy(cfg)
        c["momentum"].update(over)
        r = run_momentum(feats, bench, c)
        assert r["equity_monthly"] != base["equity_monthly"] and np.isfinite(list(r["equity_monthly"].values())).all()
    assert r["strategy"]["vol_pct"] < base["strategy"]["vol_pct"] and r["picks"] == base["picks"]
    hi = score_tables(feats, cfg, {"high52"})["high52"]
    assert hi.max().max() <= 1 and hi.notna().any().any()
