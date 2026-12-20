"""Step 8 (checks b, k): for each val/test pair, the same drug's TRAIN pairs on related nodes.
 (b) same OT source text (or same NCT) mapped to another node where the same drug is train
 (k) hierarchy: train node below this node (subtype already known -> 'B' candidate), above (parent known), via MONDO
     ancestors of node members (Open Targets disease index).
Output: out/level_checks.parquet (pair-level) and out/level_details.csv (one row per (pair, related train node)).
"""
import pandas as pd
import pyarrow.parquet as pq

from common import O, OTD, load

p, tv, dr, ds = load()
dz = pq.read_table(OTD, columns=["id", "ancestors"]).to_pandas().set_index("id")
anc = {i: set(a if a is not None else []) for i, a in dz.ancestors.items()}
L = pd.read_parquet(O / "ev_links.parquet")
tv["text"] = tv.disease_from_source.astype(str).str.strip().str.lower()
L["text_l"] = L.text.astype(str).str.strip().str.lower()


def members(did):
    return {f"MONDO_{int(m):07d}" for m in did.split("_")}


def relation(a, b):
    """relation of node b to node a: 'below' if some member of b has a member of a as ancestor."""
    ma, mb = members(a), members(b)
    if any(anc.get(x, set()) & ma for x in mb):
        return "below"
    if any(anc.get(x, set()) & mb for x in ma):
        return "above"
    return None


train = p[p.split == "train"]
tr_by_drug = {d: g for d, g in train.groupby("drug_id")}
# texts / ncts per (drug, node) across all evidence rows of train pairs (any ev status: use trial_evidence)
tvt = tv[tv.split == "train"]
tr_text = tvt.groupby(["drug_id", "text"]).disease_id.apply(set).to_dict()
tr_nct = tvt.groupby(["drug_id", "nct"]).disease_id.apply(set).to_dict()
det, agg = [], []
for r in p[p.split.isin(["val", "test"])].itertuples(index=False):
    lk = L[(L.drug_id == r.drug_id) & (L.disease_id == r.disease_id)]
    texts = set(lk.text_l)
    ncts = set(lk.nct)
    same_text = set().union(*[tr_text.get((r.drug_id, t), set()) for t in texts]) if texts else set()
    same_nct = set().union(*[tr_nct.get((r.drug_id, n), set()) for n in ncts]) if ncts else set()
    g = tr_by_drug.get(r.drug_id)
    below, above = [], []
    if g is not None:
        for x in g.itertuples(index=False):
            rel = relation(r.disease_id, x.disease_id)
            st = x.disease_id in same_text
            sn = x.disease_id in same_nct
            if rel or st or sn:
                det.append({"drug": r.drug_name, "disease": r.disease_name, "split": r.split, "train_node": x.disease_name,
                            "relation": rel or "other", "same_text": st, "same_nct": sn, "drug_id": r.drug_id,
                            "disease_id": r.disease_id, "train_disease_id": x.disease_id,
                            "train_reason": x.known_source, "train_first_date": str(x.first_date)[:10]})
                if rel == "below":
                    below.append(x.disease_name)
                elif rel == "above":
                    above.append(x.disease_name)
    agg.append({"drug_id": r.drug_id, "disease_id": r.disease_id, "split": r.split,
                "b_same_text_train": ";".join(sorted(p.loc[(p.drug_id == r.drug_id) & p.disease_id.isin(same_text), "disease_name"]))[:300] if same_text else "",
                "b_same_nct_train": len(same_nct) > 0,
                "k_train_below": "; ".join(sorted(below))[:300], "k_train_above": "; ".join(sorted(above))[:300]})
pd.DataFrame(det).to_csv(O / "level_details.csv", index=False)
a = pd.DataFrame(agg)
a.to_parquet(O / "level_checks.parquet")
for s in ["test", "val"]:
    x = a[a.split == s]
    print(s, len(x), "same_text_train", (x.b_same_text_train != "").sum(), "same_nct_train", x.b_same_nct_train.sum(),
          "train_below", (x.k_train_below != "").sum(), "train_above", (x.k_train_above != "").sum())

# refinement (k, R10 'B' pattern): the trial disease named by the evidence text (its exact MONDO name match from s06,
# or OT's own id) is at or below a TRAIN node T of the same drug, T != this node, and T is below this node or shares it.
# i.e. the label repeats a subtype that was already a train answer.
TI = pd.read_parquet(O / "text_id_classes.parquet")
hits_of = {(t, i): set(h.split(";")) - {""} for t, i, h in zip(TI.text, TI.ot_id, TI.text_hits.fillna(""))}
tr_nodes = train.groupby("drug_id").disease_id.apply(list).to_dict()
sub = []
for r in a.itertuples(index=False):
    lk = L[(L.drug_id == r.drug_id) & (L.disease_id == r.disease_id)]
    hits, allsub = set(), True
    for nct, g in lk.groupby("nct"):
        ok = False
        for t, oid in zip(g.text, g.ot_id):
            terms = hits_of.get((t, oid), set()) | {oid}
            for tn in tr_nodes.get(r.drug_id, []):
                if tn == r.disease_id:
                    continue
                mt = members(tn)
                if relation(r.disease_id, tn) != "below" and not (mt & members(r.disease_id)):
                    continue
                if any(x in mt or (anc.get(x, set()) & mt) for x in terms):
                    hits.add(tn); ok = True
        allsub &= ok
    sub.append({"k_ev_in_train_node": "; ".join(sorted(p.loc[(p.drug_id == r.drug_id) & p.disease_id.isin(hits), "disease_name"]))[:300],
                "k_all_ev_in_train_node": bool(hits) and allsub})
a = pd.concat([a, pd.DataFrame(sub)], axis=1)
a.to_parquet(O / "level_checks.parquet")
for s in ["test", "val"]:
    x = a[a.split == s]
    print(s, "evidence disease at/below a train subtype node of same drug:", (x.k_ev_in_train_node != "").sum(),
          "| all evidence trials so:", x.k_all_ev_in_train_node.sum())
