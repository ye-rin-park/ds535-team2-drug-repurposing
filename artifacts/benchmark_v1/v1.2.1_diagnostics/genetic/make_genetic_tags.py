"""R6 genetic-evidence tags for Benchmark v1.2.1 val/test positive pairs.

Tag = does the drug's protein set overlap the disease's associated-gene set in the v1.2.1 package
(`drug_targets.parquet`, `disease_genes.parquet`; both PrimeKG, node indices already canonical after the v1.2 merge).

Two definitions, reported side by side (no choice is made here):
  target : drug proteins with kind == "target" only (efficacy targets)
  any    : drug proteins of any kind (target, enzyme, transporter, carrier)

Tag values (missing information is kept apart from "no overlap"):
  yes            overlap >= 1
  no             drug has >= 1 protein and disease has >= 1 gene, overlap = 0
  no_gene_info   disease has 0 genes in disease_genes
  no_target_info drug has 0 proteins of that definition (disease has genes)
  no_info_both   both empty

Pair universe and cohort/drug_group columns come from the team head/tail file
(artifacts/benchmark_v1/v1.2.1_diagnostics/head_tail/eval_pairs_head_tail.csv), so groups line up with R6/R9.

Usage: python make_genetic_tags.py <Benchmark_v1.2.1 dir> <eval_pairs_head_tail.csv> <out dir>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

bench, ht_path, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
D = bench / "data"

dt = pd.read_parquet(D / "drug_targets.parquet")
dg = pd.read_parquet(D / "disease_genes.parquet")
dis = pd.read_parquet(D / "diseases.parquet")[["disease_index", "disease_id", "disease_name"]]
ev = pd.read_csv(ht_path)

T_target = dt[dt.kind == "target"].groupby("drug_index").gene_index.agg(frozenset).to_dict()
T_any = dt.groupby("drug_index").gene_index.agg(frozenset).to_dict()
G = dg.groupby("disease_index").gene_index.agg(frozenset).to_dict()
EMPTY = frozenset()


def tag(n_t, n_g, n_o):
    if n_g == 0 and n_t == 0:
        return "no_info_both"
    if n_g == 0:
        return "no_gene_info"
    if n_t == 0:
        return "no_target_info"
    return "yes" if n_o > 0 else "no"


rows = []
for r in ev.itertuples(index=False):
    g = G.get(r.disease_index, EMPTY)
    rec = {"n_disease_genes": len(g)}
    for name, T in (("target", T_target), ("any", T_any)):
        t = T.get(r.drug_index, EMPTY)
        o = t & g
        rec[f"n_drug_proteins_{name}"] = len(t)
        rec[f"n_overlap_{name}"] = len(o)
        rec[f"overlap_score_{name}"] = round(len(o) / np.sqrt(len(t) * len(g)), 6) if t and g else 0.0
        rec[f"genetic_{name}"] = tag(len(t), len(g), len(o))
    rows.append(rec)
out_df = pd.concat([ev.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
out_df = out_df.merge(dis[["disease_index", "disease_name"]], on="disease_index", how="left")
# PrimeKG grouped disease node: node_id joins several MONDO numbers with "_"
out_df["disease_grouped_node"] = out_df.disease_id.astype(str).str.contains("_")
out_df["n_grouped_members"] = out_df.disease_id.astype(str).str.count("_") + 1
assert len(out_df) == len(ev)
out_df.to_csv(out / "eval_pairs_genetic.csv", index=False)

# counts: split x cohort x drug_group x tag, for both definitions
cnt = []
for name in ("target", "any"):
    col = f"genetic_{name}"
    for sp in ("val", "test"):
        e = out_df[out_df.split == sp]
        for coh in ("all", "warm", "cold"):
            x = e if coh == "all" else e[e.disease_cohort == coh]
            for grp in ("all", "head", "tail"):
                y = x if grp == "all" else x[x.drug_group == grp]
                vc = y[col].value_counts()
                for k in ("yes", "no", "no_gene_info", "no_target_info", "no_info_both"):
                    cnt.append({"definition": name, "split": sp, "cohort": coh, "drug_group": grp, "tag": k,
                                "pairs": int(vc.get(k, 0)), "share": round(vc.get(k, 0) / len(y), 3) if len(y) else np.nan,
                                "diseases_with_>=1": int(y.loc[y[col] == k, "disease_index"].nunique())})
pd.DataFrame(cnt).to_csv(out / "genetic_counts.csv", index=False)
print("eval pairs:", len(out_df), out_df.split.value_counts().to_dict())
