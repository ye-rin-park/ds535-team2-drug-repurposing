"""Popularity Recall@K by genetic tag (test & val), same method as the team head/tail README:
for each disease, Recall@K = (# positives in the group with rank <= K) / (# positives in the group);
average over diseases with >= 1 positive in that group. Positives outside C2 (rank missing) count as misses.

Inputs: popularity_positive_ranks.parquet (made by make_head_tail.py), eval_pairs_genetic.csv
Usage: python popularity_by_genetic.py <popularity_positive_ranks.parquet> <eval_pairs_genetic.csv> <out csv>
"""
import sys

import pandas as pd

pr = pd.read_parquet(sys.argv[1])
ev = pd.read_csv(sys.argv[2])
keys = ["split", "disease_index", "drug_index"]
m = pr.merge(ev[keys + ["disease_cohort", "drug_group", "genetic_target", "genetic_any"]], on=keys, how="left")
assert m.genetic_target.notna().all() and len(m) == len(pr)

rows = []
for K in (10, 20, 50):
    m["hit"] = m["rank"].notna() & (m["rank"] <= K)
    for sp in ("val", "test"):
        for coh in ("all", "warm", "cold"):
            x = m[m.split == sp] if coh == "all" else m[(m.split == sp) & (m.disease_cohort == coh)]
            for name in ("target", "any"):
                for g in ["(all)", "yes", "no", "no_gene_info", "no_target_info", "no_info_both"]:
                    y = x if g == "(all)" else x[x[f"genetic_{name}"] == g]
                    per = y.groupby("disease_index").hit.mean()
                    rows.append({"K": K, "split": sp, "cohort": coh, "definition": name, "tag": g,
                                 "positives": len(y), "diseases": per.size,
                                 "popularity_recall": round(per.mean(), 4) if per.size else None})
pd.DataFrame(rows).to_csv(sys.argv[3], index=False)
