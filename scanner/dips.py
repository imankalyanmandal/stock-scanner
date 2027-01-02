"""Backtest of published "buy the dip in an uptrend" rules (Larry Connors; open-source versions on GitHub).

Signals use the close; every buy and sell happens at the next session's open.
  rsi2     buy: close > 200 DMA and RSI(2) < 10. Sell: close > 5 DMA, or after `max_hold` sessions.
  double7  buy: close > 200 DMA and a 7-day closing low. Sell: a 7-day closing high.
No stoploss: the published rules have none (target_pct / stoploss_pct add one, for research). The account is split into `slots` equal parts; when there are
more signals than free slots, the lowest RSI(2) goes first. Idle cash earns momentum.cash_yield_pct.
"""
import numpy as np
import pandas as pd

from .filters import rs_rank_table
from .indicators import rsi, sma
from .momentum import _series_stats, momentum_scores
from .trade_stats import bar_exit, halves, net_pct, trade_stats

DEFAULTS = {"rule": "rsi2", "slots": 10, "max_hold": 10, "min_rs_rank": 0}


def only_after_joining(feats: dict, joined: dict) -> dict:
    """Make a stock untradeable before the day it joined the index (no join date = never tradeable).

    Works through the liquidity gate that every ranking already applies. It removes the hindsight of buying
    a future index member early; companies that were later dropped from the index are still missing.
    """
    out = {}
    for s, f in feats.items():
        d = pd.to_datetime(joined.get(s) or None, errors="coerce")
        t = f["turnover_med20_cr"].where(f.index >= d) if pd.notna(d) else np.nan
        out[s] = f.assign(turnover_med20_cr=t)
    return out


def signals(feats: dict, cfg: dict, s: dict, index_close: pd.Series | None = None) -> dict[str, pd.DataFrame]:
    """dates x symbols tables: open, close, buy, sell and RSI(2). Shared by the backtest and the paper trades."""
    g = cfg["gates"]

    def frame(k):
        return pd.DataFrame({x: f[k] for x, f in feats.items()}).sort_index()
    close = frame("close")
    r2 = pd.DataFrame({x: rsi(f["close"], 2) for x, f in feats.items()}).reindex(close.index)
    ok = (close >= g["min_price"]) & (frame("turnover_med20_cr") >= frame("req_turnover_cr")) \
        & (frame("vol_avg20") >= frame("req_avg_volume")) & (close > frame("sma200"))
    if s.get("min_rs_rank"):
        ok &= rs_rank_table(feats, cfg).reindex(close.index) >= s["min_rs_rank"]
    if s.get("top_momentum"):           # only the N strongest stocks by the momentum portfolio's own ranking
        m = momentum_scores(feats, cfg).reindex(index=close.index, columns=close.columns)
        ok &= m.rank(axis=1, ascending=False) <= s["top_momentum"]
    if s.get("max_rsi2"):               # only a deep dip
        ok &= r2 < s["max_rsi2"]
    if s["rule"] == "rsi2":
        sm5 = pd.DataFrame({x: sma(f["close"], 5) for x, f in feats.items()}).reindex(close.index)
        buy, sell = ok & (r2 < 10), close > sm5
    elif s["rule"] == "double7":
        lo = pd.DataFrame({x: f["close"].rolling(7).min() for x, f in feats.items()}).reindex(close.index)
        hi = pd.DataFrame({x: f["close"].rolling(7).max() for x, f in feats.items()}).reindex(close.index)
        buy, sell = ok & (close <= lo), close >= hi
    else:
        raise ValueError(f"unknown rule {s['rule']!r}")
    if s.get("market_filter"):          # no new buys while the main index is below its 200 DMA; sells go on
        ix = index_close.astype(float).reindex(close.index).ffill()
        buy = buy.where(ix > sma(ix, 200), False)
    return {"open": frame("open"), "close": close, "buy": buy, "sell": sell, "rsi2": r2}


def run_dips(feats: dict, cfg: dict, settings: dict, dates_from: pd.Timestamp | None = None,
             index_close: pd.Series | None = None) -> dict:
    s = {**DEFAULTS, **settings}
    side = float(s.get("cost_pct", cfg["exits"]["cost_pct"])) / 200
    t = signals(feats, cfg, s, index_close)
    open_, close, buy, sell, r2 = t["open"], t["close"], t["buy"], t["sell"], t["rsi2"]

    dates = close.index[cfg["backtest"]["warmup_bars"]:]
    if dates_from is not None:
        dates = dates[dates >= dates_from]
    col = {x: j for j, x in enumerate(close.columns)}
    O, C = open_.to_numpy(float), close.ffill().to_numpy(float)
    H, L = (pd.DataFrame({x: f[k] for x, f in feats.items()}).reindex(close.index).to_numpy(float) if k in
            next(iter(feats.values())) else O for k in ("high", "low"))
    B, S, R = buy.to_numpy(bool), sell.to_numpy(bool), r2.to_numpy(float)
    names = list(close.columns)
    cash_r = (1 + cfg["momentum"].get("cash_yield_pct", 0) / 100) ** (1 / 252) - 1
    cash, held, trades, eq, used = 1.0, {}, [], {}, []
    first = close.index.get_loc(dates[0])
    for i in range(first, len(close.index)):
        cash *= 1 + cash_r
        # yesterday's signals, today's open
        for x in list(held):
            h = held[x]
            j = col[x]
            due = s.get("signal_exit", True) and (S[i - 1, j] or (s["rule"] == "rsi2" and i - h["i"] >= s["max_hold"]))
            if i > h["i"] and due and np.isfinite(O[i, j]):
                cash += h["n"] * O[i, j] * (1 - side)
                trades.append({"symbol": x, "bought": close.index[h["i"]], "sold": close.index[i],
                               "net_pct": net_pct(h["px"], O[i, j], side), "bars": i - h["i"], "reason": "signal"})
                del held[x]
        free = s["slots"] - len(held)
        if free > 0:
            value = cash + sum(h["n"] * C[i - 1, col[x]] for x, h in held.items())
            want = sorted((j for j in np.flatnonzero(B[i - 1]) if names[j] not in held and np.isfinite(O[i, j])),
                          key=lambda j: (R[i - 1, j], names[j]))[:free]
            for j in want:
                spend = min(value / s["slots"], cash)
                if spend <= 0:
                    break
                held[names[j]] = {"i": i, "px": O[i, j], "n": spend / (1 + side) / O[i, j]}
                cash -= spend
        if s.get("target_pct") or s.get("stoploss_pct"):
            for x in list(held):
                h, j = held[x], col[x]
                hit = bar_exit(h["px"], O[i, j], H[i, j], L[i, j], s.get("target_pct"), s.get("stoploss_pct"))
                if hit:
                    cash += h["n"] * hit[0] * (1 - side)
                    trades.append({"symbol": x, "bought": close.index[h["i"]], "sold": close.index[i],
                                   "net_pct": net_pct(h["px"], hit[0], side), "bars": i - h["i"], "reason": hit[1]})
                    del held[x]
        inv = sum(h["n"] * C[i, col[x]] for x, h in held.items())
        eq[close.index[i]] = cash + inv
        used.append(inv / (cash + inv))
    equity, t = pd.Series(eq), pd.DataFrame(trades)

    h1, h2 = halves(t, equity.index[0], equity.index[-1])
    return {"overall": trade_stats(t), "first_half": h1, "second_half": h2, "open_at_end": len(held),
            "account": _series_stats(equity), "invested_pct": round(100 * float(np.mean(used)), 1),
            "period": [equity.index[0].date().isoformat(), equity.index[-1].date().isoformat()],
            "cost_pct": round(side * 200, 3), "settings": s, "trades_df": t,
            "equity_monthly": {d.date().isoformat(): round(float(v), 4)
                               for d, v in equity.groupby(equity.index.to_period("M")).tail(1).items()}}
