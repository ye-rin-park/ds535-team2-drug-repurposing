"""Step 15 (check j): FDA label candidates per val/test pair.
 - openFDA label (cache/fda_label.jsonl) indications text mentions a node term (member/descendant MONDO names, exact or
   related synonyms) or the pair's OT source text.
 - dates from local Drugs@FDA dump (2026-11-06): ORIG approval of the label's application(s); EFFICACY supplements
   approved after 2021-06-30 (an indication may have been added after the cutoff).
 j_status: orig_before_cutoff_no_later_efficacy | efficacy_suppl_after_cutoff | orig_after_cutoff | no_appl_date
The indication's own approval date is NOT verified here (labels are current versions) -> treat as candidate.
Output: out/fda_pairs.parquet
"""
import json

import pandas as pd

from common import M, O, JCache, load
from s10_terms import grams, node_terms

p, tv, dr, ds = load()
fda = JCache("fda_label")
L = pd.read_parquet(O / "ev_links.parquet")
d = json.load(open(M / "data/drugsatfda_20261109/extracted/drug-drugsfda-0001-of-0001.json", encoding="utf-8"))
appl = {}
for r in d["results"]:
    subs = r.get("submissions", [])
    orig = [s.get("submission_status_date") for s in subs if s.get("submission_type") == "ORIG" and s.get("submission_status") == "AP"]
    eff = [s.get("submission_status_date") for s in subs if s.get("submission_class_code") == "EFFICACY" and s.get("submission_status") == "AP"]
    appl[r["application_number"]] = (min(orig) if orig else None, sorted(eff))
rows = []
for r in p[p.split.isin(["test", "val"])].itertuples(index=False):
    labs = fda[r.drug_name] if r.drug_name in fda else None
    if labs is None:
        rows.append({"drug_id": r.drug_id, "disease_id": r.disease_id, "j_fetched": False}); continue
    texts = {t.lower() for t in L[(L.drug_id == r.drug_id) & (L.disease_id == r.disease_id)].text.dropna()}
    nt = node_terms(r.disease_id) | {t for t in texts if len(t) >= 5}
    hits = []
    for lb in labs:
        h = nt & grams(lb.get("ind", ""))
        if h:
            hits.append((lb, sorted(h, key=len, reverse=True)[0]))
    if not hits:
        rows.append({"drug_id": r.drug_id, "disease_id": r.disease_id, "j_fetched": True, "j_label_mention": False}); continue
    apps = sorted({a for lb, _ in hits for a in lb.get("appl", [])})
    origs = [appl[a][0] for a in apps if a in appl and appl[a][0]]
    effs = [e for a in apps if a in appl for e in appl[a][1] if e > "20210630"]
    o = min(origs) if origs else None
    st = ("no_appl_date" if not o else "orig_after_cutoff" if o > "20210630" else
          "efficacy_suppl_after_cutoff" if effs else "orig_before_cutoff_no_later_efficacy")
    lb, term = hits[0]
    k = lb["ind"].lower().find(term.split()[0])
    rows.append({"drug_id": r.drug_id, "disease_id": r.disease_id, "j_fetched": True, "j_label_mention": True,
                 "j_term": term, "j_appl": ";".join(apps)[:200], "j_orig": o, "j_eff_after": ";".join(sorted(set(effs)))[:100],
                 "j_status": st, "j_snippet": lb["ind"][max(0, k - 100):k + 150].replace("\n", " ")})
f = pd.DataFrame(rows)
f.to_parquet(O / "fda_pairs.parquet")
x = f.merge(p[["drug_id", "disease_id", "split"]], on=["drug_id", "disease_id"])
for s in ["test", "val"]:
    y = x[x.split == s]
    print(s, "fetched", int(y.j_fetched.sum()), "| label mentions node", int(y.j_label_mention.fillna(False).sum()),
          y.j_status.value_counts().to_dict())
