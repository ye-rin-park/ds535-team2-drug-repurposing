"""Step 12 (check i, K10): classify CT.gov search hits (start <= 2021-06-30) per val/test pair.
A hit is 'strong' when: INTERVENTIONAL, actually started (ACTUAL start, or no type with a status that means it ran),
not WITHDRAWN, the drug is an intervention in a non-comparator arm (not only in every arm of an add-on design), and
a node disease name (member MONDO names/synonyms incl. descendants) appears in its conditions or title.
'weak' = interventional and started but drug role or disease match is not clean.
Output: out/k10_hits.csv (pair x hit), out/k10_pairs.parquet
"""
import pandas as pd

from common import O, JCache, load
from drugsyn import build, mentions, norm
from kw import CMP
from s04_ctgov_search import cond_terms

p, tv, dr, ds = load()
L = pd.read_parquet(O / "ev_links.parquet")
cache = JCache("ctgov_search")
names = build(dr)
import s10_terms  # noqa: E402  node_terms/grams helpers

RAN = {"COMPLETED", "TERMINATED", "ACTIVE_NOT_RECRUITING", "RECRUITING", "ENROLLING_BY_INVITATION", "SUSPENDED", "UNKNOWN"}
tv_by_pair = tv.groupby(["drug_id", "disease_id"]).nct.apply(set).to_dict()
tv_by_drug = tv.groupby(["drug_id", "nct"]).disease_id.apply(set).to_dict()
dname = ds.set_index("disease_id").disease_name
rows, agg = [], []
for r in p[p.split.isin(["test", "val"])].itertuples(index=False):
    texts = L[(L.drug_id == r.drug_id) & (L.disease_id == r.disease_id)].text.value_counts().index.tolist()
    keys = [f"{r.drug_name}||{c}" for c in cond_terms(r.disease_name, texts)]
    if not all(k in cache for k in keys):
        agg.append({"drug_id": r.drug_id, "disease_id": r.disease_id, "split": r.split, "searched": False}); continue
    hits = {}
    for k in keys:
        for h in cache[k]:
            hits.setdefault(h["nct"], h)
    nm = names.get(r.drug_id, {norm(r.drug_name)})
    terms = s10_terms.node_terms(r.disease_id)
    strong, weak = [], []
    for n, h in hits.items():
        inter = h.get("type") == "INTERVENTIONAL"
        st = h.get("status")
        started = st != "WITHDRAWN" and (h.get("start_type") == "ACTUAL" or (h.get("start_type") is None and st in RAN))
        ivs = [i for i in h.get("interventions", []) if any(mentions(x, nm) for x in [i.get("name") or ""] + list(i.get("other") or []))]
        labels = set()
        for i in ivs:
            labels |= set(i.get("arms") or [])
        arms = h.get("arms", [])
        in_arms = [a for a in arms if a.get("label") in labels]
        if not ivs:
            role = "drug_not_in_interventions"
        elif arms and in_arms and {a.get("type") for a in in_arms} <= CMP and any(a.get("type") == "EXPERIMENTAL" for a in arms if a not in in_arms):
            role = "comparator_only"
        elif arms and len(in_arms) == len(arms) and len(arms) >= 2:
            role = "all_arms"
        else:
            role = "tested"
        cond_hit = terms & s10_terms.grams(" ; ".join(h.get("conditions", [])) + " ; " + (h.get("title") or ""))
        other_nodes = tv_by_drug.get((r.drug_id, n), set()) - {r.disease_id}
        in_pair = n in tv_by_pair.get((r.drug_id, r.disease_id), set())
        cls = "strong" if (inter and started and role in ("tested", "all_arms") and cond_hit) else (
            "weak" if (inter and started and role != "drug_not_in_interventions") else "no")
        rows.append({"drug": r.drug_name, "disease": r.disease_name, "split": r.split, "nct": n, "cls": cls,
                     "start": h.get("start"), "start_type": h.get("start_type"), "submitted": h.get("submitted"),
                     "status": st, "type": h.get("type"), "phases": ",".join(h.get("phases") or []), "role": role,
                     "cond_hit": ";".join(sorted(cond_hit, key=len, reverse=True)[:2]), "conditions": "; ".join(h.get("conditions", []))[:150],
                     "title": (h.get("title") or "")[:150], "in_bench_this_pair": in_pair,
                     "in_bench_other_nodes": "; ".join(sorted(dname.get(x, x) for x in other_nodes))[:150],
                     "drug_id": r.drug_id, "disease_id": r.disease_id})
        (strong if cls == "strong" else weak if cls == "weak" else []).append(n)
    agg.append({"drug_id": r.drug_id, "disease_id": r.disease_id, "split": r.split, "searched": True, "n_hits": len(hits),
                "k10_strong": ";".join(sorted(strong)), "k10_weak": ";".join(sorted(weak))})
pd.DataFrame(rows).to_csv(O / "k10_hits.csv", index=False)
a = pd.DataFrame(agg)
a.to_parquet(O / "k10_pairs.parquet")
for s in ["test", "val"]:
    x = a[(a.split == s) & a.searched]
    print(s, "searched", len(x), "of", (a.split == s).sum(), "| >=1 strong", (x.k10_strong != "").sum(),
          "| weak only", ((x.k10_strong == "") & (x.k10_weak != "")).sum())
