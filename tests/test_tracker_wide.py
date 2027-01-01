"""India breakout picks tracked twice: the usual exits, and +50% / -15% in separate files."""
import copy

import pytest
import yaml

from scanner import pipeline, tracker
from scanner.config import load_config
from test_scanner import END, _market, _universe

INDIA = yaml.safe_load(open("config.yaml", encoding="utf-8"))


def test_scan_tracks_picks_with_both_exits(monkeypatch, tmp_path):
    syms, uni = _universe(30)
    data = _market(syms)
    monkeypatch.setattr(pipeline, "load_universe", lambda *a, **k: uni)
    monkeypatch.setattr(pipeline, "download_prices", lambda s, **k: {x: data[x] for x in s if x in data})
    monkeypatch.setattr(pipeline, "fetch_delivery", lambda d: {})
    monkeypatch.setattr(pipeline, "upcoming_events", lambda *a: [])
    cfg = copy.deepcopy(INDIA)
    cfg["output"].update(dir=str(tmp_path), data_dir=str(tmp_path / "data"))
    cfg["journal"] = {"path": str(tmp_path / "j.csv"), "state_path": str(tmp_path / "s.json")}
    cfg["tracker"]["path"], cfg["tracker_wide"]["path"] = str(tmp_path / "a"), str(tmp_path / "b")
    for k in ("macro", "news", "results", "ownership", "deals"):
        cfg[k]["enabled"] = False
    cfg["data"]["nse_mcp"]["enabled"] = False
    for _ in range(2):                                          # the second run is a duplicate: nothing is added twice
        res = pipeline.run(cfg, with_news=False)
    assert res["session"] == END and res["picks"]
    a, b = tracker.load(str(tmp_path / "a")), tracker.load(str(tmp_path / "b"))
    assert [r["symbol"] for r in b] == [r["symbol"] for r in a if r["strategy"] == "breakout"]
    assert {r["strategy"] for r in b} == {"breakout"}
    assert res["tracker"]["summary"] == tracker.summary(a)      # Telegram only ever sees the usual tracker
    page = (tmp_path / "b.html").read_text(encoding="utf-8")
    assert "Target +50%" in page and "+50% / -15%" in page

    view = {**cfg, "tracker": cfg["tracker_wide"]}
    import pandas as pd
    r = b[0]
    p = r["buy_above"]
    bar = pd.DataFrame([dict(open=p * .999, high=p * 1.01, low=p * .995, close=p * 1.005)],
                       index=[pd.Timestamp(END) + pd.offsets.BDay()])
    tracker.update([r], {r["symbol"]: bar}, view)
    assert r["target"] == pytest.approx(r["entry_price"] * 1.5, abs=.01)
    assert r["stoploss"] == pytest.approx(r["entry_price"] * .85, abs=.01)


def test_us_scan_has_no_wide_tracker():
    assert not load_config("config_us.yaml")["tracker_wide"]["enabled"]
