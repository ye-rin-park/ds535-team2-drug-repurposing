"""Step 7 (check c): PrimeKG grouped nodes. For each node, find the 'root' member(s) whose MONDO label/exact synonym
equals the node name; then for every evidence link (pair x nct x OT id) say how the OT member relates to the root:
root | below_root (member is a descendant of root: subtype) | above_root | unrelated | single (not grouped) | no_root.
Output: out/grouped_nodes.csv (node-level), out/link_member_rel.parquet (link-level).
"""
import re

import pandas as pd
import pyarrow.parquet as pq

from common import O, OTD, load

p, tv, dr, ds = load()
dz = pq.read_table(OTD, columns=["id", "name", "exactSynonyms", "ancestors"]).to_pandas().set_index("id")


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def mid(m):
    return f"MONDO_{int(m):07d}"


def names(m):
    if m not in dz.index:
        return set()
    z = dz.loc[m]
    return {norm(z["name"])} | {norm(x) for x in (z.exactSynonyms if z.exactSynonyms is not None else [])}


anc = {i: set(a if a is not None else []) for i, a in dz.ancestors.items()}
node_rows, roots = [], {}
for r in ds.itertuples():
    mem = [mid(m) for m in r.disease_id.split("_")]
    if len(mem) < 2:
        continue
    root = [m for m in mem if norm(r.disease_name) in names(m)]
    roots[r.disease_id] = (mem, root)
    unrel = [dz.loc[m, "name"] for m in mem if m in dz.index and root and m not in root
             and not any(rt in anc.get(m, set()) or m in anc.get(rt, set()) for rt in root)]
    node_rows.append({"disease_id": r.disease_id, "node": r.disease_name, "n_members": len(mem), "root": ";".join(root),
                      "members": "; ".join(dz.loc[m, "name"] if m in dz.index else m for m in mem)[:600],
                      "n_unrelated": len(unrel), "unrelated": "; ".join(unrel)[:400]})
g = pd.DataFrame(node_rows)
sp = p.groupby("disease_id").split.value_counts().unstack(fill_value=0)
g = g.join(sp, on="disease_id")
g.to_csv(O / "grouped_nodes.csv", index=False)

L = pd.read_parquet(O / "ev_links.parquet")
rel = []
for r in L.itertuples(index=False):
    if r.disease_id not in roots:
        rel.append("single"); continue
    mem, root = roots[r.disease_id]
    m = r.ot_id
    if not root:
        rel.append("no_root")
    elif m in root:
        rel.append("root")
    elif any(rt in anc.get(m, set()) for rt in root):
        rel.append("below_root")
    elif any(m in anc.get(rt, set()) for rt in root):
        rel.append("above_root")
    else:
        rel.append("unrelated")
L["member_rel"] = rel
L["member_name"] = L.ot_id.map(lambda i: dz.loc[i, "name"] if i in dz.index else None)
L.to_parquet(O / "link_member_rel.parquet")
print("grouped nodes", len(g), "| root found", (g.root != "").sum(), "| with unrelated members", (g.n_unrelated > 0).sum())
for s in ["test", "val", "train"]:
    print(s, L[L.split == s].member_rel.value_counts().to_dict())
