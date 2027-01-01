import csv, glob, json
from scanner import quality as Q, notify
from scanner.config import load_config
from scanner.results import NSEClient, get_snapshot
cfg = load_config("config.yaml"); cfg["results"]["cache_dir"] = "/tmp/rc"
uni = {}
for f in glob.glob("data/ind_*.csv"):
    for r in csv.DictReader(open(f)): uni[r["Symbol"]] = {"symbol": r["Symbol"], "company": r["Company Name"], "industry": r["Industry"]}
c = NSEClient(delay=1.0)
rows = Q.run([], [uni[s] for s in "EICHERMOT CPPLUS SUNPHARMA SANSERA TCS RELIANCE HAL SONACOMS AFFLE MEESHO BAJFINANCE".split() if s in uni], cfg, lambda s: get_snapshot(c, s, cfg))
for r in rows: print("VERIFY", r["symbol"], r["score"], [r[k] for k in ("sales_to_debt", "sales_to_debt_year_ago", "debt_cr", "debt_year_ago_cr", "debt_date", "debt_ok", "note")])
for l in notify.quality_lines(rows, 20): print("VERIFY TG", l)
