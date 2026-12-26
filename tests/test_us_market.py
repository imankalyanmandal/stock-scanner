"""US market (config_us.yaml): offline tests on synthetic prices."""
import copy
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import pytest
import yaml

import run_scan
from scanner import macro, news, pipeline, tracker, universe
from scanner.backtest import run_backtest
from scanner.config import load_config
from scanner.market_calendar import expected_session
from test_scanner import END, _market, _universe, ohlc, uptrend

US = load_config("config_us.yaml")
INDIA = yaml.safe_load(open("config.yaml", encoding="utf-8"))


def _us_cfg(tmp_path):
    cfg = copy.deepcopy(US)
    cfg["output"].update(dir=str(tmp_path / "us"), data_dir=str(tmp_path / "data"))
    cfg["journal"] = {"path": str(tmp_path / "j.csv"), "state_path": str(tmp_path / "s.json")}
    cfg["tracker"]["path"] = str(tmp_path / "us" / "trades")
    for k in ("double7", "selective7"):
        cfg[k]["path"] = str(tmp_path / "us" / k)
    cfg["macro"]["enabled"] = cfg["news"]["enabled"] = False
    cfg["gates"]["min_avg_volume"] = 100000
    return cfg


def _us_market(syms):
    data = _market(syms)
    data["^GSPC"], data["^NDX"], data["^VIX"] = data.pop("^NSEI"), data.pop("^CRSLDX"), data.pop("^INDIAVIX")
    return data


def test_config_shares_rules_but_not_market_settings():
    assert load_config("config.yaml") == INDIA
    for block in ("trend", "rs", "setups", "entry", "scoring", "selection", "indicators"):
        assert US[block] == INDIA[block]
    assert set(US["market"]["benchmarks"]) == {"sp500", "nasdaq100"}
    assert "usdinr" not in US["macro"]["markets"] and "liquidity_overrides" not in US["universe"]
    assert (US["tracker"]["target_pct"], US["tracker"]["stoploss_pct"]) == (30, 10)
    assert (US["exits"]["target_pct"], US["exits"]["stoploss_pct"]) == (30, 10)
    for a, b in ((US["tracker"], INDIA["tracker"]), (US["journal"], INDIA["journal"])):
        assert a["path"] != b["path"]


@pytest.mark.parametrize("utc, want", [
    ("2026-12-29T04:20", "2026-12-28"),   # Mon 23:20 New York: Monday is complete
    ("2026-12-29T18:00", "2026-12-28"),   # Tue 13:00 New York: Tuesday still trading
    ("2026-12-26T04:20", "2026-12-24"),   # Christmas skipped
    ("2027-07-06T04:20", "2027-07-02"),   # Independence Day observed + weekend
    ("2027-06-16T04:20", "2027-06-15"),   # daylight saving time
])
def test_us_calendar(utc, want):
    now = datetime.fromisoformat(utc).replace(tzinfo=timezone.utc)
    assert expected_session(US, now).isoformat() == want


def test_universe_from_public_lists(monkeypatch, tmp_path):
    sp = "Symbol,Security,GICS Sector\nBRK.B,Berkshire Hathaway,Financials\nAAPL,Apple Inc.,Information Technology\n" \
         + "".join(f"S{i},Co {i},Energy\n" for i in range(100))
    nq = "Ticker,Company,GICS_Sector\nAAPL,Apple Inc.,Technology\nARM,Arm Holdings,Technology\n" \
         + "".join(f"N{i},Co {i},Energy\n" for i in range(100))
    ok = True

    class R:
        def __init__(self, t): self.text = t
        def raise_for_status(self):
            if not ok:
                raise universe.requests.HTTPError("down")
    monkeypatch.setattr(universe.requests, "get", lambda url, **k: R(sp if "s-and-p" in url else nq))
    u = universe.load_universe(["sp500", "nasdaq100"], str(tmp_path)).set_index("symbol")
    assert "BRK-B" in u.index and u.at["ARM", "industry"] == "Information Technology"
    assert u.at["AAPL", "indexes"] == "nasdaq100,sp500" and u.at["AAPL", "industry"] == "Information Technology"
    ok = False          # source down: the cached copy is used
    assert len(universe.load_universe(["sp500", "nasdaq100"], str(tmp_path))) == len(u)


def test_scan_writes_us_paper_trades(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    uni["indexes"] = "sp500"
    data, asked = _us_market(syms), {}

    def fake(s, **k):
        asked.update(k)
        return {x: data[x] for x in s if x in data}
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", fake)
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: pytest.fail("NSE call in a US scan"))
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    monkeypatch.setattr(run_scan.notify, "_call", lambda *a, **k: pytest.fail("Telegram is off for the US"))
    cfg = _us_cfg(tmp_path)
    res = run_scan.scan_and_notify(cfg, with_news=False)
    assert asked["suffix"] == "" and res["session"] == END and res["picks"]
    p = res["picks"][0]
    assert p["stop"] == pytest.approx(p["trigger"] * 0.9) and p["t1"] == pytest.approx(p["trigger"] * 1.3)
    rows = tracker.load(cfg["tracker"]["path"])
    assert {r["strategy"] for r in rows} == {"breakout", "retest"}
    page = (tmp_path / "us" / f"scan_{END}.html").read_text()
    assert "Value $" in page and "₹" not in page and "India" not in page

    # next session triggers the buy: levels are +30% / -10% of the entry
    r = next(r for r in rows if r["strategy"] == "breakout")
    day = pd.Timestamp(END) + pd.offsets.BDay()
    b = r["buy_above"]
    bar = pd.DataFrame([dict(open=b * .999, high=b * 1.01, low=b * .995, close=b * 1.005)], index=[day])
    tracker.update([r], {r["symbol"]: bar}, cfg)
    assert r["status"] == "OPEN"
    assert r["target"] == pytest.approx(r["entry_price"] * 1.3, abs=.01)
    assert r["stoploss"] == pytest.approx(r["entry_price"] * 0.9, abs=.01)


@pytest.mark.parametrize("adjust, status", [(True, "OPEN"), (False, "STOPLOSS_HIT")])
def test_split_is_not_a_stoploss(adjust, status):
    row = {k: None for k in tracker.COLS} | {
        "id": 1, "symbol": "X", "strategy": "breakout", "status": "OPEN", "recommended_on": "2026-12-01",
        "entry_date": "2026-12-02", "entry_price": 1000.0, "target": 1300.0, "stoploss": 900.0,
        "last_date": "2026-12-03", "last_close": 1100.0, "days_held": 1}
    px = pd.DataFrame([[110, 111, 109, 110], [110, 113, 109, 112]], columns=["open", "high", "low", "close"],
                      index=pd.to_datetime(["2026-12-03", "2026-12-04"]), dtype=float)   # after a 10:1 split
    cfg = copy.deepcopy(US)
    cfg["tracker"]["adjust_splits"] = adjust
    tracker.update([row], {"X": px}, cfg)
    assert row["status"] == status
    if adjust:
        assert (row["entry_price"], row["target"], row["stoploss"], row["current_pct"]) == (100, 130, 90, 12)


def test_same_signals_as_india_on_the_same_prices():
    """Identical prices through both configs: same trades picked, only the exits differ."""
    syms, uni = _universe(40)
    data = {}
    for i, s in enumerate(syms):
        spikes = 1 + 2 * (np.random.default_rng(i + 5).random(700) > .9)
        data[s] = ohlc(100 * np.cumprod(1 + np.random.default_rng(i).normal(0.0012, 0.013, 700)),
                       vol=2e6 * (0.6 + np.random.default_rng(i + 999).random(700) * spikes), seed=i)
    out = {}
    for name, base, idx in (("india", INDIA, "nifty50"), ("us", US, "sp500")):
        cfg, px = copy.deepcopy(base), dict(data)
        for sym in cfg["market"]["benchmarks"].values():
            px[sym] = ohlc(uptrend(700, start=5000, drift=0.0006, seed=5))
        px[cfg["market"]["vix_symbol"]] = ohlc(np.full(700, 15.0))
        if name == "us":
            fixed = run_backtest(cfg, universe=uni.assign(indexes=idx), prices=px, write=False)
            assert fixed["overall"]["trades"] > 0 and set(fixed["exit_reasons"]) <= {"target", "stop", "gap_stop"}
            cfg["exits"] = copy.deepcopy(INDIA["exits"])
        out[name] = run_backtest(cfg, universe=uni.assign(indexes=idx), prices=px, write=False)["trades_df"]
    assert len(out["us"]) > 5
    cols = ["signal_date", "symbol", "trigger", "stop"]
    pd.testing.assert_frame_equal(out["us"][cols], out["india"][cols])


def test_us_news_and_macro_prompts(monkeypatch):
    items = [{"title": t, "source": "x", "age_hours": 1.0, "link": ""} for t in
             ("SHAREHOLDER ALERT: Smith LLP investigates claims on behalf of investors of Acme",
              "Acme cuts full-year guidance after weak quarter")]
    seen = {}

    def fake_fetch(*a, **k):
        seen.update(k)
        return {"items": list(items)}
    monkeypatch.setattr(news, "fetch_news", fake_fetch)
    for k in ("GEMINI_API_KEY", "GROQ_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    r = news.check_stock("ACME", "Acme Inc.", "", US, {})
    assert seen["region"] == "US" and r["verdict"] == "negative" and "guidance" in r["key_headline"]
    items.pop()                       # only the law-firm advert is left
    assert news.check_stock("ACME", "Acme Inc.", "", US, {})["verdict"] == "none"
    text = macro._prompt_us({}, [], ["Energy"])
    assert "US equity swing trader" in text and "India" not in text and "NSE" not in text and "rupee" not in text


def test_us_experiment_file_runs(tmp_path):
    from scanner.experiments import run_experiments
    spec = yaml.safe_load(open("experiments_us.yaml"))
    syms, uni = _universe(40)
    data = {s: ohlc(100 * np.cumprod(1 + np.random.default_rng(i).normal(0.0012, 0.013, 700)), seed=i)
            for i, s in enumerate(syms)}
    data["^GSPC"] = data["^NDX"] = ohlc(uptrend(700, start=5000, drift=0.0006, seed=5))
    data["^VIX"] = ohlc(np.full(700, 15.0))
    r = run_experiments(_us_cfg(tmp_path), spec, universe=uni.assign(indexes="sp500"), prices=data)
    assert not r["errors"] and len(r["breakout"]) == 4 and len(r["momentum"]) == 3
    ew = r["momentum"]["EW_all_stocks_equal_weight"]
    assert ew["months_in_cash_pct"] == 0 and "sp500 (buy & hold)" in r["markdown"]


def _dip_feats(close, open_=None):
    idx = pd.bdate_range(end=END, periods=len(close))
    c = pd.Series(close, index=idx, dtype=float)
    f = pd.DataFrame({"close": c, "open": c.shift(1).fillna(c) if open_ is None else open_})
    return f.assign(sma200=c.rolling(200).mean(), turnover_med20_cr=1e3, req_turnover_cr=50.0,
                    vol_avg20=1e6, req_avg_volume=1e5)


def test_dip_rule_buys_and_sells_at_the_next_open():
    from scanner.dips import only_after_joining, run_dips
    c = list(100 * 1.001 ** np.arange(300)) + [130, 126, 122, 133, 134, 135, 136, 137]
    f = _dip_feats(c)
    n = len(c)
    f["open"] = f["close"]              # easy to check by hand
    f.iloc[301, f.columns.get_loc("open")] = 125.0      # buy: the open after the first oversold close (130)
    f.iloc[304, f.columns.get_loc("open")] = 132.0      # sell: the open after the close above the 5 DMA (133)
    cfg = copy.deepcopy(US)
    cfg["momentum"]["cash_yield_pct"] = 0
    r = run_dips({"X": f}, cfg, {"rule": "rsi2", "cost_pct": 0, "slots": 1})
    assert r["overall"]["trades"] == 1 and r["overall"]["avg_bars"] == 3
    assert r["overall"]["avg_pct"] == pytest.approx((132 / 125 - 1) * 100, abs=.01)
    assert r["account"]["total_return_pct"] == pytest.approx((132 / 125 - 1) * 100, abs=.1)
    costly = run_dips({"X": f}, cfg, {"rule": "rsi2", "cost_pct": 0.5, "slots": 1})
    assert costly["overall"]["avg_pct"] == pytest.approx(r["overall"]["avg_pct"] - .53, abs=.03)
    late = only_after_joining({"X": f}, {"X": f.index[n - 3].date().isoformat()})
    assert run_dips(late, cfg, {"rule": "rsi2"})["overall"]["trades"] == 0
    assert run_dips(only_after_joining({"X": f}, {}), cfg, {"rule": "rsi2"})["overall"]["trades"] == 0


def test_published_rules_file_runs(tmp_path):
    from scanner.experiments import run_experiments
    spec = yaml.safe_load(open("experiments_us_published.yaml"))
    syms, uni = _universe(40)
    uni = uni.assign(indexes="sp500", joined=["2010-01-01"] * 30 + ["2026-01-05"] * 5 + [""] * 5)
    data = {s: ohlc(100 * np.cumprod(1 + np.random.default_rng(i).normal(0.0008, 0.013, 700)), seed=i)
            for i, s in enumerate(syms)}
    data["^GSPC"] = data["^NDX"] = ohlc(uptrend(700, start=5000, drift=0.0006, seed=5))
    data["^VIX"] = ohlc(np.full(700, 15.0))
    r = run_experiments(_us_cfg(tmp_path), spec, universe=uni, prices=data)
    assert not r["errors"] and len(r["dips"]) == 9 and "Buy-the-dip rules" in r["markdown"]
    d = r["dips"]
    assert d["P1_rsi2_cost_0.1"]["overall"]["avg_pct"] > d["P1_rsi2_cost_0.5"]["overall"]["avg_pct"]
    assert d["P3_rsi2_leaders_cost_0.1"]["overall"]["trades"] > 0
