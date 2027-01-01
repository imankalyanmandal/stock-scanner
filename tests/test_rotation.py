"""Momentum paper portfolio: must match the backtest and survive late, missed and repeated runs."""
import copy

import numpy as np
import pandas as pd
import pytest

from scanner import rotation
from scanner.config import load_config
from scanner.filters import features, set_liquidity
from scanner.momentum import run_momentum
from test_scanner import _universe, ohlc, uptrend

CFG = load_config("config.yaml")


def _setup(tmp_path, regime=True, n=30, bars=560):
    cfg = copy.deepcopy(CFG)
    cfg["rotation"]["path"] = str(tmp_path / "m")
    cfg["momentum"].update(top_n=6, exit_rank=10, regime_filter=regime)
    syms, uni = _universe(n)
    r = np.random.default_rng(1).normal(0.0004, 0.012, bars)
    r[430:470] -= 0.008                                  # the index falls below its 200 DMA for a while
    bench = {"nifty50": ohlc(20000 * np.cumprod(1 + r)), "nifty500": ohlc(uptrend(bars, start=5000, seed=5))}
    raw = {s: ohlc(100 * np.cumprod(1 + np.random.default_rng(i).normal(0.0008, 0.015, bars)), seed=i)
           for i, s in enumerate(syms)}
    return cfg, raw, bench, uni


def _feats(raw, bench, cfg, day=None):
    f = {s: features(d[d.index <= day] if day is not None else d, cfg, bench["nifty500"]["Close"]) for s, d in raw.items()}
    set_liquidity(f, None)
    return f


def _step(cfg, feats, bench, uni, day):
    return rotation.run(cfg, {s: f[f.index <= day] for s, f in feats.items()},
                        {k: b[b.index <= day] for k, b in bench.items()}, uni, cutoff=day)


@pytest.mark.parametrize("regime", [False, True])
def test_paper_portfolio_equals_the_backtest(tmp_path, regime):
    cfg, raw, bench, uni = _setup(tmp_path, regime)
    feats = _feats(raw, bench, cfg)
    days = next(iter(feats.values())).index
    ends = [d for d, e in zip(days[:-1], days[1:]) if d.month != e.month and d >= days[300]]
    back = run_momentum(feats, bench, cfg, start=str(ends[0].date()))
    live = days[(days >= ends[0])]
    for i, d in enumerate(live):
        if i % 7 in (3, 4) and i < len(live) - 1:
            continue                                     # missed runs
        _step(cfg, feats, bench, uni, d)
        if i % 5 == 0:                                   # a backup run changes nothing
            before = {p.name: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()}
            _step(cfg, feats, bench, uni, d)
            assert before == {p.name: p.read_text(encoding="utf-8") for p in tmp_path.iterdir()}
    st = rotation.load(cfg)
    paper = pd.Series({v["date"]: v["main"] / 1e6 for v in st["values"]})
    want = pd.Series(back["equity_monthly"])
    assert len(want) >= 8 and np.allclose(paper[want.index], want, atol=2e-4)
    assert len(st["rebalances"]) == back["rebalances"]
    assert any(r["in_cash"] for r in st["rebalances"]) == regime
    csv = pd.read_csv(tmp_path / "m.csv")
    assert set(csv.status) <= {"HOLD", "SOLD", "BUY_NEXT_OPEN", "SELL_NEXT_OPEN"} and (csv.status == "SOLD").any()
    page = (tmp_path / "m.html").read_text(encoding="utf-8")
    assert "All stocks, equal weight" in page and "₹" in page


def test_split_keeps_the_value(tmp_path):
    cfg, raw, bench, uni = _setup(tmp_path, regime=False)
    feats = _feats(raw, bench, cfg)
    days = next(iter(feats.values())).index
    for d in days[400:403]:
        _step(cfg, feats, bench, uni, d)
    a = rotation.load(cfg)
    s = next(iter(a["main"]["held"]))
    split = {**raw, s: raw[s].assign(**{c: raw[s][c] / 5 for c in ("Open", "High", "Low", "Close")}, Volume=raw[s].Volume * 5)}
    twin = copy.deepcopy(cfg)
    twin["rotation"]["path"] = str(tmp_path / "twin")
    rotation.save(a, {}, twin)
    _step(cfg, feats, bench, uni, days[403])
    _step(twin, _feats(split, bench, cfg), bench, uni, days[403])
    x, y = rotation.load(cfg), rotation.load(twin)
    assert y["values"][-1]["main"] == pytest.approx(x["values"][-1]["main"], abs=1)
    assert y["main"]["held"][s]["shares"] == pytest.approx(5 * x["main"]["held"][s]["shares"])


def test_stock_that_left_the_index_is_sold(tmp_path, monkeypatch):
    cfg, raw, bench, uni = _setup(tmp_path, regime=False)
    feats = _feats(raw, bench, cfg)
    days = next(iter(feats.values())).index
    for d in days[400:402]:
        _step(cfg, feats, bench, uni, d)
    s = next(iter(rotation.load(cfg)["main"]["held"]))
    monkeypatch.setattr(rotation, "download_prices", lambda *a, **k: {})       # and Yahoo has nothing on it
    rest = {k: f for k, f in feats.items() if k != s}
    for d in days[402:432]:
        _step(cfg, rest, bench, uni, d)
    st = rotation.load(cfg)
    assert s not in st["main"]["held"] and s in {c["symbol"] for c in st["main"]["closed"]}
    assert all(np.isfinite(v["main"]) for v in st["values"])


def test_dividend_counts_when_the_ex_date_bar_came_early(tmp_path):
    """On the ex-date NSE's bar is appended to Yahoo's history before Yahoo adjusts it for the dividend."""
    cfg, raw, bench, uni = _setup(tmp_path, regime=False)
    plain = _feats(raw, bench, cfg)
    days = next(iter(plain.values())).index
    for d in days[400:404]:
        _step(cfg, plain, bench, uni, d)
    s, ex = next(iter(rotation.load(cfg)["main"]["held"])), days[404]
    px = ["Open", "High", "Low", "Close"]
    early, late = raw[s].copy(), raw[s].copy()
    early.loc[early.index >= ex, px] *= 0.95          # a 5% dividend: the price falls, older prices not adjusted yet
    late[px] *= 0.95                                  # the next day Yahoo has adjusted the older prices too
    twin = copy.deepcopy(cfg)
    twin["rotation"]["path"] = str(tmp_path / "twin")
    rotation.save(rotation.load(cfg), {}, twin)
    _step(twin, _feats({**raw, s: early}, bench, cfg), bench, uni, ex)
    for d in (ex, ex, days[405]):                     # repeat runs must not credit it twice
        _step(twin, _feats({**raw, s: late}, bench, cfg), bench, uni, d)
    for d in (ex, days[405]):
        _step(cfg, plain, bench, uni, d)
    x, y = rotation.load(cfg), rotation.load(twin)
    assert y["values"][-1]["main"] == pytest.approx(x["values"][-1]["main"], rel=1e-4)
    assert y["main"]["held"][s]["shares"] == pytest.approx(x["main"]["held"][s]["shares"] / 0.95, rel=1e-3)
