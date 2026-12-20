"""Step 3: full CT.gov API v2 record (incl. resultsSection) for every evidence trial of val/test pairs.
Cache: cache/ctgov_full/<NCT>.json (raw). Fetched 2026-12-04 (live record, may differ from the 2026-11-11 build snapshot).
Usage: python s03_ctgov_full.py test,val
"""
import sys
import time

import pandas as pd

from common import C, O, get

splits = sys.argv[1].split(",")
ev = pd.read_parquet(O / "ev_rows.parquet")
ncts = []
for s in splits:
    for n in ev[ev.split == s].nct.unique():
        if n not in ncts:
            ncts.append(n)
d = C / "ctgov_full"
d.mkdir(exist_ok=True)
todo = [n for n in ncts if not (d / f"{n}.json").exists()]
print("ncts", len(ncts), "todo", len(todo), flush=True)
for k, n in enumerate(todo):
    raw = get(f"https://clinicaltrials.gov/api/v2/studies/{n}")
    if raw.startswith("{"):
        (d / f"{n}.json").write_text(raw, encoding="utf-8")
    else:
        print("fail", n, raw[:100], flush=True)
    if k % 200 == 0:
        print(k, n, flush=True)
    time.sleep(0.25)
print("done")
