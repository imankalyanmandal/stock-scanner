"""Historical index membership for research backtests: trade a stock only while it was in the index."""
import pandas as pd


def load_spells(path: str) -> pd.DataFrame:
    d = pd.read_csv(path, keep_default_na=False)
    return pd.DataFrame({"symbol": d["current_symbol"], "start": pd.to_datetime(d["start"]),
                         "end": pd.to_datetime(d["end"].replace("", None)).fillna(pd.Timestamp.max)})


def member_mask(index: pd.DatetimeIndex, spells: pd.DataFrame) -> pd.Series:
    m = pd.Series(False, index=index)
    for a, b in zip(spells["start"], spells["end"]):
        m |= (index >= a) & (index < b)
    return m


def only_while_member(feats: dict, members: pd.DataFrame, stricter: pd.DataFrame | None = None,
                      stricter_req: tuple[float, float] | None = None, base_req: tuple[float, float] = (0, 0)) -> dict:
    """Block stocks outside their membership spells, through the liquidity gate every ranking applies.

    stricter / stricter_req: spells and gate for small caps, applied for the days a stock was one.
    """
    by, small, out = dict(tuple(members.groupby("symbol"))), {}, {}
    if stricter is not None:
        small = dict(tuple(stricter.groupby("symbol")))
    for s, f in feats.items():
        if s not in by:
            continue
        g = f.assign(turnover_med20_cr=f["turnover_med20_cr"].where(member_mask(f.index, by[s])),
                     req_turnover_cr=float(base_req[0]), req_avg_volume=float(base_req[1]))
        if s in small and stricter_req:
            m = member_mask(f.index, small[s])
            g.loc[m, "req_turnover_cr"], g.loc[m, "req_avg_volume"] = map(float, stricter_req)
        out[s] = g
    return out


def coverage(feats: dict, members: pd.DataFrame, days: pd.DatetimeIndex) -> dict[int, float]:
    """Per year: % of index members that have price data. The rest is hindsight bias that remains."""
    have, total = pd.Series(0, index=days), pd.Series(0, index=days)
    for s, sp in members.groupby("symbol"):
        m = member_mask(days, sp)
        total += m.astype(int)
        if s in feats:
            have += (m & feats[s]["close"].reindex(days).notna()).astype(int)
    pct = 100 * have / total.where(total > 0)
    return {int(y): round(float(v), 1) for y, v in pct.groupby(days.year).mean().items()}
