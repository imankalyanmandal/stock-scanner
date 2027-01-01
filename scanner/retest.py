"""Breakout-retest entry: wait for price to come back to the breakout level, hold, then buy.

After a breakout signal nothing is bought. The stock is watched bar by bar:
  1. a close more than `fail_atr` ATR below the breakout level cancels it (failed breakout)
  2. a retest is a low within `touch_atr` ATR of the level on no more than `max_vol_ratio` x average volume
  3. confirmation is a green candle, closing above the level and high in its range, on or after the retest
  4. the buy-stop goes above that candle's high and is valid for the next session only; if it isn't
     hit the stock stays on watch, up to `wait_sessions` sessions after the breakout signal

step() only sees the current bar, so the backtest and the paper tracker share it and neither can look ahead.
"""
import math

import pandas as pd

from .indicators import atr as atr_series

DEFAULTS = {"wait_sessions": 10, "touch_atr": 0.5, "fail_atr": 0.5, "max_vol_ratio": 1.0,
            "min_close_location": 0.6}


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **((cfg.get("entry") or {}).get("retest") or {})}


def new_watch(level: float, atr: float) -> dict:
    return {"level": float(level), "level_atr": float(atr), "retest_low": None, "retested": False,
            "waited": 0}


def with_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Add the ATR and average volume that step() needs when the bars come without them."""
    out = df.copy()
    if "atr" not in out:
        out["atr"] = atr_series(out["high"], out["low"], out["close"])
    if "vol_avg50" not in out and "volume" in out:
        out["vol_avg50"] = out["volume"].shift(1).rolling(50).mean()
    return out


def _num(bar, key):
    v = bar.get(key)
    return None if v is None or not math.isfinite(float(v)) else float(v)


def step(w: dict, bar, cfg: dict, can_buy: bool = True) -> tuple[str, dict | None]:
    """Advance watch `w` (updated in place) by one finished bar.

    can_buy: False when the market regime blocks new longs; a confirmation that day is ignored.
    Returns ("confirmed", plan) | ("failed", None) | ("expired", None) | ("watching", None).
    """
    s, en = settings(cfg), cfg["entry"]
    o, h, l, c = (float(bar[k]) for k in ("open", "high", "low", "close"))
    level, a0 = w["level"], w["level_atr"]
    w["waited"] += 1
    w["retest_low"] = l if w["retest_low"] is None else min(w["retest_low"], l)
    if c < level - s["fail_atr"] * a0:
        return "failed", None

    vol, avg = _num(bar, "volume"), _num(bar, "vol_avg50")
    if l <= level + s["touch_atr"] * a0 and vol is not None and avg and vol <= s["max_vol_ratio"] * avg:
        w["retested"] = True
    close_loc = (c - l) / (h - l) if h > l else 0.0
    if w["retested"] and can_buy and c > o and c > level and close_loc >= s["min_close_location"]:
        a = _num(bar, "atr") or a0
        trigger = h * (1 + en["trigger_buffer_pct"] / 100)
        stop = min(w["retest_low"] - en["stop_buffer_atr"] * a, trigger - en["min_stop_atr"] * a)
        if trigger - stop <= cfg["gates"]["max_stop_atr"] * a:
            return "confirmed", {"trigger": trigger, "stop": stop, "stop_atr": (trigger - stop) / a,
                                 "max_entry": trigger * (1 + en["max_gap_above_trigger_pct"] / 100)}
    return ("expired" if w["waited"] >= s["wait_sessions"] else "watching"), None
