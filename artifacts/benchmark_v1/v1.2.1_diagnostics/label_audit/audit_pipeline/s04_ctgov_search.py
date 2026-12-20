"""Step 4 (check i): CT.gov API v2 search, start date <= 2021-06-30, drug x condition, for every val/test pair.
Condition terms: PrimeKG node name (without "(disease)") + up to 2 most frequent OT source texts of its evidence.
Cache: cache/ctgov_search.jsonl  key = "<drug>||<cond>"  value = list of compact study dicts.
Usage: python s04_ctgov_search.py test[,val]
"""
import json
import re
import sys
import time
import urllib.parse

import pandas as pd

from common import O, JCache, get, load

FIELDS = ",".join([
    "protocolSection.identificationModule.nctId", "protocolSection.identificationModule.briefTitle",
    "protocolSection.statusModule", "protocolSection.conditionsModule.conditions",
    "protocolSection.designModule.studyType", "protocolSection.designModule.phases",
    "protocolSection.designModule.designInfo.primaryPurpose", "protocolSection.armsInterventionsModule"])


def cond_terms(node, texts):
    t = [re.sub(r"\s*\(disease\)\s*", "", node).strip()]
    for x in texts:
        x = (x or "").strip()
        if x and x.lower() not in [y.lower() for y in t]:
            t.append(x)
        if len(t) >= 3:
            break
    return t


def compact(s):
    pr = s["protocolSection"]
    st = pr.get("statusModule", {})
    a = pr.get("armsInterventionsModule", {})
    de = pr.get("designModule", {})
    return {"nct": pr["identificationModule"]["nctId"], "title": pr["identificationModule"].get("briefTitle", "")[:200],
            "start": st.get("startDateStruct", {}).get("date"), "start_type": st.get("startDateStruct", {}).get("type"),
            "submitted": st.get("studyFirstSubmitDate"), "status": st.get("overallStatus"), "why": st.get("whyStopped"),
            "type": de.get("studyType"), "phases": de.get("phases"), "purpose": de.get("designInfo", {}).get("primaryPurpose"),
            "conditions": pr.get("conditionsModule", {}).get("conditions", [])[:8],
            "interventions": [{"name": i.get("name"), "type": i.get("type"), "other": i.get("otherNames", [])[:6],
                               "arms": i.get("armGroupLabels", [])} for i in a.get("interventions", [])][:15],
            "arms": [{"label": g.get("label"), "type": g.get("type"), "iv": g.get("interventionNames", [])} for g in a.get("armGroups", [])][:12]}


if __name__ == "__main__":
    splits = sys.argv[1].split(",")
    p, tv, dr, ds = load()
    L = pd.read_parquet(O / "ev_links.parquet")
    cache = JCache("ctgov_search")
    q = []
    for s in splits:
        for r in p[p.split == s].itertuples(index=False):
            texts = L[(L.drug_id == r.drug_id) & (L.disease_id == r.disease_id)].text.value_counts().index.tolist()
            for c in cond_terms(r.disease_name, texts):
                k = f"{r.drug_name}||{c}"
                if k not in q:
                    q.append(k)
    todo = [k for k in q if k not in cache]
    print("queries", len(q), "todo", len(todo), flush=True)
    for n, k in enumerate(todo):
        drug, cond = k.split("||")
        url = "https://clinicaltrials.gov/api/v2/studies?" + urllib.parse.urlencode({
            "query.intr": drug, "query.cond": cond, "filter.advanced": "AREA[StartDate]RANGE[MIN,2021-06-30]",
            "pageSize": "50", "fields": FIELDS})
        raw = get(url)
        try:
            v = [compact(s) for s in json.loads(raw).get("studies", [])]
        except Exception:  # noqa: BLE001
            print("fail", k, raw[:100], flush=True)
            continue
        cache.put(k, v)
        if n % 200 == 0:
            print(n, k, len(v), flush=True)
        time.sleep(0.25)
    print("done")
