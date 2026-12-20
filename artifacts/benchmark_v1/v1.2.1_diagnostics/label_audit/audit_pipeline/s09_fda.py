"""Step 9 (check j): openFDA drug labels for every val/test drug (cache/fda_label.jsonl), indications text only.
openFDA without key allows 1,000 requests/day: one request per drug (test drugs first).
Approval dates come from the local Drugs@FDA dump (data/drugsatfda_20261109, openFDA last_updated 2026-11-06).
Usage: python s09_fda.py test,val
"""
import json
import sys
import time
import urllib.parse

from common import JCache, get, load

splits = sys.argv[1].split(",")
p, tv, dr, ds = load()
drugs = []
for s in splits:
    for d in p[p.split == s].drug_name.unique():
        if d not in drugs:
            drugs.append(d)
cache = JCache("fda_label")
todo = [d for d in drugs if d not in cache]
print("drugs", len(drugs), "todo", len(todo), flush=True)
for n, d in enumerate(todo):
    q = f'openfda.generic_name:"{d}" OR openfda.substance_name:"{d}"'
    raw = get("https://api.fda.gov/drug/label.json?" + urllib.parse.urlencode({"search": q, "limit": "25"}))
    out = []
    try:
        for r in json.loads(raw).get("results", []):
            of = r.get("openfda", {})
            out.append({"set_id": r.get("set_id"), "effective_time": r.get("effective_time"),
                        "appl": of.get("application_number", []), "brand": of.get("brand_name", [])[:3],
                        "generic": of.get("generic_name", [])[:3], "route": of.get("route", [])[:3],
                        "ind": " ".join(r.get("indications_and_usage", []) or r.get("purpose", []) or [])[:4000]})
    except Exception:  # noqa: BLE001
        if raw and "NOT_FOUND" not in raw:
            print("fail", d, raw[:120], flush=True)
            continue
    cache.put(d, out)
    if n % 100 == 0:
        print(n, d, len(out), flush=True)
    time.sleep(0.3)
print("done")
