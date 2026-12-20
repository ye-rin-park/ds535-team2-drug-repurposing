"""Step 2: MONDO label + synonyms from EBI OLS4 for every OT disease id used in evidence (cached in cache/ols.jsonl).
Usage: python s02_ols.py [splits, default test,val,train]
"""
import json
import sys
import time
import urllib.parse

import pandas as pd

from common import O, JCache, get

splits = (sys.argv[1] if len(sys.argv) > 1 else "test,val,train").split(",")
L = pd.read_parquet(O / "ev_links.parquet")
ids = []
for s in splits:  # test ids first
    for i in L[L.split == s].ot_id.dropna().unique():
        if i not in ids:
            ids.append(i)
# node member MONDO ids too (node names)
cache = JCache("ols")
todo = [i for i in ids if i not in cache]
print("ids", len(ids), "todo", len(todo), flush=True)
for n, i in enumerate(todo):
    obo = i.replace("_", ":")
    raw = get("https://www.ebi.ac.uk/ols4/api/ontologies/mondo/terms?" + urllib.parse.urlencode({"obo_id": obo}))
    try:
        t = json.loads(raw)["_embedded"]["terms"][0]
        a = t.get("annotation", {})
        v = {"label": t.get("label"), "synonyms": t.get("synonyms") or [],
             "exact": a.get("has_exact_synonym", []), "related": a.get("has_related_synonym", []),
             "narrow": a.get("has_narrow_synonym", []), "broad": a.get("has_broad_synonym", []),
             "obsolete": t.get("is_obsolete")}
    except Exception:  # noqa: BLE001
        v = {"error": raw[:200]}
    cache.put(i, v)
    if n % 200 == 0:
        print(n, i, v.get("label"), flush=True)
    time.sleep(0.15)
print("done")
