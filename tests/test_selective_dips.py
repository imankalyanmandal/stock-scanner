"""Selective dip rules: each filter may only remove buys, and works from the day's own data."""
import numpy as np
import pandas as pd

from scanner.dips import run_dips, signals
from scanner.momentum import momentum_scores
from test_double7 import _setup


def test_filters_only_remove_buys(tmp_path):
    cfg, feats, bench, _ = _setup(tmp_path)
    base = signals(feats, cfg, {"rule": "double7"})
    top = signals(feats, cfg, {"rule": "double7", "top_momentum": 5})
    deep = signals(feats, cfg, {"rule": "double7", "max_rsi2": 5})
    for t in (top, deep):
        assert not (t["buy"] & ~base["buy"]).any().any() and t["buy"].sum().sum() < base["buy"].sum().sum()
        assert t["sell"].equals(base["sell"])
    rank = momentum_scores(feats, cfg).rank(axis=1, ascending=False)
    d, s = next((d, s) for d, row in top["buy"].iterrows() for s in row.index[row])
    assert rank.at[d, s] <= 5
    day = top["buy"].index[380]                      # the past never changes when new days arrive
    cut = signals({k: f[f.index <= day] for k, f in feats.items()}, cfg, {"rule": "double7", "top_momentum": 5})
    pd.testing.assert_frame_equal(cut["buy"], top["buy"].loc[:day])


def test_market_filter_blocks_buys_below_the_200dma(tmp_path):
    cfg, feats, bench, _ = _setup(tmp_path)
    ix = bench["sp500"]["Close"]
    s = {"rule": "double7", "market_filter": True}
    falling = pd.Series(np.linspace(9000, 3000, len(ix)), index=ix.index)
    assert run_dips(feats, cfg, s, index_close=falling)["overall"]["trades"] == 0
    rising = pd.Series(np.linspace(3000, 9000, len(ix)), index=ix.index)
    assert run_dips(feats, cfg, s, index_close=rising)["overall"] == run_dips(feats, cfg, {"rule": "double7"})["overall"]
