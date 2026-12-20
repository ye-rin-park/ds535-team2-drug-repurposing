"""Step 1: for every train/val/test pair, its evidence trials (trial_evidence ev=True) joined with the Open Targets
raw report (evidence_links): which source text(s) OT mapped to which MONDO id inside this PrimeKG node, and the OT
drugFromSource text(s) for this drug.
Output: out/ev_links.parquet (one row per pair x nct x (text, OT id) inside node), out/ev_rows.parquet (pair x nct).
"""
import json

import pandas as pd

from common import O, W, load

p, tv, dr, ds = load()
el = pd.read_parquet(W / "evidence_links.parquet")
el = el[el.source == "ClinicalTrials.gov"].copy()
el["nct"] = el.report.str.upper()
el["disease"] = el.disease.astype(str)

ev = tv[tv.ev & tv.split.isin(["train", "val", "test"])].copy()
ev = ev.merge(p[["drug_id", "disease_id", "drug_name", "disease_name", "first_date", "flag_planned_only",
                 "flag_comparator_only", "flag_r4_candidate", "flag_level3", "v121_reason"]],
              on=["drug_id", "disease_id"], how="left")
ev.to_parquet(O / "ev_rows.parquet")
print("ev rows", ev.split.value_counts().to_dict())

key = el.set_index(["drug", "disease", "nct"])
rows = []
miss = 0
elg = {k: g for k, g in el.groupby(["drug", "disease", "nct"])}
for r in ev.itertuples(index=False):
    g = elg.get((r.drug_id, r.disease_id, r.nct))
    members = {f"MONDO_{int(m):07d}" for m in r.disease_id.split("_")}
    if g is None:
        miss += 1
        rows.append({"drug_id": r.drug_id, "disease_id": r.disease_id, "nct": r.nct, "split": r.split,
                     "text": r.disease_from_source, "ot_id": None, "in_node": None, "drug_texts": None, "n_conditions": None})
        continue
    seen = set()
    for x in g.itertuples(index=False):
        dl = json.loads(x.diseases)
        dtexts = sorted({d.get("drugFromSource") or "" for d in json.loads(x.drugs) if d.get("drugId") == x.drugId_ot})
        for d in dl:
            did = d.get("diseaseId")
            if did in members and (d.get("diseaseFromSource"), did) not in seen:
                seen.add((d.get("diseaseFromSource"), did))
                rows.append({"drug_id": r.drug_id, "disease_id": r.disease_id, "nct": r.nct, "split": r.split,
                             "text": d.get("diseaseFromSource"), "ot_id": did, "in_node": True,
                             "drug_texts": "|".join(dtexts), "n_conditions": len(dl),
                             "all_conditions": " | ".join(f"{e.get('diseaseFromSource')}={e.get('diseaseId')}" for e in dl)[:1500]})
out = pd.DataFrame(rows)
out.to_parquet(O / "ev_links.parquet")
print("link rows", len(out), "| ev rows without OT link", miss)
print(out.groupby("split").agg(rows=("nct", "size"), texts=("text", "nunique"), ids=("ot_id", "nunique")))
