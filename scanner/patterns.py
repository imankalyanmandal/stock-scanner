"""Chart patterns: cup and handle, bull flag, tightening range (VCP). Long side only.

Every detector answers one question for bar i: "did today's close break out of this pattern?". It only reads
bars <= i, so the backtest cannot look ahead. Each returns (breakout level, highest point of the pattern), or None.

  cup   12-33% rounded dip over 7-30 weeks, back near the old high, then a small handle in the upper half
  flag  15%+ rise in up to 15 sessions, then 5-15 quiet sessions giving back less than 40% of it
  vcp   2-4 dips, each clearly smaller than the last, with volume falling

Switched off unless `setups.patterns.enabled` is true. The thresholds were fixed before any result was seen.
"""
import numpy as np
import pandas as pd

KINDS = ("cup", "flag", "vcp")
DEFAULTS = {
    "enabled": False,
    "kinds": list(KINDS),           # first match in this order names the setup
    "role": "setup",                # setup = a pattern is a buy signal | confirm = only keep breakouts that have one
    "confirm_bars": 5,              # confirm: the pattern broke out at most this many sessions before the breakout
    "cup": {"min_bars": 35, "max_bars": 150, "min_depth_pct": 12, "max_depth_pct": 33, "rim_tolerance_pct": 5,
            "min_low_third_share": 0.4, "handle_min_bars": 5, "handle_max_bars": 25, "handle_max_depth_pct": 12},
    "flag": {"pole_max_bars": 15, "pole_min_pct": 15, "min_bars": 5, "max_bars": 15, "max_retrace": 0.4},
    "vcp": {"lookback": 65, "min_base_bars": 15, "min_dips": 2, "max_dips": 4, "shrink": 0.7, "min_leg_bars": 5,
            "min_dip_pct": 2, "max_first_dip_pct": 35, "max_last_dip_pct": 10},
}


def settings(cfg: dict) -> dict:
    over = (cfg.get("setups") or {}).get("patterns") or {}
    return {k: {**v, **(over.get(k) or {})} if isinstance(v, dict) else over.get(k, v) for k, v in DEFAULTS.items()}


def _breaks(c, i, level) -> bool:
    """First close above the level."""
    return c[i] > level >= c[i - 1]


def _last_top(h, i, lo, hi):
    """The highest bar of the last `hi` bars before i, if at least `lo` bars have passed since."""
    a = i - hi - 1
    if a < 0:
        return None
    t = a + int(np.argmax(h[a:i]))
    return t if i - 1 - t >= lo else None


def flag(h, l, c, v, i, p):
    t = _last_top(h, i, p["min_bars"], p["max_bars"])
    if t is None or t < p["pole_max_bars"]:
        return None
    level = h[t + 1:i].max()
    if not _breaks(c, i, level):
        return None
    a = t - p["pole_max_bars"]
    b = a + int(np.argmin(l[a:t + 1]))          # where the rise started
    pole = h[t] - l[b]
    if b == t or h[t] / l[b] - 1 < p["pole_min_pct"] / 100 or h[t] - l[t + 1:i].min() >= p["max_retrace"] * pole:
        return None
    return (float(level), float(h[t])) if v[t + 1:i].mean() < v[b:t + 1].mean() else None


def cup(h, l, c, v, i, p):
    r = _last_top(h, i, p["handle_min_bars"], p["handle_max_bars"])      # right rim
    if r is None:
        return None
    level, handle_low = h[r + 1:i].max(), l[r + 1:i].min()
    if not _breaks(c, i, level) or 1 - handle_low / h[r] > p["handle_max_depth_pct"] / 100:
        return None
    tol = p["rim_tolerance_pct"] / 100
    for left in range(r - p["min_bars"], max(r - p["max_bars"], 5) - 1, -1):
        if h[left] < h[left - 5:left + 6].max() or abs(h[r] / h[left] - 1) > tol:
            continue                            # not a swing high, or the two rims are not level
        if h[left + 1:r].max() > max(h[left], h[r]):
            continue                            # price was already above the rim inside the cup
        low_i = left + int(np.argmin(l[left:r + 1]))
        low, depth = l[low_i], 1 - l[low_i] / h[left]
        if depth > p["max_depth_pct"] / 100:
            continue
        if depth < p["min_depth_pct"] / 100 or not 0.2 <= (low_i - left) / (r - left) <= 0.8:
            continue
        rim = min(h[left], h[r])
        if handle_low < (rim + low) / 2:
            continue
        # rounded, not a V: a straight V spends 1/3 of its time in the lowest third
        if (c[left:r + 1] <= low + (rim - low) / 3).mean() >= p["min_low_third_share"]:
            return float(level), float(max(h[left], h[r]))
    return None


def vcp(h, l, c, v, i, p):
    a = i - p["lookback"]
    if a < 0:
        return None
    top = a + int(np.argmax(h[a:i]))
    if i - top < p["min_base_bars"]:
        return None
    dips, level, t = [], None, top              # (depth, average volume), high before the last dip
    while i - 1 - t >= p["min_leg_bars"]:
        low = t + 1 + int(np.argmin(l[t + 1:i]))
        depth = 1 - l[low] / h[t]
        if depth < p["min_dip_pct"] / 100:
            break
        dips.append((depth, v[t + 1:low + 1].mean()))
        level = h[t]
        if low + 1 >= i:
            break
        t = low + 1 + int(np.argmax(h[low + 1:i]))
    if not p["min_dips"] <= len(dips) <= p["max_dips"] or not _breaks(c, i, level):
        return None
    d = [x[0] for x in dips]
    if d[0] > p["max_first_dip_pct"] / 100 or d[-1] > p["max_last_dip_pct"] / 100 \
            or any(y > p["shrink"] * x for x, y in zip(d, d[1:])) or dips[-1][1] >= dips[0][1]:
        return None
    return float(level), float(h[top])


FIND = {"cup": cup, "flag": flag, "vcp": vcp}


def add_columns(f: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Add pat_<kind> and pat_<kind>_top: the breakout level and the pattern's high on days it broke out, else NaN.

    Only days that already pass the breakout volume and strong-close rules are examined, because every other
    day would be rejected later anyway.
    """
    s, b = settings(cfg), cfg["setups"]["breakout"]
    h, l, c, v = (f[k].to_numpy(float) for k in ("high", "low", "close", "volume"))
    days = np.flatnonzero((f["green"] & (f["vol_ratio"] >= b["min_vol_ratio"]) & (f["close_loc"] >= b["min_close_location"])
                           & (f["close"] > f["sma50"])).to_numpy(bool))
    for k in KINDS:
        col = np.full((len(f), 2), np.nan)
        if k in s["kinds"]:
            for i in days:
                x = FIND[k](h, l, c, v, i, s[k])
                if x is not None:
                    col[i] = x
        f[f"pat_{k}"], f[f"pat_{k}_top"] = col[:, 0], col[:, 1]
    return f


def match(A: dict, i: int, cfg: dict, back: int = 0) -> tuple[str, float, float] | None:
    """(kind, level, top) of the first pattern that broke out on bar i, or up to `back` bars earlier."""
    for j in range(i, max(i - back, 0) - 1, -1):
        for k in settings(cfg)["kinds"]:
            if np.isfinite(A[f"pat_{k}"][j]):
                return k, float(A[f"pat_{k}"][j]), float(A[f"pat_{k}_top"][j])
    return None
