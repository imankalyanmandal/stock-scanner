import xml.etree.ElementTree as ET
from scanner.results import NSEClient, XBRLI, all_filings, pick_filings, _d
c = NSEClient(delay=1.0)
for s in "EICHERMOT CPPLUS SUNPHARMA SANSERA TCS RELIANCE HAL SONACOMS".split():
    rows = all_filings(c, s)
    sel = pick_filings(rows)
    ends = sorted({(str(_d(r["toDate"])), r.get("consolidated"), r.get("source", "old")) for r in rows if _d(str(r.get("toDate")))}, reverse=True)[:9]
    print("VERIFY", s, ends)
    for k in ("latest", "prev", "year_ago"):
        q = sel.get(k)
        if not q:
            print("VERIFY  ", k, None); continue
        root = ET.fromstring(c.get(q["xbrl"]).content)
        ctx = {}
        for x in root.iter(f"{{{XBRLI}}}context"):
            p = x.find(f"{{{XBRLI}}}period"); i = p.findtext(f"{{{XBRLI}}}instant")
            dim = x.find(f".//{{{XBRLI}}}segment") is not None or x.find(f".//{{{XBRLI}}}scenario") is not None
            if i and not dim: ctx[x.get("id")] = i
        f = {}
        for e in root:
            if isinstance(e.tag, str) and e.get("contextRef") in ctx:
                t = e.tag.split("}", 1)[-1]
                if any(w in t.lower() for w in ("borrow", "debt", "lease", "deposit")) or t in ("Assets", "EquityAndLiabilities"):
                    f[(t, ctx[e.get("contextRef")])] = (e.text or "").strip()[:18]
        print("VERIFY  ", k, q["to"], f)
