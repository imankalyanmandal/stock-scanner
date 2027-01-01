"""Update the India paper portfolios that run apart from the daily scan: monthly momentum and Selective Double 7s.  Usage: python run_momentum.py [--config config.yaml]

Separate from the daily scan: it reads the same stock list and prices, and writes only
reports/momentum* and reports/selective7*.
"""
import argparse

from run_scan import setup_logging
from scanner import double7, rotation
from scanner.config import load_config
from scanner.filters import liquidity_requirements
from scanner.market_calendar import expected_session
from scanner.pipeline import latest_prices, load_market_data
from scanner.universe import load_universe


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config.yaml")
    cfg = load_config(ap.parse_args().config)
    setup_logging(cfg["output"]["log_dir"])
    uni = load_universe(cfg["universe"]["indexes"], cfg["output"]["data_dir"])
    symbols = uni["symbol"].tolist()
    prices, done, _, _ = latest_prices(cfg, symbols, expected_session(cfg))
    feats, benchmarks, _ = load_market_data(cfg, symbols, cfg["data"]["period"], prices, cutoff=done,
                                            liquidity=liquidity_requirements(uni, cfg))
    r = rotation.run(cfg, feats, benchmarks, uni, cutoff=done)
    s = r["summary"]
    print(f"\nMomentum paper portfolio, {s['since']} to {s['to']}: value {s['value']:,.0f}, {s['holdings']} holdings")
    print("  returns %:", s["return_pct"], "| worst drop %:", s["max_drawdown_pct"])
    dips = double7.run_all(cfg, feats, benchmarks, uni)
    print("  next open:", s["next"] or "no trades", f" ->  {r['path']}.{{csv,html}}")
    print(double7.describe(dips))


if __name__ == "__main__":
    main()
