"""Offline tests on synthetic price data (no network)."""
import copy
import json
import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest
import yaml

from scanner import journal as J
from scanner import pipeline
from scanner.filters import arrays, evaluate, features, metrics_at, select
from scanner.market import regime_at
from scanner.trade import simulate, size_position

CFG = yaml.safe_load(open("config.yaml"))
CFG_PB = copy.deepcopy(CFG)
CFG_PB["setups"]["pullback"]["enabled"] = True
END = "2026-10-23"


@pytest.fixture(autouse=True)
def no_yahoo_roe(monkeypatch):
    """Tests never call Yahoo for ROE or write the real cache."""
    monkeypatch.setattr("scanner.fundamentals.yahoo_roe", lambda s: None)


# ------------------------------------------------------------------ synthetic data
def ohlc(close, vol=2_000_000, rng_pct=0.012, seed=0, end=END):
    """OHLC around a close path: open = prev close, symmetric-ish range."""
    close = np.asarray(close, dtype=float)
    rng = np.random.default_rng(seed)
    open_ = np.r_[close[0], close[:-1]]
    spread = close * rng_pct * (0.7 + 0.6 * rng.random(len(close)))
    high = np.maximum(open_, close) + spread * 0.35
    low = np.minimum(open_, close) - spread * 0.35
    v = np.full(len(close), float(vol)) if np.isscalar(vol) else np.asarray(vol, dtype=float)
    idx = pd.bdate_range(end=end, periods=len(close))
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": v},
                        index=idx)


def uptrend(n=300, start=200.0, drift=0.0025, noise=0.006, seed=1):
    rng = np.random.default_rng(seed)
    return start * np.cumprod(1 + rng.normal(drift, noise, n))


def breakout_df(seed=1, bo_vol=2.5, bo_gain=0.02):
    up = uptrend(300, seed=seed)
    lvl = up[-1]
    rng = np.random.default_rng(seed)
    base = lvl * (1 + 0.015 * np.sin(np.arange(20) / 1.5) + rng.normal(0, 0.005, 20))  # 20-bar base
    close = np.r_[up, base, base.max() * (1 + bo_gain)]
    vol = np.r_[np.full(300, 2e6), np.full(20, 1.4e6), [2e6 * bo_vol]]
    df = ohlc(close, vol, seed=seed)
    df.iloc[-1, df.columns.get_loc("High")] = df["Close"].iloc[-1] * 1.002   # close near high
    df.iloc[-1, df.columns.get_loc("Low")] = df["Open"].iloc[-1] * 0.997
    return df


def pullback_df(seed=2, drop=(-0.006, -0.006, -0.005), rev=0.015, pb_vol=0.6):
    up = uptrend(300, seed=seed, noise=0.004)
    c = list(up)
    for r in drop:
        c.append(c[-1] * (1 + r))
    c.append(c[-1] * (1 + rev))
    n_pb = len(drop)
    vol = np.r_[np.full(300, 2e6), np.full(n_pb, 2e6 * pb_vol), [3e6]]
    df = ohlc(c, vol, seed=seed, rng_pct=0.01)
    df.iloc[-1, df.columns.get_loc("High")] = df["Close"].iloc[-1] * 1.001
    return df


def bench_df(n=330):
    return ohlc(uptrend(n, start=20000, drift=0.0008, seed=99))


def feats_for(df, cfg=CFG):
    return features(df, cfg, bench_df(len(df) + 10)["Close"])


def last_metrics(df, cfg=CFG, rank=90.0):
    f = feats_for(df, cfg)
    return metrics_at(arrays(f), len(f) - 1, cfg, rank), f


# ------------------------------------------------------------------ signals
def test_breakout_detected_and_passes():
    m, _ = last_metrics(breakout_df())
    assert m["setup"] == "breakout" and m["bo_day"] == 1
    assert m["base_depth_pct"] < 5 and m["setup_vol_ratio"] > 2
    assert m["stop"] < m["close"] < m["trigger"] < m["max_entry"]
    assert math.isclose(m["t1"] - m["trigger"], 2 * m["risk_per_share"], rel_tol=1e-9)
    ev = evaluate(m, CFG)
    assert not ev["reject_reasons"], ev["reject_reasons"]
    assert "blue_sky" in ev["flags"]


def test_breakout_low_volume_rejected():
    m, _ = last_metrics(breakout_df(bo_vol=1.0))
    assert m["setup"] == "breakout"
    assert "breakout_low_volume" in evaluate(m, CFG)["reject_reasons"]


def test_breakout_day3_is_not_a_setup():
    df = breakout_df()
    last = df["Close"].iloc[-1]
    extra = ohlc(np.r_[df["Close"].to_numpy(), last * 1.005, last * 1.01])
    m, _ = last_metrics(extra)
    assert m["setup"] != "breakout"


def test_pullback_detected():
    m, _ = last_metrics(pullback_df(), CFG_PB)
    assert m["setup"] == "pullback", m["setup_fail"]
    assert m["pb_bars"] >= 2 and m["setup_vol_ratio"] < 1
    assert -0.75 <= m["touch_offset_atr"] <= 0.5


def test_deep_undercut_is_not_a_pullback():
    m, _ = last_metrics(pullback_df(drop=(-0.02, -0.03, -0.03, -0.02), rev=0.01), CFG_PB)
    assert m["setup"] == "none"
    assert m["setup_fail"] in {"pb_broke_20dma", "pb_too_deep"}


def test_heavy_volume_pullback_rejected():
    m, _ = last_metrics(pullback_df(pb_vol=1.6), CFG_PB)
    assert m["setup"] == "pullback"
    assert "pullback_heavy_volume" in evaluate(m, CFG_PB)["reject_reasons"]


def test_pullbacks_disabled_by_default():
    m, _ = last_metrics(pullback_df())
    assert m["setup"] == "none" and m["setup_fail"] == "pullbacks_disabled"


def test_downtrend_rejected_by_trend_template():
    down = 500 * np.cumprod(1 + np.random.default_rng(3).normal(-0.002, 0.008, 320))
    down[-2:] = down[-3] * np.array([1.01, 1.025])
    m, _ = last_metrics(ohlc(down))
    r = evaluate(m, CFG)["reject_reasons"]
    assert "below_50dma" in r and "50dma_below_200dma" in r


def test_weak_rs_rank_rejected():
    m, _ = last_metrics(breakout_df(), rank=40)
    assert "weak_rs_rank" in evaluate(m, CFG)["reject_reasons"]


def test_resistance_just_above_entry_is_counted():
    """A swing high within 0.5 ATR of the trigger must still count as resistance."""
    df = pullback_df()
    m, f = last_metrics(df, CFG_PB)
    near = m["trigger"] + 0.3 * m["atr"]
    i_hi = len(df) - 1 - m["pb_bars"] - 1
    df.iloc[i_hi, df.columns.get_loc("High")] = near
    m2, _ = last_metrics(df, CFG_PB)
    assert m2["resistance"] is not None and m2["resistance"] <= near + 1e-9
    assert m2["room_r"] < 0.5
    assert "resistance_too_close" in evaluate(m2, CFG_PB)["reject_reasons"]


def test_no_lookahead():
    """Metrics at bar i are identical whether or not later bars exist."""
    df = pullback_df()
    full = feats_for(df)
    i = len(df) - 8
    trunc = features(df.iloc[:i + 1], CFG, bench_df(len(df) + 10)["Close"])
    a = metrics_at(arrays(full), i, CFG, 80)
    b = metrics_at(arrays(trunc), i, CFG, 80)
    for k, v in a.items():
        if isinstance(v, float):
            assert (math.isnan(v) and math.isnan(b[k])) or math.isclose(v, b[k], rel_tol=1e-9, abs_tol=1e-12), k
        else:
            assert v == b[k], k


def test_locked_circuit_rejected():
    df = breakout_df()
    k = len(df) - 5
    for col in ("Open", "High", "Low"):
        df.iloc[k, df.columns.get_loc(col)] = df["Close"].iloc[k]
    m, _ = last_metrics(df)
    assert "circuit_history" in evaluate(m, CFG)["reject_reasons"]


def test_select_caps_sector_and_top_n():
    rows = [{"symbol": f"S{i}", "industry": "Banks" if i < 4 else f"I{i}", "score": 90 - i}
            for i in range(10)]
    picks, dropped = select(rows, CFG)
    assert len(picks) == CFG["selection"]["top_n"]
    assert sum(p["industry"] == "Banks" for p in picks) == CFG["selection"]["max_per_sector"]
    assert any("sector_cap" in d["reasons"] for d in dropped)


# ------------------------------------------------------------------ regime + sizing
def _b(close, s20, s50):
    return {"close": close, "sma20": s20, "sma50": s50}


def test_regime_rules():
    up = {"nifty50": _b(110, 105, 100), "nifty500": _b(110, 105, 100)}
    assert regime_at(up, 70, 14, CFG)["size_mult"] == 1.0
    assert regime_at(up, 50, 14, CFG)["size_mult"] == CFG["market"]["neutral_size"]
    weak = regime_at({"nifty50": _b(95, 98, 100)}, 70, 14, CFG)
    assert weak["regime"] == "weak" and not weak["allow_new_longs"]
    assert regime_at(up, 70, 22, CFG)["size_mult"] == CFG["market"]["vix_high_size"]
    assert not regime_at(up, 70, 30, CFG)["allow_new_longs"]


def test_position_sizing():
    s = size_position(100.0, 95.0, CFG, 1.0)     # 1% of 10L = 10,000 / 5 = 2000 sh
    assert s["qty"] == 2000 and s["risk_amount"] == 10000
    s = size_position(100.0, 99.5, CFG, 1.0)     # would be 20,000 sh; capped at 20% = 2000 sh
    assert s["qty"] == 2000 and s["capped"]
    assert size_position(100.0, 95.0, CFG, 0.5)["qty"] == 1000


# ------------------------------------------------------------------ trade simulation
def _bars(rows, trail=None):
    """rows: list of (open, high, low, close); bar 0 is the signal bar."""
    df = pd.DataFrame(rows, columns=["open", "high", "low", "close"],
                      index=pd.bdate_range("2026-01-01", periods=len(rows)))
    df["ema20"] = trail if trail is not None else df["close"] * 0.9
    df["ema10"] = df["ema20"]
    return arrays(df)


PLAN = {"trigger": 100.0, "max_entry": 101.5, "stop": 95.0}


def test_sim_partial_then_trail():
    A = _bars([(98, 99, 97, 98.5), (99.5, 101, 99, 100.5), (101, 106, 100.5, 105),
               (105, 111, 104, 110), (110, 112, 108, 109)],
              trail=[0, 0, 0, 0, 109.5])
    r = simulate(A, 0, PLAN, CFG)
    assert r["status"] == "closed" and r["exit_reason"] == "trail"
    assert r["partial_taken"] and r["fill_price"] == 100.0
    # half at 110 (2R), half at 109 -> +1.9R gross, minus costs
    assert math.isclose(r["r_multiple"], 1.9 - 0.25 / 100 * 100 / 5, abs_tol=1e-3)


def test_sim_gap_above_max_entry_skipped():
    A = _bars([(98, 99, 97, 98.5), (102, 104, 101.8, 103)])
    assert simulate(A, 0, PLAN, CFG)["status"] == "skipped_gap"


def test_sim_not_triggered_and_pending():
    A = _bars([(98, 99, 97, 98.5), (98, 99.5, 97, 99)])
    assert simulate(A, 0, PLAN, CFG)["status"] == "not_triggered"
    assert simulate(_bars([(98, 99, 97, 98.5)]), 0, PLAN, CFG)["status"] == "pending"


def test_sim_stop_on_fill_day_and_gap_stop():
    A = _bars([(98, 99, 97, 98.5), (99, 100.5, 94, 95.5)])
    r = simulate(A, 0, PLAN, CFG)
    assert r["exit_reason"] == "stop" and r["r_multiple"] < -1
    A = _bars([(98, 99, 97, 98.5), (99, 100.5, 99, 100), (93, 94, 92, 93)])
    r = simulate(A, 0, PLAN, CFG)
    assert r["exit_reason"] == "gap_stop" and math.isclose(r["exit_price"], 93)


def test_sim_time_stop():
    rows = [(98, 99, 97, 98.5), (99.5, 100.5, 99, 100.2)] + [(100, 101, 99.5, 100.3)] * 9
    r = simulate(_bars(rows), 0, PLAN, CFG)
    assert r["exit_reason"] == "time_stop" and r["bars_held"] == CFG["exits"]["time_stop_days"]


# ------------------------------------------------------------------ journal + pipeline
def _universe(n):
    syms = [f"S{i}" for i in range(n)]
    return syms, pd.DataFrame({"symbol": syms, "company": [f"Co {s}" for s in syms],
                               "industry": [f"Ind{i % 6}" for i in range(n)],
                               "indexes": "nifty50"})


def _market(syms):
    data = {}
    for i, s in enumerate(syms):
        if i % 3 == 0:
            data[s] = breakout_df(seed=i + 10)
        elif i % 3 == 1:
            data[s] = pullback_df(seed=i + 10)
        else:
            data[s] = ohlc(500 * np.cumprod(1 + np.random.default_rng(i).normal(-0.001, 0.01, 321)))
    data["^NSEI"] = data["^CRSLDX"] = bench_df(321)
    data["^INDIAVIX"] = ohlc(np.full(321, 14.0))
    return data


def _cfg(tmp_path):
    cfg = copy.deepcopy(CFG)
    cfg["output"]["dir"] = str(tmp_path / "reports")
    cfg["journal"] = {"path": str(tmp_path / "journal.csv"), "state_path": str(tmp_path / "state.json")}
    cfg["universe"]["exclude_file"] = str(tmp_path / "none.csv")
    cfg["macro"]["enabled"] = False      # network; tested separately with mocks
    cfg["data"]["nse_mcp"]["enabled"] = False   # network; tested in test_nse_official.py
    cfg["news"]["enabled"] = False
    cfg["results"]["cache_dir"] = str(tmp_path / "results")
    cfg["results"]["enabled"] = False    # network; tested separately with mocks
    cfg["ownership"]["enabled"] = cfg["deals"]["enabled"] = False   # network; tested with FakeNSE
    cfg["ownership"]["cache_dir"] = str(tmp_path / "ownership")
    cfg["tracker"]["path"] = str(tmp_path / "reports" / "trades")
    cfg["tracker_wide"]["path"] = str(tmp_path / "reports" / "trades_wide")
    cfg["screen"].update(roe_cache=str(tmp_path / "fundamentals.json"), request_delay_sec=0)
    cfg["quality"].update(path=str(tmp_path / "quality.csv"), enabled=False)
    return cfg


def test_pipeline_end_to_end_and_journal(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {s: 50.0 for s in syms})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    cfg = _cfg(tmp_path)
    res = pipeline.run(cfg, with_news=False)
    assert res["session"] == END
    assert len(res["picks"]) <= cfg["selection"]["top_n"]
    assert res["picks"], "synthetic breakouts should produce picks"
    for p in res["picks"]:
        assert not p["reject_reasons"] and p["qty"] > 0 and "Buy-stop" in p["exit_plan"]
    assert (tmp_path / "reports" / f"scan_{END}.html").exists()
    j = J.load(cfg["journal"]["path"])
    assert len(j) == len(res["picks"]) and set(j["status"]) == {"pending"}

    res2 = pipeline.run(cfg, with_news=False)            # same session again
    assert res2["duplicate"]
    assert len(J.load(cfg["journal"]["path"])) == len(j)


def test_earnings_in_window_rejected(monkeypatch, tmp_path):
    syms, uni = _universe(12)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events",
                        lambda *a: [{"type": "earnings", "date": "2026-10-28"}])
    res = pipeline.run(_cfg(tmp_path), with_news=False)
    assert not res["picks"]
    assert any("earnings_in_hold_window" in r["reasons"] for r in res["rejected"])


def test_weak_market_blocks_new_longs(monkeypatch, tmp_path):
    syms, uni = _universe(12)
    data = _market(syms)
    falling = ohlc(20000 * np.cumprod(np.full(321, 0.998)))
    data["^NSEI"] = data["^CRSLDX"] = falling
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    res = pipeline.run(_cfg(tmp_path), with_news=False)
    assert res["regime"]["regime"] == "weak" and not res["picks"]
    assert "No new longs" in res["note"]


def test_journal_update_closes_trades():
    df = breakout_df()
    f = feats_for(df)
    i = len(f) - 1
    m = metrics_at(arrays(f), i, CFG, 90)
    jdf = J.add_picks(J.load("/nonexistent.csv"), [{"symbol": "X", "setup": "breakout", "score": 70,
                                                     **m, "qty": 10}], m["last_date"],
                      {"regime": "strong", "size_mult": 1})
    trig = m["trigger"]
    later = [(trig * 0.999, trig * 1.01, trig * 0.995, trig * 1.008)] + \
            [(trig * (1 + 0.02 * k), trig * (1 + 0.02 * k + 0.01), trig * (1 + 0.02 * k - 0.005),
              trig * (1 + 0.02 * k + 0.008)) for k in range(1, 12)] + \
            [(trig * 1.15, trig * 1.15, trig * 0.9, trig * 0.95)]
    ext = pd.concat([df, pd.DataFrame(later, columns=["Open", "High", "Low", "Close"],
                                      index=pd.bdate_range(df.index[-1] + pd.offsets.BDay(),
                                                           periods=len(later)))
                     .assign(Volume=2e6)])
    jdf = J.update(jdf, {"X": feats_for(ext)}, CFG)
    row = jdf.iloc[0]
    assert row["status"] == "closed" and float(row["r_multiple"]) > 0
    s = J.summary(jdf)
    assert s["overall"]["trades"] == 1 and s["overall"]["win_rate_pct"] == 100.0


def test_backtest_runs(monkeypatch, tmp_path):
    from scanner import backtest
    syms, uni = _universe(18)
    data = {}
    for i, s in enumerate(syms):   # long trending series with several bases/breakouts
        rng = np.random.default_rng(i)
        c = 100 * np.cumprod(1 + rng.normal(0.0012 if i % 2 else 0.0, 0.013, 700))
        data[s] = ohlc(c, vol=2e6 * (0.6 + rng.random(700)), seed=i)
    data["^NSEI"] = data["^CRSLDX"] = ohlc(uptrend(700, start=20000, drift=0.0006, seed=5))
    data["^INDIAVIX"] = ohlc(np.full(700, 15.0))
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    cfg = _cfg(tmp_path)
    res = backtest.run_backtest(cfg, universe=uni)
    assert res["days"] > 300
    assert "overall" in res and (tmp_path / "reports").exists()
    if res["overall"]["trades"]:
        o = res["overall"]
        assert 0 <= o["win_rate_pct"] <= 100
        assert o["avg_loss_r"] <= 0 <= o["avg_win_r"]


# ------------------------------------------------------------------ news + telegram
def test_news_parsing(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from email.utils import format_datetime
    from scanner import enrich
    pub = format_datetime(datetime.now(timezone.utc) - timedelta(hours=5))
    rss = f"""<rss><channel><item><title>Acme wins big order</title>
    <link>https://example.com/a</link><pubDate>{pub}</pubDate>
    <source url="https://x">Example News</source></item></channel></rss>""".encode()

    class R:
        content = rss
        def raise_for_status(self): pass
    monkeypatch.setattr(enrich.requests, "get", lambda *a, **k: R())
    n = enrich.fetch_news("Acme Industries Limited", "ACME", 3, 48, 5)
    assert n["has_news"] and n["fresh"]


def test_telegram_message_and_send(monkeypatch, tmp_path):
    from scanner import notify
    pick = {"symbol": "ACME", "setup": "breakout", "score": 78.5, "rs_rank": 91.0,
            "trigger": 512.3, "max_entry": 520.0, "stop": 498.0, "t1": 540.9, "qty": 120,
            "flags": ["abnormal_gap", "blue_sky"],
            "news": {"verdict": "positive", "key_headline": "Acme <wins> order & more",
                     "items": [{"title": "Acme <wins> order & more"}]}}
    result = {"session": END, "evaluated": 248, "passed_gates": 9,
              "regime": {"regime": "neutral", "breadth_pct": 52.0, "vix": 14.2, "size_mult": 0.5,
                         "benchmarks": {"nifty50": {"above_20": True, "above_50": False}}},
              "picks": [pick] * 8,
              "news_vetoed": [{"symbol": "BADCO", "headline": "SEBI order against BadCo", "reason": "x"}],
              "journal": {"overall": {"trades": 12, "win_rate_pct": 50.0, "avg_win_r": 2.1,
                                      "avg_loss_r": -0.9, "expectancy_r": 0.6}}}
    text = notify.format_summary(result, max_picks=5)
    assert "ACME" in text and "&lt;wins&gt;" in text and "3 more" in text
    assert "Journal: 12 closed" in text and "Buy &gt; 512.30" in text
    assert "BADCO</b> rejected on news" in text and "📰 🟢 positive" in text
    assert len(text) <= notify.MAX_LEN

    calls = []

    class R:
        ok = True
        status_code = 200
        def json(self): return {"ok": True}
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "1")
    monkeypatch.setattr(notify.requests, "post",
                        lambda url, **k: calls.append(url.rsplit("/", 1)[1]) or R())
    report = tmp_path / "scan.html"
    report.write_text("<html></html>")
    status = notify.send_scan(result, {"notify": {"telegram": {}}}, report)
    assert calls == ["sendMessage", "sendDocument"]
    assert status == {"sendMessage": "ok", "sendDocument": "ok"}

    class Bad:
        ok = False
        status_code = 400
        text = "{}"
        def json(self): return {"ok": False, "description": "Bad Request: chat not found"}
    monkeypatch.setattr(notify.requests, "post", lambda url, **k: Bad())
    status = notify.send_scan(result, {"notify": {"telegram": {"send_report_file": False}}})
    assert status == {"sendMessage": "error 400: Bad Request: chat not found"}


def test_telegram_skipped_without_creds(monkeypatch):
    from scanner import notify
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.setattr(notify.requests, "post", lambda *a, **k: pytest.fail("should not post"))
    assert notify._call("sendMessage", {"text": "x"}) is False


# ------------------------------------------------------------------ experiments + momentum
def test_undercut_base_flag_and_gate():
    df = breakout_df()
    m, _ = last_metrics(df)
    assert m["base_undercut"] in (True, False)
    # force the second half of the base to undercut the first half's low
    k = len(df) - 4
    df.iloc[k, df.columns.get_loc("Low")] = df["Low"].iloc[-21:-1].min() * 0.97
    m2, _ = last_metrics(df)
    assert m2["base_undercut"]
    cfg = copy.deepcopy(CFG)
    cfg["setups"]["breakout"]["reject_undercut_base"] = True
    assert "base_undercut" in evaluate(m2, cfg)["reject_reasons"]
    assert "base_undercut" not in evaluate(m2, CFG)["reject_reasons"]


def test_momentum_rank_and_leader_gate():
    from scanner.filters import momentum_rank_table
    feats = {}
    for i in range(8):
        c = 100 * np.cumprod(np.full(320, 1 + 0.0005 * i) * (1 + np.random.default_rng(i).normal(0, 0.005, 320)))
        feats[f"S{i}"] = feats_for(ohlc(c, seed=i))
    ranks = momentum_rank_table(feats, CFG).iloc[-1]
    assert ranks["S7"] == 1 and ranks["S0"] == 8
    m, _ = last_metrics(breakout_df())
    cfg = copy.deepcopy(CFG)
    cfg["rs"]["momentum_top_n"] = 3
    m["mom_rank"] = 5
    assert "not_momentum_leader" in evaluate(m, cfg)["reject_reasons"]
    m["mom_rank"] = 2
    assert "not_momentum_leader" not in evaluate(m, cfg)["reject_reasons"]


def test_momentum_rotation_math():
    """Strongest stock held; equity tracks it minus costs; regime filter moves to cash."""
    from scanner.momentum import run_momentum
    n = 700
    feats = {}
    for i in range(6):
        g = 1 + 0.0002 * i
        c = 100 * g ** np.arange(n) * (1 + np.random.default_rng(i).normal(0, 0.002, n))
        feats[f"S{i}"] = feats_for(ohlc(c, seed=i, end=END))
    bench = {"nifty50": ohlc(20000 * 1.0003 ** np.arange(n))}
    cfg = copy.deepcopy(CFG)
    cfg["momentum"].update({"top_n": 1, "exit_rank": 1, "cash_yield_pct": 0, "regime_filter": True})
    res = run_momentum(feats, bench, cfg)
    assert res["rebalances"] > 10 and res["months_in_cash_pct"] == 0
    s5 = feats["S5"]["close"]
    days = res["period"]
    ref = s5.loc[days[1]] / s5.loc[:days[0]].iloc[-1] - 1
    assert abs(res["strategy"]["total_return_pct"] / 100 - ref) < 0.03

    falling = {"nifty50": ohlc(20000 * 0.9995 ** np.arange(n))}
    cfg["momentum"]["cash_yield_pct"] = 6.0
    res2 = run_momentum(feats, falling, cfg)
    assert res2["months_in_cash_pct"] == 100
    assert 5 < res2["strategy"]["cagr_pct"] < 7


def test_experiments_end_to_end(tmp_path):
    from scanner.experiments import deep_merge, run_experiments
    assert deep_merge({"a": {"b": 1, "c": 2}}, {"a": {"b": 3}}) == {"a": {"b": 3, "c": 2}}
    syms, uni = _universe(12)
    data = {}
    for i, s in enumerate(syms):
        rng = np.random.default_rng(i)
        c = 100 * np.cumprod(1 + rng.normal(0.0012 if i % 2 else 0.0, 0.013, 700))
        data[s] = ohlc(c, vol=2e6 * (0.6 + rng.random(700)), seed=i)
    data["^NSEI"] = data["^CRSLDX"] = ohlc(uptrend(700, start=20000, drift=0.0006, seed=5))
    data["^INDIAVIX"] = ohlc(np.full(700, 15.0))
    spec = {"period": "3y",
            "breakout_variants": {"base": {}, "undercut": {"setups": {"breakout": {"reject_undercut_base": True}}}},
            "momentum_variants": {"m": {"momentum": {"top_n": 3, "exit_rank": 5}}}}
    res = run_experiments(_cfg(tmp_path), spec, universe=uni, prices=data, out_dir=str(tmp_path))
    assert set(res["breakout"]) == {"base", "undercut"}
    assert res["momentum"]["m"]["strategy"]["cagr_pct"] is not None
    md = open(res["files"]["md"]).read()
    assert "Swing variants" in md and "Monthly momentum rotation" in md and "nifty50 (buy & hold)" in md


# ------------------------------------------------------------------ extra indicators
def test_indicators_on_known_patterns():
    from scanner.indicators import adx, bb_width, macd, supertrend
    n = 300
    up = ohlc(100 * 1.004 ** np.arange(n) * (1 + np.random.default_rng(1).normal(0, 0.003, n)))
    down = ohlc(100 * 0.996 ** np.arange(n) * (1 + np.random.default_rng(2).normal(0, 0.003, n)))
    flat = ohlc(100 * (1 + np.random.default_rng(3).normal(0, 0.006, n)))
    for name, df, st, m_pos in (("up", up, 1, True), ("down", down, -1, False)):
        line, sig, hist = macd(df["Close"])
        assert (line.iloc[-1] > 0) == m_pos, name
        assert supertrend(df["High"], df["Low"], df["Close"]).iloc[-1] == st, name
    a_up = adx(up["High"], up["Low"], up["Close"]).iloc[-1]
    a_flat = adx(flat["High"], flat["Low"], flat["Close"]).iloc[-1]
    assert a_up > 25 > a_flat
    # Bollinger width shrinks when volatility shrinks
    c = pd.Series(np.r_[100 * (1 + np.random.default_rng(4).normal(0, 0.02, 200)),
                        100 * (1 + np.random.default_rng(5).normal(0, 0.003, 40))])
    w = bb_width(c)
    assert w.iloc[-1] < w.iloc[150] / 3


def test_indicator_gates_only_when_enabled():
    m, _ = last_metrics(breakout_df())
    for k in ("macd_bull", "supertrend_up", "adx", "bb_squeeze"):
        assert k in m
    base = evaluate(m, CFG)["reject_reasons"]
    assert not {"macd_not_bullish", "supertrend_down", "adx_too_low", "no_bb_squeeze"} & set(base)
    cfg = copy.deepcopy(CFG)
    cfg["indicators"].update({"require_macd_bullish": True, "require_supertrend_up": True,
                              "min_adx": 99, "require_bb_squeeze": True})
    m2 = {**m, "macd_bull": False, "supertrend_up": False, "bb_squeeze": False}
    r = evaluate(m2, cfg)["reject_reasons"]
    assert {"macd_not_bullish", "supertrend_down", "adx_too_low", "no_bb_squeeze"} <= set(r)


# ------------------------------------------------------------------ news veto
class _Resp:
    def __init__(self, payload, ok=True, status=200, text=""):
        self._p, self.ok, self.status_code, self.text = payload, ok, status, text
    def json(self):
        return self._p
    def raise_for_status(self):
        if not self.ok:
            raise __import__("requests").HTTPError(str(self.status_code))


def _news_cfg():
    cfg = copy.deepcopy(CFG)
    cfg["news"]["sources"] = {"bse": True, "google": False}
    return cfg


def test_bse_parsing_and_llm_chain(monkeypatch):
    from scanner import news
    now = datetime.now(news.IST).replace(microsecond=0)
    bse = {"Table": [{"HEADLINE": "SEBI order imposing penalty on the company", "CATEGORYNAME": "Company Update",
                      "NEWS_DT": (now - timedelta(hours=5)).isoformat()[:19], "ATTACHMENTNAME": "a.pdf"}]}
    calls = []

    def fake_get(url, **k):
        calls.append(url)
        return _Resp(bse)

    def fake_post(url, **k):
        calls.append(url)
        if "googleapis" in url:
            assert "key=" not in url and k["headers"]["x-goog-api-key"] == "g"
            return _Resp({}, ok=False, status=429, text="quota")
        return _Resp({"choices": [{"message": {"content": json.dumps(
            {"verdict": "negative", "reason": "SEBI penalty", "key_headline": "SEBI order"})}}]})
    monkeypatch.setattr(news.requests, "get", fake_get)
    monkeypatch.setattr(news.requests, "post", fake_post)
    monkeypatch.setenv("GEMINI_API_KEY", "g")
    monkeypatch.setenv("GROQ_API_KEY", "q")
    res = news.check_stock("ACME", "Acme Ltd", "INE000A01010", _news_cfg(), {"isin:INE000A01010": "500001"})
    assert res["sources"]["bse"] == "ok (1)"
    assert res["items"][0]["source"] == "BSE filing" and 4.5 < res["items"][0]["age_hours"] < 5.5
    assert res["verdict"] == "negative" and res["method"] == "groq"      # Gemini failed -> Groq


def test_keyword_fallback_without_keys(monkeypatch):
    from scanner import news
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    items = [{"title": "Board meeting intimation", "source": "BSE filing", "age_hours": 2.0},
             {"title": "Promoter offloads stake via block deal", "source": "ET", "age_hours": 3.0}]
    v = news.classify("Acme Ltd", "ACME", items, _news_cfg())
    assert v["method"] == "keywords" and v["verdict"] == "negative"
    assert len(v["llm_errors"]) == 2
    assert news.classify("Acme", "ACME", [], _news_cfg())["verdict"] == "none"


def test_pipeline_vetoes_negative_news_and_refills(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    monkeypatch.setattr(pipeline, "bse_code_map", lambda *a: {})
    cfg = _cfg(tmp_path)
    base = pipeline.run(copy.deepcopy(cfg), with_news=False)
    assert base["picks"]
    bad = base["picks"][0]["symbol"]

    def fake_check(symbol, company, isin, cfg, codes, max_age_hours=None):
        if symbol == bad:
            return {"verdict": "negative", "reason": "fraud probe", "key_headline": f"{symbol} fraud probe",
                    "method": "keywords", "items": [], "sources": {}, "keyword_alert": False}
        return {"verdict": "neutral", "reason": "", "key_headline": "", "method": "keywords",
                "items": [], "sources": {}, "keyword_alert": False}
    monkeypatch.setattr(pipeline, "check_stock", fake_check)
    cfg2 = _cfg(tmp_path / "second")
    cfg2["news"]["enabled"] = True
    cfg2["results"]["enabled"] = False
    res = pipeline.run(cfg2, with_news=True)
    syms_picked = [p["symbol"] for p in res["picks"]]
    assert bad not in syms_picked
    assert res["news_vetoed"][0]["symbol"] == bad
    assert any("negative_news" in r["reasons"] for r in res["rejected"] if r["symbol"] == bad)
    assert all(p["news"]["verdict"] == "neutral" for p in res["picks"])
    j = J.load(cfg2["journal"]["path"])
    assert set(j[j["vetoed"].map(J._is_true)]["symbol"]) == {bad}
    assert J.summary(j)["counts"].get("pending") == len(res["picks"])


def test_premarket_recheck(monkeypatch, tmp_path):
    import premarket
    cfg = _cfg(tmp_path)
    jdf = J.add_picks(J.load("/nonexistent.csv"),
                      [{"symbol": s, "company": f"{s} Ltd", "setup": "breakout", "score": 60, "trigger": 100.0,
                        "max_entry": 101.5, "stop": 95.0, "t1": 110.0, "risk_per_share": 5.0, "qty": 10}
                       for s in ("GOOD", "BAD")], "2026-10-23", {"regime": "strong", "size_mult": 1})
    J.save(jdf, cfg["journal"]["path"])
    monkeypatch.setattr(premarket, "bse_code_map", lambda *a: {})
    monkeypatch.setattr("scanner.universe._fetch_csv", lambda fname: None)     # offline: use the cached lists

    def fake_check(symbol, company, isin, cfg, codes, max_age_hours=None):
        assert max_age_hours == cfg["news"]["premarket_lookback_hours"]
        neg = symbol == "BAD"
        return {"verdict": "negative" if neg else "none", "reason": "", "method": "keywords",
                "key_headline": "BAD Ltd faces SEBI probe" if neg else "", "items": [], "sources": {},
                "keyword_alert": False}
    monkeypatch.setattr(premarket, "check_stock", fake_check)
    sent = []
    monkeypatch.setattr(premarket.notify, "_call", lambda m, d, **k: sent.append(d["text"]) or True)
    res = premarket.run(cfg, force=True)
    assert {c["symbol"]: c["verdict"] for c in res["checked"]} == {"GOOD": "none", "BAD": "negative"}
    assert "BAD: consider cancelling" in sent[0] and "GOOD" in sent[0]
    j = J.load(cfg["journal"]["path"])
    assert j.set_index("symbol").at["BAD", "premarket_news"].startswith("negative")



# ------------------------------------------------------------------ global (macro) check
def _moves(**chg):
    base = {k: 0.1 for k in ("sp500", "nasdaq", "brent", "usdinr", "nikkei", "hangseng")}
    base.update(chg)
    out = {k: {"close": 100.0, "chg1_pct": v, "chg5_pct": v, "chg1_abs": 0.0, "date": END}
           for k, v in base.items()}
    out["us10y"] = {"close": 4.2, "chg1_pct": 0.1, "chg5_pct": 0.1, "chg1_abs": 0.01, "date": END}
    return out


def test_macro_rule_levels():
    from scanner import macro as M
    assert M.rule_level(_moves(), [], CFG)[0] == "low"
    lvl, why = M.rule_level(_moves(sp500=-1.8), [], CFG)
    assert lvl == "elevated" and "S&P 500" in why[0]
    assert M.rule_level(_moves(sp500=-3.5), [], CFG)[0] == "high"            # severe
    assert M.rule_level(_moves(brent=7.0), [], CFG)[0] == "high"
    shocks = [{"title": t, "age_hours": 2} for t in ("Missile strike on port", "Oil spikes 8%",
                                                    "US slaps tariff on India", "Global selloff deepens")]
    assert M.rule_level(_moves(), shocks, CFG)[0] == "elevated"


def test_macro_assess_llm_with_rule_floor_and_apply(monkeypatch):
    from scanner import macro as M
    monkeypatch.setattr(M, "headlines", lambda cfg, h=None: ([{"title": "Fed holds rates", "age_hours": 3,
                                                               "source": "X"}], {}))
    reply = {"risk": "low", "summary": "calm", "sector_impacts": [
        {"sector": "Information Technology", "direction": "negative", "reason": "US slowdown"},
        {"sector": "Made Up Sector", "direction": "negative", "reason": "x"}]}
    monkeypatch.setattr(M, "gemini_text", lambda p, c: json.dumps(reply))
    sectors = ["Information Technology", "Oil Gas & Consumable Fuels"]
    g = M.assess(CFG, sectors, moves=_moves())
    assert g["risk"] == "low" and g["method"] == "gemini"
    assert [x["sector"] for x in g["sector_impacts"]] == ["Information Technology"]   # unknown dropped
    assert M.negative_sectors(g) == {"Information Technology": "US slowdown"}
    # numbers say high; the LLM's "low" can't override that
    g2 = M.assess(CFG, sectors, moves=_moves(sp500=-4.0))
    assert g2["risk"] == "high" and g2["llm_risk"] == "low" and g2["rule_risk"] == "high"
    reg = {"regime": "strong", "size_mult": 1.0, "allow_new_longs": True, "block_reason": ""}
    assert not M.apply(reg, g2, CFG)["allow_new_longs"]
    assert M.apply(reg, {**g, "risk": "elevated"}, CFG)["size_mult"] == CFG["macro"]["elevated_size"]
    # both LLMs fail -> rules
    monkeypatch.setattr(M, "gemini_text", lambda p, c: (_ for _ in ()).throw(RuntimeError("down")))
    monkeypatch.setattr(M, "groq_text", lambda p, c: (_ for _ in ()).throw(RuntimeError("down")))
    g3 = M.assess(CFG, sectors, moves=_moves(sp500=-1.8))
    assert g3["method"] == "rules" and g3["risk"] == "elevated"


def test_pipeline_applies_global_risk(monkeypatch, tmp_path):
    from scanner import macro as M
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    cfg = _cfg(tmp_path)
    base = pipeline.run(copy.deepcopy(cfg), with_news=False)
    hit = base["picks"][0]["industry"]
    cfg2 = _cfg(tmp_path / "g")
    cfg2["macro"]["enabled"] = True
    cfg2["news"]["enabled"] = False
    gm = {"risk": "elevated", "summary": "crude spike", "method": "gemini", "moves": _moves(brent=4.0),
          "sector_impacts": [{"sector": hit, "direction": "negative", "reason": "input costs"}]}
    monkeypatch.setattr(M, "assess", lambda cfg, sectors, **k: gm)
    res = pipeline.run(cfg2, with_news=True)
    assert res["regime"]["size_mult"] == base["regime"]["size_mult"] * CFG["macro"]["elevated_size"]
    assert all(p["industry"] != hit for p in res["picks"])
    assert any("global_sector_headwind" in r["reasons"] for r in res["rejected"])
    from scanner import notify
    text = notify.format_summary(res)
    assert "Global: 🟠 <b>ELEVATED</b>" in text and f"Headwind: {hit}" in text



# ------------------------------------------------------------------ low-vol / blend
def test_score_tables_and_sleeves():
    from scanner.momentum import score_tables, sleeves_from
    feats = {}
    for i in range(8):
        rng = np.random.default_rng(i)
        c = 100 * np.cumprod(1 + 0.0004 * i + rng.normal(0, 0.004 + 0.003 * i, 320))
        feats[f"S{i}"] = feats_for(ohlc(c, seed=i))
    t = score_tables(feats, CFG, {"momentum", "low_vol", "blend"})
    last = {k: v.iloc[-1].dropna() for k, v in t.items()}
    assert last["low_vol"].idxmax() == "S0"           # calmest stock ranks first on low-vol
    assert set(last["blend"].index) == set(last["momentum"].index)
    sl = sleeves_from({**CFG["momentum"], "sleeves": [{"score": "momentum", "weight": 3},
                                                      {"score": "low_vol", "weight": 1, "regime_filter": False}]})
    assert [round(x["weight"], 2) for x in sl] == [0.75, 0.25]
    assert sl[1]["regime_filter"] is False and sl[0]["regime_filter"] is CFG["momentum"]["regime_filter"]


def test_sleeves_portfolio_runs_and_lowvol_sleeve_stays_invested():
    from scanner.momentum import run_momentum
    n = 700
    feats = {}
    for i in range(12):
        rng = np.random.default_rng(i)
        c = 100 * np.cumprod(1 + 0.0003 * (i % 4) + rng.normal(0, 0.005 + 0.002 * i, n))
        feats[f"S{i}"] = feats_for(ohlc(c, seed=i, end=END))
    falling = {"nifty50": ohlc(20000 * 0.9995 ** np.arange(n))}   # always below 200 DMA
    cfg = copy.deepcopy(CFG)
    cfg["momentum"].update({"top_n": 4, "exit_rank": 6, "sleeves": [
        {"score": "momentum", "weight": 0.5}, {"score": "low_vol", "weight": 0.5, "regime_filter": False}]})
    res = run_momentum(feats, falling, cfg)
    assert res["months_in_cash_pct"] == 0          # low-vol sleeve never goes to cash
    assert res["strategy"]["cagr_pct"] is not None


# ------------------------------------------------------------------ small caps
def test_smallcap_liquidity_is_stricter():
    from scanner.filters import liquidity_requirements, set_liquidity
    uni = pd.DataFrame({"symbol": ["BIG", "SMALL"], "indexes": ["nifty50", "niftysmallcap250"]})
    req = liquidity_requirements(uni, CFG)
    assert req["BIG"] == (CFG["gates"]["min_median_turnover_cr"], CFG["gates"]["min_avg_volume"])
    assert req["SMALL"] == (25.0, 300000.0)
    df = breakout_df()                       # ~2M shares x ~Rs 500 = ~Rs 100 Cr/day: passes both
    f = feats_for(df)
    set_liquidity({"SMALL": f}, {"SMALL": (500.0, 300000.0)})   # demand Rs 500 Cr/day
    m = metrics_at(arrays(f), len(f) - 1, CFG, 90)
    assert "low_turnover" in evaluate(m, CFG)["reject_reasons"]


# ------------------------------------------------------------------ stale data
def test_expected_session_calendar():
    from scanner.market_calendar import IST, expected_session
    at = lambda s: datetime.fromisoformat(s).replace(tzinfo=IST)
    assert expected_session(CFG, at("2026-10-27T03:00")).isoformat() == "2026-10-26"   # Tue 3 AM -> Mon
    assert expected_session(CFG, at("2026-10-24T03:00")).isoformat() == "2026-10-23"   # Sat -> Fri
    assert expected_session(CFG, at("2026-10-26T03:00")).isoformat() == "2026-10-23"   # Mon 3 AM -> Fri
    assert expected_session(CFG, at("2026-10-21T03:00")).isoformat() == "2026-10-19"   # Dussehra Tue 20
    assert expected_session(CFG, at("2026-10-26T17:00")).isoformat() == "2026-10-26"   # after close


def test_stale_data_sends_one_warning(monkeypatch, tmp_path):
    import run_scan
    cfg = _cfg(tmp_path)
    J.mark_session(cfg["journal"]["state_path"], "2026-10-23")
    fake = {"session": "2026-10-23", "duplicate": True,
            "stale": {"session": "2026-10-23", "expected": "2026-10-26"}}
    monkeypatch.setattr(run_scan, "run", lambda *a, **k: dict(fake))
    sent = []
    monkeypatch.setattr(run_scan.notify, "_call",
                        lambda m, d, **k: sent.append(d["text"]) or run_scan.notify.LAST.update({m: "ok"}) or True)
    r1 = run_scan.scan_and_notify(cfg)
    r2 = run_scan.scan_and_notify(cfg)          # backup run, data still behind: no second warning
    assert len(sent) == 1 and "price data is behind" in sent[0]
    assert r1["notify"]["sendMessage"].startswith("stale-data warning")
    assert r2["notify"]["sendMessage"].startswith("skipped: data still behind")
    # duplicate but NOT stale (already alerted this session): stays silent
    monkeypatch.setattr(run_scan, "run", lambda *a, **k: {"session": "2026-10-26", "duplicate": True, "stale": None})
    r3 = run_scan.scan_and_notify(cfg)
    assert len(sent) == 1 and r3["notify"]["sendMessage"].startswith("skipped: session already alerted")


# ------------------------------------------------------------------ quarterly results
XBRL_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:in-bse-fin="http://www.bseindia.com/xbrl/fin/2020-03-31/in-bse-fin" xmlns:xbrldi="http://xbrl.org/2006/xbrldi">
<xbrli:context id="OneD"><xbrli:entity><xbrli:identifier scheme="x">ACME</xbrli:identifier></xbrli:entity>
<xbrli:period><xbrli:startDate>2026-07-01</xbrli:startDate><xbrli:endDate>2026-09-30</xbrli:endDate></xbrli:period></xbrli:context>
<xbrli:context id="Seg1"><xbrli:entity><xbrli:identifier scheme="x">ACME</xbrli:identifier><xbrli:segment><xbrldi:explicitMember dimension="a">b</xbrldi:explicitMember></xbrli:segment></xbrli:entity>
<xbrli:period><xbrli:startDate>2026-07-01</xbrli:startDate><xbrli:endDate>2026-09-30</xbrli:endDate></xbrli:period></xbrli:context>
<xbrli:context id="HalfYear"><xbrli:entity><xbrli:identifier scheme="x">ACME</xbrli:identifier></xbrli:entity>
<xbrli:period><xbrli:startDate>2026-04-01</xbrli:startDate><xbrli:endDate>2026-09-30</xbrli:endDate></xbrli:period></xbrli:context>
<in-bse-fin:RevenueFromOperations contextRef="OneD" unitRef="INR" decimals="-5">{rev}</in-bse-fin:RevenueFromOperations>
<in-bse-fin:RevenueFromOperations contextRef="Seg1" unitRef="INR" decimals="-5">999</in-bse-fin:RevenueFromOperations>
<in-bse-fin:RevenueFromOperations contextRef="HalfYear" unitRef="INR" decimals="-5">888</in-bse-fin:RevenueFromOperations>
<in-bse-fin:ProfitLossForPeriod contextRef="OneD" unitRef="INR" decimals="-5">{np}</in-bse-fin:ProfitLossForPeriod>
<in-bse-fin:ProfitBeforeTax contextRef="OneD" unitRef="INR" decimals="-5">{pbt}</in-bse-fin:ProfitBeforeTax>
<in-bse-fin:FinanceCosts contextRef="OneD" unitRef="INR" decimals="-5">1000000000</in-bse-fin:FinanceCosts>
<in-bse-fin:DepreciationDepletionAndAmortisationExpense contextRef="OneD" unitRef="INR" decimals="-5">2000000000</in-bse-fin:DepreciationDepletionAndAmortisationExpense>
<in-bse-fin:OtherIncome contextRef="OneD" unitRef="INR" decimals="-5">500000000</in-bse-fin:OtherIncome>
</xbrli:xbrl>"""


def test_parse_xbrl_picks_quarter_totals_only():
    from datetime import date
    from scanner.results import parse_xbrl
    x = XBRL_SAMPLE.format(rev=100000000000, np=12000000000, pbt=16000000000)
    m = parse_xbrl(x, date(2026, 7, 1), date(2026, 9, 30))
    assert m["revenue"] == 1e11 and m["net_profit"] == 1.2e10   # not the segment or half-year values
    assert "RevenueFromOperations" in m["_tags"]


def test_pick_filings_and_snapshot(monkeypatch, tmp_path):
    from scanner import results as R

    def row(frm, to, cons, seq, url):
        return {"period": "Quarterly", "fromDate": frm, "toDate": to, "xbrl": url, "seqNumber": seq,
                "consolidated": "Consolidated" if cons else "Non-Consolidated",
                "filingDate": "20-Oct-2026 18:00", "audited": "Un-Audited"}
    rows = [row("01-Apr-2026", "30-Jun-2026", True, "2", "u_prev"),
            row("01-Jul-2026", "30-Sep-2026", False, "3", "u_latest_sa"),
            row("01-Jul-2026", "30-Sep-2026", True, "4", "u_latest"),
            row("01-Jul-2025", "30-Sep-2025", True, "1", "u_yago"),
            row("01-Apr-2026", "30-Sep-2026", True, "5", "u_halfyear")]          # 6-month filing ignored
    sel = R.pick_filings(rows)
    assert sel["basis"] == "consolidated"
    assert (sel["latest"]["xbrl"], sel["prev"]["xbrl"], sel["year_ago"]["xbrl"]) == ("u_latest", "u_prev", "u_yago")
    docs = {"u_latest": XBRL_SAMPLE.format(rev=110e9, np=13.2e9, pbt=17e9),
            "u_yago": XBRL_SAMPLE.format(rev=100e9, np=12e9, pbt=16e9).replace("2026-07-01", "2025-07-01").replace("2026-09-30", "2025-09-30").replace("2026-04-01", "2025-04-01"),
            "u_prev": XBRL_SAMPLE.format(rev=105e9, np=11e9, pbt=15e9).replace("2026-07-01", "2026-04-01").replace("2026-09-30", "2026-06-30")}

    class Fake:
        calls = 0
        def json(self, path):
            return {"data": [], "totalCount": 0} if "integrated" in path else rows
        def get(self, url):
            Fake.calls += 1
            class Resp:
                content = docs[url].encode()
            return Resp()
    s = R.snapshot(Fake(), "ACME", str(tmp_path))
    assert s["quarter"] == "Q2 FY27" and s["basis"] == "consolidated"
    assert s["revenue_cr"] == 11000.0 and s["revenue_yoy_pct"] == 10.0 and s["profit_yoy_pct"] == 10.0
    assert s["revenue_qoq_pct"] == round((110 / 105 - 1) * 100, 1)
    assert s["op_margin_pct"] == round((17e9 + 1e9 + 2e9 - 0.5e9) / 110e9 * 100, 1)
    n = Fake.calls
    R.snapshot(Fake(), "ACME", str(tmp_path))         # same filing -> cached, no XBRL downloads
    assert Fake.calls == n
    assert "Q2 FY27 · Rev +10% YoY · PAT +10% YoY" in R.summary_line(s)



def test_normalize_integrated_rows():
    from scanner.results import normalize_integrated, pick_filings
    rows = [{"qe_Date": "30-SEP-2026", "consolidated": "Consolidated", "xbrl": "https://x/a.xml",
             "seq_Id": "9", "broadcast_Date": "08-Oct-2026 16:00:00"},
            {"qe_Date": "30-SEP-2026", "consolidated": "Standalone", "xbrl": "https://x/b.xml", "seq_Id": "8"},
            {"qe_Date": "30-JUN-2026", "consolidated": "Consolidated", "xbrl": "https://nsearchives/corporate/null"},
            {"qe_Date": "30-SEP-2025", "consolidated": "Consolidated", "xbrl": "https://x/c.xml", "seq_Id": "2"}]
    n = normalize_integrated(rows)
    assert [r["xbrl"] for r in n] == ["https://x/a.xml", "https://x/b.xml", "https://x/c.xml"]
    assert n[0]["fromDate"] == "01-Jul-2026" and n[0]["toDate"] == "30-Sep-2026"
    sel = pick_filings(n)
    assert sel["latest"]["xbrl"] == "https://x/a.xml" and sel["year_ago"]["xbrl"] == "https://x/c.xml"
    assert sel["prev"] is None



def test_pipeline_uses_nse_results_calendar_and_snapshot(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    base = pipeline.run(_cfg(tmp_path), with_news=False)
    first = base["picks"][0]["symbol"]

    class FakeClient:
        def __init__(self, **k):
            pass
    monkeypatch.setattr(pipeline, "NSEClient", FakeClient)
    monkeypatch.setattr(pipeline, "results_calendar", lambda c: {first: ["2026-10-29"], "S1": ["2026-12-20"]})
    snap = {"source": "nse", "quarter": "Q2 FY27", "filed": "2026-10-10", "revenue_yoy_pct": 12.0,
            "profit_yoy_pct": -15.0, "op_margin_pct": 20.0, "op_margin_year_ago_pct": 21.0, "loss": False}
    monkeypatch.setattr(pipeline, "get_snapshot", lambda c, sym, cfg: dict(snap))
    cfg_b = _cfg(tmp_path / "b")
    cfg_b["results"]["enabled"] = True
    res = pipeline.run(cfg_b, with_news=True)
    assert first not in [p["symbol"] for p in res["picks"]]              # results due in 6 days
    assert any("earnings_in_hold_window" in r["reasons"] for r in res["rejected"] if r["symbol"] == first)
    p = res["picks"][0]
    assert p["results_line"].startswith("Q2 FY27 · Rev +12% YoY · PAT -15% YoY")
    assert "profit_down_yoy" in p["flags"] and "results_just_out" not in p["flags"]
    from scanner import notify
    assert "📊 Q2 FY27" in notify.format_summary(res)



def test_live_scan_ignores_todays_partial_bar(monkeypatch, tmp_path):
    """A run during market hours must not treat today's half-finished bar as a session."""
    import datetime as dt
    syms, uni = _universe(12)
    data = _market(syms)                       # bars end 2026-10-23
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    monkeypatch.setattr(pipeline, "expected_session", lambda cfg: dt.date(2026, 10, 22))  # 23rd still trading
    res = pipeline.run(_cfg(tmp_path), with_news=False)
    assert res["session"] == "2026-10-22" and not res["stale"]


def test_premarket_stands_down_when_late_or_repeated(tmp_path):
    import premarket
    from scanner.market_calendar import IST
    cfg = _cfg(tmp_path)
    late = datetime(2026, 10, 28, 14, 30, tzinfo=IST)
    assert "too late" in premarket.run(cfg, now=late)["note"]
    holiday = datetime(2026, 11, 10, 8, 20, tzinfo=IST)     # Diwali Balipratipada
    assert premarket.run(cfg, now=holiday)["note"] == "market closed today"
    J.write_state(cfg["journal"]["state_path"], premarket_done_for="2026-10-28")
    early = datetime(2026, 10, 28, 8, 20, tzinfo=IST)
    assert premarket.run(cfg, now=early)["note"] == "already checked today"


# ------------------------------------------------------------------ holdings news
def _holdings_cfg(tmp_path):
    cfg = copy.deepcopy(CFG)
    f = tmp_path / "holdings.csv"
    f.write_text('symbol,company,kind,query\nACME,Acme Industries,stock,\n'
                 'BADCO,Bad Co,stock,\nQUIET,Quiet Ltd,stock,\nSILV,Silver price,etf,"silver price"\n')
    cfg["holdings_news"].update(file=str(f), state_path=str(tmp_path / "state.json"))
    cfg["news"]["sources"]["bse"] = False
    cfg["ownership"]["enabled"] = cfg["deals"]["enabled"] = False
    return cfg


def _fake_news(monkeypatch):
    from scanner import holdings as H
    news = {"Acme Industries": "Acme Industries profit jumps 40%, record order book",
            "Bad Co": "SEBI show-cause notice to Bad Co promoters",
            "silver price": "Silver prices slump 5% on strong dollar"}
    seen_queries = []

    def fake_fetch(company, symbol, days, fresh, max_items, query=None):
        seen_queries.append(query)
        t = news.get(query or company)
        items = [{"title": t, "source": "Test", "link": f"https://example.com/{symbol}",
                  "published": "", "age_hours": 3.0}] if t else []
        return {"items": items}

    def fake_llm(prompt, cfg):
        bad = "notice to Bad Co" in prompt
        if bad or "Silver prices slump" in prompt:
            line = "SEBI show-cause notice to Bad Co promoters" if bad else \
                "Silver prices slump 5% on strong dollar"
            return json.dumps({"verdict": "negative", "reason": "bad for holders", "key_headline": line})
        return json.dumps({"verdict": "positive", "reason": "strong results",
                           "key_headline": "Acme Industries profit jumps 40%, record order book"})
    monkeypatch.setattr(H, "fetch_news", fake_fetch)
    monkeypatch.setattr(H, "gemini_text", fake_llm)
    return seen_queries


def test_holdings_news_tags_and_dedupes(monkeypatch, tmp_path):
    from scanner import holdings as H
    cfg = _holdings_cfg(tmp_path)
    queries = _fake_news(monkeypatch)
    sent = []
    now = datetime(2026, 11, 10, 7, 35)   # a Tuesday
    res = H.run(cfg, now, send=lambda t: sent.append(t) or True)
    by = {r["symbol"]: r for r in res["results"]}
    assert by["ACME"]["verdict"] == "positive" and by["BADCO"]["verdict"] == "negative"
    assert by["SILV"]["verdict"] == "negative" and by["QUIET"]["verdict"] == "none"
    assert "silver price" in queries                       # ETF uses its own query
    assert res["lookback_hours"] == cfg["holdings_news"]["lookback_hours"]
    text = "\n".join(sent)
    assert text.index("Negative") < text.index("Positive")   # bad news first
    assert "🔴 <b>BADCO</b>" in text and "🟢 <b>ACME</b>" in text
    assert 'href="https://example.com/ACME"' in text and "QUIET" in text

    sent.clear()                                            # second run: same news, nothing new
    res2 = H.run(cfg, now, send=lambda t: sent.append(t) or True)
    assert all(r["already_sent"] for r in res2["results"] if r["verdict"] != "none")
    assert "No material new news" in sent[0]


def test_holdings_news_dry_run_remembers_nothing(monkeypatch, tmp_path):
    from scanner import holdings as H
    cfg = _holdings_cfg(tmp_path)
    _fake_news(monkeypatch)
    H.run(cfg, datetime(2026, 11, 9, 7, 35), send=None)     # Monday: weekend lookback
    assert not (tmp_path / "state.json").exists()
    res = H.run(cfg, datetime(2026, 11, 9, 7, 35), send=None)
    assert res["lookback_hours"] == cfg["holdings_news"]["monday_lookback_hours"]
    assert not any(r["already_sent"] for r in res["results"])


def test_holdings_news_falls_back_to_keywords(monkeypatch, tmp_path):
    from scanner import holdings as H
    cfg = _holdings_cfg(tmp_path)
    _fake_news(monkeypatch)
    def boom(prompt, cfg):
        raise RuntimeError("no key")
    monkeypatch.setattr(H, "gemini_text", boom)
    monkeypatch.setattr(H, "groq_text", boom)
    res = H.run(cfg, datetime(2026, 11, 10, 7, 35), send=None)
    by = {r["symbol"]: r for r in res["results"]}
    assert by["BADCO"]["verdict"] == "negative" and by["BADCO"]["method"] == "keywords"
    assert by["ACME"]["verdict"] == "positive"


def test_holdings_file_in_repo_loads():
    from scanner.holdings import load_holdings
    h = load_holdings(CFG["holdings_news"]["file"])
    syms = {x["symbol"] for x in h}
    assert {"M&M", "WAAREEENER", "SILVERBEES/SILVERIETF", "MON100"} <= syms
    assert all(x["query"] for x in h if x["kind"] == "etf")


def test_holdings_news_reports_fetch_failure(monkeypatch, tmp_path):
    from scanner import holdings as H
    cfg = _holdings_cfg(tmp_path)
    monkeypatch.setattr(H, "fetch_news", lambda *a, **k: {"items": [], "error": "403"})
    res = H.run(cfg, datetime(2026, 11, 10, 7, 35), send=None)
    assert "Couldn't fetch any news" in res["messages"][0]
    assert "No material new news" not in res["messages"][0]


# ------------------------------------------------------------------ ownership + deals
def _shp_xml(promoter, fii, dii, mf, pledge=None):
    """Minimal shareholding-pattern XBRL in NSE's real tag/context format (fractions of 1)."""
    t = lambda tag, ctx, v: f'<in-bse-shp:{tag} contextRef="{ctx}" unitRef="pure" decimals="4">{v}</in-bse-shp:{tag}>'
    P = "ShareholdingAsAPercentageOfTotalNumberOfShares"
    body = [t(P, "ShareholdingOfPromoterAndPromoterGroup_ContextI", promoter / 100),
            t(P, "InstitutionsForeign_ContextI", fii / 100), t(P, "InstitutionsDomestic_ContextI", dii / 100),
            t(P, "MutualFundsOrUTI_ContextI", mf / 100), t(P, "MutualFundsOrUTI_Context15", 0.0146)]
    if pledge is not None:
        body.append(t("EncumberedShareUnderPledgedAsPercentageOfTotalNumberOfShares",
                      "ShareholdingOfPromoterAndPromoterGroup_ContextI", pledge / 100))
    return "<xbrli:xbrl>" + "".join(body) + "</xbrli:xbrl>"


class FakeNSE:
    """Stands in for NSEClient: shareholding master + XBRL files + deals API."""
    def __init__(self, filings, deals=None):
        self.filings, self.deals, self.xbrl_gets = filings, deals or {}, 0

    def json(self, path):
        if "share-holdings-master" in path:
            from urllib.parse import unquote
            raw = path.split("symbol=")[1]
            assert "&" not in raw, "symbol must be URL-encoded (M&M)"
            sym = unquote(raw)
            return [{"date": d, "broadcastDate": b, "xbrl": f"https://x/{sym}_{d}_{b}.xml", "pr_and_prgrp": "1"}
                    for d, b, _ in self.filings.get(sym, [])]
        if "bulk-block-short-deals" in path:
            return {"data": self.deals.get("block" if "block_deals" in path else "bulk", [])}
        raise AssertionError(path)

    def get(self, url):
        self.xbrl_gets += 1
        for sym, rows in self.filings.items():
            for d, b, xml in rows:
                if url == f"https://x/{sym}_{d}_{b}.xml":
                    return type("R", (), {"text": xml})()
        raise AssertionError(url)


def _deal(sym, client, side, qty, price, day="06-NOV-2026"):
    return {"BD_DT_DATE": day, "BD_SYMBOL": sym, "BD_CLIENT_NAME": client, "BD_BUY_SELL": side,
            "BD_QTY_TRD": qty, "BD_TP_WATP": price}


def test_parse_shp_xbrl_reads_holdings_and_pledge():
    from scanner.ownership import parse_shp_xbrl
    r = parse_shp_xbrl(_shp_xml(40.17, 19.43, 27.17, 21.4, pledge=16.47))
    assert r == {"promoter": 40.17, "fii": 19.43, "dii": 27.17, "mf": 21.4, "pledge": 16.47}
    assert parse_shp_xbrl(_shp_xml(40, 19, 27, 21))["pledge"] == 0.0    # no pledge tag -> 0


def test_shareholding_uses_latest_revision_and_caches(tmp_path):
    from scanner.ownership import shareholding
    fake = FakeNSE({"ACME": [
        ("30-JUN-2026", "17-JUL-2026 15:05:32", _shp_xml(50.0, 10.0, 20.0, 8.0)),
        ("30-SEP-2026", "08-OCT-2026 17:07:27", _shp_xml(49.0, 11.0, 20.0, 9.0)),
        ("30-SEP-2026", "20-OCT-2026 10:00:00", _shp_xml(51.0, 12.0, 20.0, 9.5)),   # revised filing
        ("31-MAR-2026", "15-APR-2026 10:00:00", _shp_xml(52.0, 9.0, 20.0, 7.0))]})
    sh = shareholding(fake, "ACME", str(tmp_path))
    assert (sh["quarter"], sh["prev_quarter"]) == ("Q2 FY27", "Q1 FY27")
    assert sh["latest"]["promoter"] == 51.0 and sh["change"]["fii"] == 2.0 and sh["change"]["mf"] == 1.5
    n = fake.xbrl_gets
    shareholding(fake, "ACME", str(tmp_path))
    assert fake.xbrl_gets == n                                            # second run reads the cache


def test_score_ownership_directions():
    from scanner.ownership import score_ownership
    cfg = copy.deepcopy(CFG)
    def sh(prev, latest):
        keys = ("promoter", "fii", "dii", "mf", "pledge")
        p, l = dict(zip(keys, prev)), dict(zip(keys, latest))
        return {"quarter": "Q2 FY27", "prev_quarter": "Q1 FY27", "prev": p, "latest": l,
                "change": {k: round(l[k] - p[k], 2) for k in keys}}
    up = score_ownership(sh((40, 18, 25, 20, 0), (41, 19, 25, 21, 0)), cfg)
    assert up["verdict"] == "positive" and any("Promoter" in r for r in up["reasons"])
    down = score_ownership(sh((40, 18, 25, 20, 0), (40, 16, 25, 18, 0)), cfg)
    assert down["verdict"] == "negative" and len(down["reasons"]) == 2
    pledged = score_ownership(sh((40, 18, 25, 20, 5), (40, 18, 25, 20, 12)), cfg)
    assert pledged["verdict"] == "negative" and "pledge" in pledged["reasons"][0]
    released = score_ownership(sh((40, 18, 25, 20, 12), (40, 18, 25, 20, 5)), cfg)
    assert released["verdict"] == "positive"
    tiny = score_ownership(sh((40, 18, 25, 20, 0), (40.1, 18.2, 25, 20.3, 0)), cfg)
    assert tiny["verdict"] == "neutral" and not tiny["reasons"]
    assert score_ownership({"error": "x"}, cfg)["verdict"] == "none"


def test_score_deals_nets_clients_and_ignores_churn():
    from scanner.ownership import fetch_deals, score_deals
    fake = FakeNSE({}, {"bulk": [_deal("ACME", "TRADER ONE", "BUY", 189020, 40.9),
                                 _deal("ACME", "TRADER ONE", "SELL", 189020, 39.1),      # churn
                                 _deal("ACME", "BIG FUND", "BUY", 500000, 500)],          # ₹25 cr
                        "block": [_deal("BADCO", "PROMOTER CO", "SELL", 5000000, 501),   # ₹250 cr
                                  _deal("BADCO", "SOME MF", "BUY", 100000, 501),
                                  _deal("SMALL", "X", "BUY", 1000, 100)]})
    from datetime import date
    rows = fetch_deals(fake, date(2026, 11, 1), date(2026, 11, 7))
    assert len(rows) == 6 and rows[0]["date"] == "2026-11-06"
    by = {}
    for r in rows:
        by.setdefault(r["symbol"], []).append(r)
    cfg = copy.deepcopy(CFG)
    acme = score_deals(by["ACME"], cfg)
    assert acme["verdict"] == "positive" and acme["net_cr"] == 25.0
    assert len(acme["lines"]) == 1 and "Big Fund bought" in acme["lines"][0]
    bad = score_deals(by["BADCO"], cfg)
    assert bad["verdict"] == "negative" and bad["net_cr"] < -200
    assert score_deals(by["SMALL"], cfg)["verdict"] == "neutral"            # ₹0.01 cr, below threshold
    assert score_deals([], cfg)["verdict"] == "none"


def test_holdings_digest_includes_ownership_and_deals(monkeypatch, tmp_path):
    from scanner import holdings as H
    cfg = _holdings_cfg(tmp_path)
    cfg["ownership"].update(enabled=True, cache_dir=str(tmp_path / "own"))
    cfg["deals"]["enabled"] = True
    _fake_news(monkeypatch)
    fake = FakeNSE({"ACME": [("30-JUN-2026", "17-JUL-2026 10:00:00", _shp_xml(50, 10, 20, 8)),
                             ("30-SEP-2026", "08-OCT-2026 10:00:00", _shp_xml(50, 12, 20, 9))],
                    "BADCO": [("30-JUN-2026", "17-JUL-2026 10:00:00", _shp_xml(60, 10, 20, 8, pledge=2)),
                              ("30-SEP-2026", "08-OCT-2026 10:00:00", _shp_xml(58, 10, 20, 8, pledge=9))]},
                   {"block": [_deal("BADCO", "PROMOTER CO", "SELL", 5000000, 501)]})
    monkeypatch.setattr(H, "NSEClient", lambda **k: fake)
    sent = []
    now = datetime(2026, 11, 10, 7, 35)
    res = H.run(cfg, now, send=lambda t: sent.append(t) or True)
    rows = {(r["symbol"], r.get("label")): r for r in res["results"]}
    assert rows[("ACME", "Ownership")]["verdict"] == "positive"
    assert rows[("BADCO", "Ownership")]["verdict"] == "negative"
    assert rows[("BADCO", "Deals")]["verdict"] == "negative"
    text = "\n".join(sent)
    assert "🟢 <b>ACME</b> · Ownership: FII 10.00% → 12.00% (+2.00pp)" in text
    assert "🔴 <b>BADCO</b> · Deals: Net selling ₹250.5 cr" in text
    assert "Promoter pledge 2.0% → 9.0%" in text
    sent.clear()                                         # same quarter, same deals -> not repeated
    res2 = H.run(cfg, now, send=lambda t: sent.append(t) or True)
    assert all(r["already_sent"] for r in res2["results"] if r.get("label"))
    assert "Ownership" not in sent[0] and "Deals" not in sent[0]


def test_scan_annotate_flags_and_rendering(tmp_path):
    from datetime import date
    from scanner import notify, report
    from scanner.ownership import annotate
    cfg = copy.deepcopy(CFG)
    cfg["ownership"]["cache_dir"] = str(tmp_path)
    fake = FakeNSE({"ACME": [("30-JUN-2026", "17-JUL-2026 10:00:00", _shp_xml(50, 10, 20, 8)),
                             ("30-SEP-2026", "08-OCT-2026 10:00:00", _shp_xml(51, 12, 20, 9))]},
                   {"bulk": [_deal("ACME", "BIG FUND", "BUY", 500000, 500)]})
    p = {"symbol": "ACME", "flags": ["earnings_soon"]}
    annotate([p], fake, cfg, date(2026, 11, 9))
    assert {"ownership_up", "deals_buying", "earnings_soon"} <= set(p["flags"])
    assert p["ownership"]["verdict"] == "positive" and p["deals"]["net_cr"] == 25.0
    fake.filings["M&M"] = fake.filings["ACME"]
    mm = {"symbol": "M&M", "flags": []}
    annotate([mm], fake, cfg, date(2026, 11, 9))           # '&' must be encoded in the URL
    assert mm["ownership"]["verdict"] == "positive"
    broken = {"symbol": "NOPE", "flags": []}
    annotate([broken], fake, cfg, date(2026, 11, 9))       # unknown symbol: no crash, no flags
    assert broken["flags"] == []
    from scanner.ownership import GOOD_FLAGS
    assert {"ownership_up", "deals_buying"} == GOOD_FLAGS


def test_pipeline_flags_ownership_green_in_telegram_and_report(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    base = pipeline.run(_cfg(tmp_path / "base"), with_news=False)
    first = base["picks"][0]["symbol"]
    cfg = _cfg(tmp_path)
    cfg["ownership"]["enabled"] = cfg["deals"]["enabled"] = True
    fake = FakeNSE({first: [("30-JUN-2026", "17-JUL-2026 10:00:00", _shp_xml(50, 10, 20, 8)),
                            ("30-SEP-2026", "08-OCT-2026 10:00:00", _shp_xml(51, 12, 20, 9))]},
                   {"bulk": [_deal(first, "BIG FUND", "BUY", 500000, 500)]})
    monkeypatch.setattr(pipeline, "NSEClient", lambda **k: fake)
    res = pipeline.run(cfg, with_news=True)
    p = next(x for x in res["picks"] if x["symbol"] == first)
    assert {"ownership_up", "deals_buying"} <= set(p["flags"])
    assert [x["symbol"] for x in res["picks"]] == [x["symbol"] for x in base["picks"]]   # flags only
    from scanner import notify
    text = notify.format_summary(res, max_picks=10)
    assert "🟢 ownership_up, deals_buying" in text
    html_out = (tmp_path / "reports").rglob("*.html")
    page = "".join(f.read_text() for f in html_out)
    assert "class='flag good'>ownership_up" in page and "Big Fund bought" in page


# ------------------------------------------------------------------ holdings news robustness
def test_holdings_news_only_new_headlines_reach_the_llm(monkeypatch, tmp_path):
    from scanner import holdings as H
    cfg = _holdings_cfg(tmp_path)
    titles = {"Acme Industries": ["Acme profit jumps 40% - Mint"]}
    prompts = []

    def fake_fetch(company, symbol, days, fresh, max_items, query=None):
        return {"items": [{"title": t, "source": "T", "link": f"https://e.com/{k}", "published": "",
                           "age_hours": 2.0} for k, t in enumerate(titles.get(company, []))]}

    def fake_llm(prompt, cfg):
        prompts.append(prompt)
        repeat = "Already covered" in prompt
        return json.dumps({"verdict": "neutral" if repeat else "positive", "reason": "r",
                           "key_headline": "Acme profit jumps 40% - Mint"})
    monkeypatch.setattr(H, "fetch_news", fake_fetch)
    monkeypatch.setattr(H, "gemini_text", fake_llm)
    send = lambda t: True
    r1 = H.run(cfg, datetime(2026, 11, 10, 7, 35), send=send)
    assert {r["symbol"]: r["verdict"] for r in r1["results"]}["ACME"] == "positive"

    # evening: same story, now also under another outlet's headline -> only the new line is numbered,
    # the old one is passed as "already covered", and the story is not flagged again
    titles["Acme Industries"] = ["Acme profit jumps 40% - Economic Times",        # same title, new outlet
                                 "Acme Q2: profit up 40% on record orders - Moneycontrol"]
    prompts.clear()
    r2 = H.run(cfg, datetime(2026, 11, 10, 18, 5), send=send)
    acme = next(r for r in r2["results"] if r["symbol"] == "ACME")
    assert acme["new_items"] == 1 and acme["verdict"] == "neutral"
    assert "1. [T, 2.0h ago] Acme Q2: profit up 40%" in prompts[0]
    assert "- Acme profit jumps 40% - Economic Times" in prompts[0] and "2. [" not in prompts[0]

    # next morning: nothing new at all -> no LLM call, nothing flagged
    prompts.clear()
    r3 = H.run(cfg, datetime(2026, 11, 11, 7, 35), send=send)
    assert not prompts and all(r["verdict"] == "none" for r in r3["results"])


def test_holdings_news_slot_guard(monkeypatch, tmp_path):
    from scanner import holdings as H
    cfg = _holdings_cfg(tmp_path)
    _fake_news(monkeypatch)
    sent = []
    send = lambda t: sent.append(t) or True
    assert H._slot(datetime(2026, 11, 10, 7, 35)).endswith("-am")
    assert H._slot(datetime(2026, 11, 10, 15, 19)).endswith("-mid")      # a very late morning run
    assert H._slot(datetime(2026, 11, 10, 18, 5)).endswith("-pm")
    H.run(cfg, datetime(2026, 11, 10, 18, 5), send=send, slot_guard=True)
    n = len(sent)
    backup = H.run(cfg, datetime(2026, 11, 10, 18, 35), send=send, slot_guard=True)   # backup schedule
    assert backup["skipped"] and len(sent) == n
    manual = H.run(cfg, datetime(2026, 11, 10, 18, 40), send=send)                   # manual run: always
    assert not manual["skipped"] and len(sent) > n
    nxt = H.run(cfg, datetime(2026, 11, 11, 7, 35), send=send, slot_guard=True)      # next slot runs
    assert not nxt["skipped"]
    # a failed send does not mark the slot, so the backup retries
    (tmp_path / "f").mkdir()
    cfg2 = _holdings_cfg(tmp_path / "f")
    H.run(cfg2, datetime(2026, 11, 10, 7, 35), send=lambda t: False, slot_guard=True)
    assert not H.run(cfg2, datetime(2026, 11, 10, 8, 5), send=send, slot_guard=True)["skipped"]


def test_holdings_state_reads_old_format(tmp_path):
    from scanner.holdings import load_state
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"ACME": ["abc123"]}))
    st = load_state(p)
    assert st == {"sent": {"ACME": ["abc123"]}, "seen": {}, "slots": {}}
    assert load_state(tmp_path / "missing.json") == {"sent": {}, "seen": {}, "slots": {}}


def test_holdings_baseline_marks_seen_without_sending(monkeypatch, tmp_path):
    from scanner import holdings as H
    cfg = _holdings_cfg(tmp_path)
    _fake_news(monkeypatch)
    calls = []
    monkeypatch.setattr(H, "gemini_text", lambda p, c: calls.append(p) or "{}")
    b = H.baseline(cfg, datetime(2026, 11, 10, 18, 50))
    assert b["slot"].endswith("-pm") and b["seen_added"]["ACME"] == 1 and not calls
    assert H.run(cfg, datetime(2026, 11, 10, 19, 5), send=lambda t: True, slot_guard=True)["skipped"]
    res = H.run(cfg, datetime(2026, 11, 11, 7, 35), send=lambda t: True)
    assert not calls and all(r["verdict"] == "none" for r in res["results"])


# ------------------------------------------------------------------ trade tracker
from scanner import tracker as T


def _tbars(rows, start="2026-12-01"):
    idx = pd.bdate_range(start, periods=len(rows))
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)


def _pick(sym="AAA", trigger=100.0, max_entry=102.0):
    return {"symbol": sym, "company": sym + " Ltd", "industry": "X", "setup": "breakout",
            "trigger": trigger, "max_entry": max_entry}


def test_tracker_fill_then_target(tmp_path):
    cfg = {"tracker": {"path": str(tmp_path / "trades")}}
    rows = T.add_picks([], [_pick()], "2026-11-30")
    rows = T.add_picks(rows, [_pick()], "2026-12-01")          # already tracked: not added again
    assert len(rows) == 1 and rows[0]["action"] == "BUY" and rows[0]["status"] == "WAITING"
    px = {"AAA": _tbars([[99, 101, 98, 100.5],                    # fills at the buy-stop 100
                        [101, 106, 99, 105],                      # no exit
                        [106, 116, 105, 114]])}                   # high >= 115 -> target
    closed = T.update(rows, px, cfg)
    r = rows[0]
    assert r["entry_price"] == 100 and r["target"] == 115 and r["stoploss"] == 95
    assert closed == [r] and r["status"] == "TARGET_HIT" and r["exit_price"] == 115
    assert r["pnl_pct"] == 15 and r["days_held"] == 2 and r["alerted"] is False
    msg = T.exit_message(r, rows)
    assert "Trade profitable: AAA" in msg and "+15.00%" in msg
    T.save(rows, cfg)
    again = T.load(cfg["tracker"]["path"])
    assert again[0]["status"] == "TARGET_HIT" and again[0]["recommended_on"] == "2026-11-30"
    assert (tmp_path / "trades.html").exists() and (tmp_path / "trades.json").exists()
    assert T.update(again, px, cfg) == []                         # nothing processed twice


def test_tracker_stop_gap_and_expiry(tmp_path):
    cfg = {"tracker": {"path": str(tmp_path / "trades"), "wait_sessions": 2}}
    rows = T.add_picks([], [_pick("AAA"), _pick("BBB"), _pick("CCC")], "2026-11-30")
    px = {"AAA": _tbars([[100.5, 101, 99, 100], [96, 97, 94, 95]]),   # fill 100.5, then low < 95.475
          "BBB": _tbars([[103, 104, 102, 103]]),                       # opens above skip level
          "CCC": _tbars([[98, 99, 97, 98], [98, 99, 97, 98]])}         # never triggers
    T.update(rows, px, cfg)
    a, b, c = rows
    assert a["status"] == "STOPLOSS_HIT" and a["exit_price"] == a["stoploss"] and a["pnl_pct"] == -5
    assert b["status"] == "SKIPPED_GAP" and c["status"] == "NOT_TRIGGERED"
    assert "Stoploss hit: AAA" in T.exit_message(a, rows)
    sm = T.summary(rows)
    assert sm["closed"] == 1 and sm["losses"] == 1 and sm["not_bought"] == 2


def test_exit_alert_sent_once_and_daily_files_deleted(monkeypatch, tmp_path):
    import run_scan
    cfg = _cfg(tmp_path)
    rows = T.add_picks([], [_pick()], "2026-11-30")
    T.update(rows, {"AAA": _tbars([[100, 100, 99, 100], [100, 120, 99, 118]])}, cfg)
    T.save(rows, cfg)
    out = tmp_path / "reports"
    for name in ("scan_2026-11-27.html", "scan_2026-11-27.csv", "scan_2026-11-30.json"):
        (out / name).write_text("x")
    monkeypatch.setattr(run_scan, "run", lambda *a, **k: {"session": "2026-11-30", "duplicate": True, "stale": None})
    sent = []
    monkeypatch.setattr(run_scan.notify, "_call", lambda m, d, **k: sent.append(d["text"]) or True)
    r = run_scan.scan_and_notify(cfg)
    run_scan.scan_and_notify(cfg)
    assert len(sent) == 1 and "Trade profitable: AAA" in sent[0]
    assert r["notify"]["exit_alerts"] == "1/1 sent" and r["notify"]["deleted_daily_files"] == 3
    assert not list(out.glob("scan_*")) and (out / "trades.csv").exists()


# ------------------------------------------------------------------ retest entry + fixed exits
from scanner import retest as RT


def _rb(o, h, l, c, vol=80.0):
    return {"open": o, "high": h, "low": l, "close": c, "volume": vol, "vol_avg50": 100.0, "atr": 2.0}


def test_retest_confirms_only_after_a_quiet_retest_that_holds():
    w = RT.new_watch(100, 2)
    assert RT.step(w, _rb(104, 106, 103, 105), CFG)[0] == "watching"           # strong, but no retest yet
    assert RT.step(w, _rb(103, 103, 100.5, 100.8), CFG)[0] == "watching"       # retest, red candle
    state, plan = RT.step(w, _rb(101, 103, 100.4, 102.8), CFG)                 # green, closes high
    assert state == "confirmed" and plan["trigger"] == pytest.approx(103 * 1.001)
    assert plan["stop"] == pytest.approx(100.4 - 0.2) and plan["max_entry"] > plan["trigger"]

    loud = RT.new_watch(100, 2)
    assert RT.step(loud, _rb(101, 103, 100.4, 102.8, vol=150), CFG)[0] == "watching"   # heavy-volume dip
    blocked = RT.new_watch(100, 2)
    assert RT.step(blocked, _rb(101, 103, 100.4, 102.8), CFG, can_buy=False)[0] == "watching"


def test_retest_failure_and_expiry():
    assert RT.step(RT.new_watch(100, 2), _rb(100, 100, 98, 98.9), CFG)[0] == "failed"   # > 0.5 ATR below
    w = RT.new_watch(100, 2)
    states = [RT.step(w, _rb(110, 112, 109, 111), CFG)[0] for _ in range(10)]
    assert states == ["watching"] * 9 + ["expired"]


def test_fixed_exits():
    cfg = copy.deepcopy(CFG)
    cfg["exits"]["mode"] = "fixed"
    plan = {"trigger": 100.0, "max_entry": 101.5, "stop": 99.0}
    def sim(rows):
        f = _tbars([[99, 99, 98, 99]] + rows)
        return simulate({**{c: f[c].to_numpy() for c in f}, "ema20": f["close"].to_numpy(), "_index": f.index}, 0, plan, cfg)
    win = sim([[100, 101, 98, 100]] + [[100, 101, 96, 100]] * 40 + [[110, 116, 109, 115]])   # no time exit
    assert win["exit_reason"] == "target" and win["pct_return"] == 15 and win["risk_pct"] == 5
    assert win["r_multiple"] == pytest.approx((15 - CFG["exits"]["cost_pct"]) / 5, abs=1e-3)
    assert sim([[100, 101, 94, 96]])["exit_reason"] == "stop"                    # stopped on the entry day
    both = sim([[100, 101, 99, 100], [100, 116, 94, 100]])
    assert both["exit_reason"] == "stop"
    gap = sim([[100, 101, 99, 100], [90, 91, 89, 90]])
    assert gap["exit_reason"] == "gap_stop" and gap["pct_return"] == -10


def test_tracker_follows_both_strategies(tmp_path):
    cfg = copy.deepcopy(CFG)
    cfg["tracker"]["path"] = str(tmp_path / "trades")
    pick = {**_pick("AAA", 106, 107.6), "base_high": 100.0, "atr": 2.0}
    rows = T.add_picks([], [pick], "2026-11-30", cfg["tracker"]["strategies"])
    rows = T.add_picks(rows, [pick], "2026-12-01", cfg["tracker"]["strategies"])
    assert [(r["strategy"], r["status"]) for r in rows] == [("breakout", "WAITING"), ("retest", "WATCHING")]
    bars = [_rb(105, 107, 102, 103), _rb(103, 103, 100.5, 100.8), _rb(101, 103, 100.4, 102.8),
            _rb(103, 105, 102.5, 104), _rb(104, 119, 103, 118)]
    f = pd.DataFrame(bars, index=pd.bdate_range("2026-12-01", periods=5))
    for n in range(1, 6):                       # one run per day, through the saved files each time
        T.update(rows, {"AAA": f.iloc[:n]}, cfg)
        T.save(rows, cfg)
        if n == 1:
            assert "waiting for a retest of 100.00" in "\n".join(T.summary_lines(rows))
        if n == 3:
            assert rows[1]["status"] == "WAITING" and rows[1]["buy_above"] == 103.1
            assert "retest held" in "\n".join(T.summary_lines(rows))
        rows = T.load(cfg["tracker"]["path"])
    bo, rt = rows
    assert bo["entry_price"] == 106 and bo["status"] == "STOPLOSS_HIT"     # the dip to 100.5 stops it out
    assert rt["entry_price"] == 103.1 and rt["status"] == "TARGET_HIT" and rt["pnl_pct"] == 15
    st = T.by_strategy(rows)
    assert st["retest"]["wins"] == 1 and st["breakout"]["losses"] == 1
    assert "retest entry" in T.exit_message(rt, rows)
    assert "Which strategy is working" in (tmp_path / "trades.html").read_text()


def test_tracker_entry_day_stop_and_failed_breakout(tmp_path):
    cfg = copy.deepcopy(CFG)
    rows = T.add_picks([], [{**_pick("AAA", 106, 107.6), "base_high": 100.0, "atr": 2.0}], "2026-11-30",
                       ["breakout", "retest"])
    f = pd.DataFrame([_rb(105, 107, 97, 98)], index=pd.bdate_range("2026-12-01", periods=1))
    closed = T.update(rows, {"AAA": f}, cfg)
    assert closed == [rows[0]] and rows[0]["status"] == "STOPLOSS_HIT" and rows[0]["days_held"] == 0
    assert rows[1]["status"] == "BREAKOUT_FAILED" and T.summary(rows)["not_bought"] == 1


def _retest_market(n_syms=24, n=900):
    syms, uni = _universe(n_syms)
    data = {}
    for i, s in enumerate(syms):
        rng = np.random.default_rng(100 + i)
        r = rng.normal(0.0011, 0.012, n)
        data[s] = ohlc(100 * np.cumprod(1 + r), vol=2e6 * np.exp(rng.normal(0, 0.5, n)) * (1 + 20 * np.abs(r)),
                       rng_pct=0.02, seed=i)
    data["^NSEI"] = data["^CRSLDX"] = ohlc(uptrend(n, start=20000, drift=0.0012, noise=0.003, seed=5))
    return uni, data


def test_backtest_and_tracker_agree_on_retest_trades(tmp_path):
    from scanner import backtest
    uni, data = _retest_market()
    cfg = _cfg(tmp_path)
    cfg["entry"]["mode"], cfg["exits"]["mode"] = "retest", "fixed"
    cfg["sizing"]["max_open_positions"] = 1000
    cfg["market"]["weak_action"] = "half"                   # same market rule for both: always allowed
    cfg["market"]["vix_symbol"] = None
    res = backtest.run_backtest(cfg, universe=uni, prices=data, write=False)
    t = res["trades_df"]
    t = t[t["status"].isin(["closed", "open", "failed_breakout", "retest_expired", "skipped_gap"])]
    assert t["status"].isin(["closed", "open"]).sum() >= 5 and (t["status"] == "failed_breakout").any()
    feats, _, _ = pipeline.load_market_data(cfg, list(uni["symbol"]), "5y", data)
    want = {"failed_breakout": {"BREAKOUT_FAILED", "NOT_TRIGGERED"}, "skipped_gap": {"SKIPPED_GAP"},
            "retest_expired": {"NOT_TRIGGERED", "BREAKOUT_FAILED"}, "open": {"OPEN"},
            "closed": {"TARGET_HIT", "STOPLOSS_HIT"}}
    for _, b in t.iterrows():
        f = feats[b["symbol"]]
        i = f.index.get_loc(pd.Timestamp(b["signal_date"]))
        m = metrics_at(arrays(f), i, cfg, 90.0)
        rows = T.add_picks([], [{**m, "symbol": b["symbol"]}], b["signal_date"], ["retest"])
        T.update(rows, {b["symbol"]: f}, cfg)
        r = rows[0]
        assert r["status"] in want[b["status"]], (b.to_dict(), r)
        if b["status"] in ("closed", "open"):
            assert r["entry_date"] == b["fill_date"] and r["entry_price"] == pytest.approx(b["fill_price"], abs=0.011)
        if b["status"] == "closed":
            assert r["exit_date"] == b["exit_date"] and r["pnl_pct"] == pytest.approx(b["pct_return"], abs=0.02)


def test_split_mode_uses_half_positions_and_reports(tmp_path):
    from scanner.experiments import run_experiments
    uni, data = _retest_market(n=700)
    spec = yaml.safe_load(open("experiments_retest.yaml"))
    res = run_experiments(_cfg(tmp_path), spec, universe=uni, prices=data, out_dir=str(tmp_path))
    assert not res["errors"] and len(res["breakout"]) == 6
    assert res["breakout"]["B1_retest_rule_exits"]["retest"]["signals"] > 0
    assert not res["breakout"]["A1_breakout_rule_exits"]["retest"]
    assert "What happened to the breakouts that waited" in res["markdown"]


# ------------------------------------------------------------------ breakout screen
def screen_cfg(tmp_path):
    cfg = copy.deepcopy(CFG)
    cfg["screen"]["roe_cache"] = str(tmp_path / "fundamentals.json")
    cfg["screen"]["request_delay_sec"] = 0
    return cfg


def screen_info(*symbols):
    return pd.DataFrame({"company": list(symbols), "industry": ["IT"] * len(symbols)}, index=list(symbols))


def test_screen_needs_breakout_volume_and_only_fetches_roe_for_breakouts(tmp_path):
    from scanner.screen import run_screen
    cfg = screen_cfg(tmp_path)
    feats = {"GOOD": feats_for(breakout_df(bo_vol=2.5)), "QUIET": feats_for(breakout_df(bo_vol=1.0)),
             "FLAT": feats_for(ohlc(uptrend(330)).iloc[:-1])}
    asked = []

    def fetcher(s):
        asked.append(s)
        return 25.0, "test"
    r = run_screen(feats, screen_info(*feats), cfg, fetcher=fetcher)
    assert asked == ["GOOD"] and [p["symbol"] for p in r["passed"]] == ["GOOD"]
    assert r["checked"] == 3 and r["breakouts"] == 1


def test_screen_rejects_breakout_below_200dma(tmp_path):
    from scanner.screen import run_screen
    cfg = screen_cfg(tmp_path)
    df = breakout_df()
    f = feats_for(df)
    f.iloc[-1, f.columns.get_loc("sma200")] = f["close"].iloc[-1] * 1.1
    r = run_screen({"X": f}, screen_info("X"), cfg, fetcher=lambda s: pytest.fail("ROE not needed"))
    assert r["breakouts"] == 1 and r["above_200dma"] == 0 and r["passed"] == []


@pytest.mark.parametrize("roe,passes", [(20.0, False), (20.01, True), (-5.0, False)])
def test_screen_roe_must_be_above_threshold(tmp_path, roe, passes):
    from scanner.screen import run_screen
    r = run_screen({"X": feats_for(breakout_df())}, screen_info("X"), screen_cfg(tmp_path),
                   fetcher=lambda s: (roe, "test"))
    assert bool(r["passed"]) is passes and r["roe_unknown"] == []


def test_screen_missing_roe_is_unknown_not_passed(tmp_path):
    from scanner.screen import run_screen
    r = run_screen({"X": feats_for(breakout_df())}, screen_info("X"), screen_cfg(tmp_path),
                   fetcher=lambda s: None)
    assert r["passed"] == [] and [p["symbol"] for p in r["roe_unknown"]] == ["X"]


def test_roe_cache_reuse_refresh_and_stale_fallback(tmp_path):
    from datetime import date
    from scanner.fundamentals import get_roe
    cfg = screen_cfg(tmp_path)
    d0 = date(2026, 11, 2)
    calls = []

    def ok(s):
        calls.append(s)
        return 30.0, "test"
    assert get_roe(["A"], cfg, today=d0, fetcher=ok)["A"]["roe_pct"] == 30.0
    get_roe(["A"], cfg, today=date(2026, 11, 9), fetcher=ok)     # 7 days old: still fresh
    assert calls == ["A"]
    late = date(2026, 11, 10)
    assert get_roe(["A"], cfg, today=late, fetcher=lambda s: None)["A"]["stale"] is True
    assert get_roe(["A"], cfg, today=late, fetch=False, fetcher=ok)["A"]["stale"] is True
    assert calls == ["A"]
    assert get_roe(["A"], cfg, today=late, fetcher=ok)["A"]["stale"] is False


def test_roe_from_statements():
    from scanner.fundamentals import roe_from_statements
    cols = pd.to_datetime(["2026-03-31", "2025-03-31"])
    inc = pd.DataFrame({cols[0]: [50.0], cols[1]: [40.0]}, index=["Net Income"])
    bal = pd.DataFrame({cols[0]: [200.0], cols[1]: [190.0]}, index=["Stockholders Equity"])
    assert roe_from_statements(inc, bal) == 25.0
    assert roe_from_statements(inc, bal * -1) is None
    assert roe_from_statements(pd.DataFrame(), bal) is None


def test_screen_report_and_telegram(tmp_path):
    from scanner import notify, report
    from scanner.screen import run_screen
    sc = run_screen({"X": feats_for(breakout_df())}, screen_info("X"), screen_cfg(tmp_path),
                    fetcher=lambda s: (31.0, "test"))
    text = "\n".join(notify.screen_lines(sc))
    assert "X" in text and "ROE 31.0%" in text and "1 passed" in text
    assert notify.screen_lines(None) == []
    assert "failed" in notify.screen_lines({"error": "boom"})[0]
    assert "<b>X</b>" in report._screen(sc)


def test_pipeline_screen_output_and_swing_picks_unchanged(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    monkeypatch.setattr("scanner.fundamentals.yahoo_roe", lambda s: (25.0, "test"))

    def run(enabled, name):
        (tmp_path / name).mkdir()
        cfg = _cfg(tmp_path / name)
        cfg["screen"]["enabled"] = enabled
        return cfg, pipeline.run(cfg, with_news=True)
    _, off = run(False, "off")
    cfg, on = run(True, "on")
    assert off["screen"] is None
    assert [p["symbol"] for p in on["picks"]] == [p["symbol"] for p in off["picks"]]
    assert on["screen"]["passed"] and on["screen"]["checked"] == on["evaluated"]
    csv = pd.read_csv(tmp_path / "on" / "reports" / f"screen_{on['session']}.csv")
    assert set(csv["symbol"]) == {p["symbol"] for p in on["screen"]["passed"]}


def test_pipeline_survives_screen_failure(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])

    def boom(*a, **k):
        raise ValueError("bad data")
    monkeypatch.setattr(pipeline, "run_screen", boom)
    res = pipeline.run(_cfg(tmp_path), with_news=False)
    assert res["screen"] == {"error": "ValueError: bad data"} and "session" in res


def test_screen_is_india_only_and_its_daily_file_is_deleted(tmp_path):
    import run_scan
    from scanner.config import load_config
    assert not load_config("config_us.yaml")["screen"]["enabled"]
    for n in ("screen_2026-12-30.csv", "screen_2026-12-31.csv", "scan_2026-12-30.html", "trades.csv"):
        (tmp_path / n).write_text("x")
    run_scan.delete_daily_reports(str(tmp_path), keep="2026-12-31")
    assert {p.name for p in tmp_path.iterdir()} == {"screen_2026-12-31.csv", "trades.csv"}
