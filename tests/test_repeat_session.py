"""1 Jan 2027: a midday run fell back to the session before, scanned it again and sent old results to Telegram."""
import copy
import json

import pandas as pd
import yaml

from scanner import nse_official, pipeline
from test_scanner import END, _market, _universe

INDIA = yaml.safe_load(open("config.yaml", encoding="utf-8"))
DAY = pd.Timestamp(END)


def _setup(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    full = _market(syms)
    live = DAY + pd.offsets.BDay()
    data = {}
    for n, (s, f) in enumerate(full.items()):
        f = pd.concat([f, f.iloc[[-1]].set_axis([live])])                     # Yahoo already has today's unfinished bar
        data[s] = f.drop(DAY) if s in syms and n % 2 else f                   # and misses yesterday for half the stocks
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a, **k: [])
    monkeypatch.setattr(pipeline, "expected_session", lambda c: DAY.date())
    cfg = copy.deepcopy(INDIA)
    cfg["output"].update(dir=str(tmp_path), data_dir=str(tmp_path / "data"))
    cfg["journal"] = {"path": str(tmp_path / "j.csv"), "state_path": str(tmp_path / "s.json")}
    cfg["tracker"]["path"], cfg["tracker_wide"]["path"] = str(tmp_path / "a"), str(tmp_path / "b")
    for k in ("macro", "news", "results", "ownership", "deals", "screen"):
        cfg[k]["enabled"] = False
    return cfg, syms, full


def test_falling_back_to_an_older_session_is_not_a_new_scan(monkeypatch, tmp_path):
    cfg, _, _ = _setup(monkeypatch, tmp_path)
    cfg["data"]["nse_mcp"]["enabled"] = False
    (tmp_path / "s.json").write_text(json.dumps({"last_session": END}))
    res = pipeline.run(cfg, with_news=False)
    assert res["session"] < END and res["duplicate"]
    assert res["stale"] is None                                               # END is already scanned: nothing to warn about
    assert json.loads((tmp_path / "s.json").read_text())["last_session"] == END

    (tmp_path / "s.json").write_text(json.dumps({"last_session": "2020-01-01"}))
    res = pipeline.run(cfg, with_news=False)                                  # not scanned yet: still a real, late scan
    assert not res["duplicate"] and res["stale"]["expected"] == END


def test_nse_fills_the_gap_during_market_hours(monkeypatch, tmp_path):
    cfg, syms, full = _setup(monkeypatch, tmp_path)
    bars = {s: {"date": DAY, **{k: float(full[s][k].iloc[-1]) for k in ("Open", "High", "Low", "Close", "Volume")}} for s in syms}
    monkeypatch.setattr(nse_official, "benchmarks", lambda *a: {})
    monkeypatch.setattr(nse_official, "official_bars", lambda *a, **k: bars)
    monkeypatch.setattr(nse_official, "is_price_reset", lambda *a: False)
    res = pipeline.run(cfg, with_news=False)
    assert res["session"] == END and res["evaluated"] == len(syms)
    assert len(res["nse_mcp"]["official_close"]["appended"]) == 15
