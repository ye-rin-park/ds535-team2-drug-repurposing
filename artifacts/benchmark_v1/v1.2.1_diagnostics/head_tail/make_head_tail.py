"""Head/tail drug labels for Benchmark v1.2.1 (R1 definition: train-popularity top 10%).

head = drug train_degree (# train positive pairs) >= HEAD_MIN_DEGREE (=24, the degree of the 263rd drug = len(train drugs)//10).
Using a degree threshold keeps tied drugs together (274 drugs, 10.4% of 2,632 train drugs); tail = everything else.
Also writes a Popularity positive-rank table (test & val, known+unknown filter, C2) as a reference run.
Usage: python -I make_head_tail.py <Benchmark_v1.2.1 dir> <out dir>
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

bench, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
sys.path.insert(0, str(bench))
import load_benchmark as lb  # noqa: E402

HEAD_MIN_DEGREE = 24
d = lb.load("drugs")[["drug_index", "drug_id", "drug_name", "train_degree", "in_C2"]].copy()
tr = lb.load("pairs").query("split == 'train'")
deg = tr.drug_index.value_counts()
assert (d.set_index("drug_index").train_degree.reindex(deg.index) == deg).all()
assert deg.iloc[len(deg) // 10 - 1] == HEAD_MIN_DEGREE
d["popularity_rank"] = d.train_degree.rank(ascending=False, method="min").astype(int)
d["drug_group"] = np.where(d.train_degree >= HEAD_MIN_DEGREE, "head", "tail")
d.sort_values(["train_degree", "drug_index"], ascending=[False, True]).to_csv(out / "drug_head_tail.csv", index=False)

p = lb.load("pairs")
ev = p[p.split.isin(["val", "test"])][["split", "disease_index", "drug_index", "disease_id", "drug_id"]].copy()
ev = ev.merge(d[["drug_index", "drug_name", "train_degree", "drug_group", "in_C2"]], on="drug_index", how="left")
warm = set(tr.disease_index)
ev["disease_cohort"] = np.where(ev.disease_index.isin(warm), "warm", "cold")
ev.sort_values(["split", "disease_index", "drug_index"]).to_csv(out / "eval_pairs_head_tail.csv", index=False)

# summary
rows = []
for sp in ("val", "test"):
    e = ev[ev.split == sp]
    for coh in ("all", "warm", "cold"):
        x = e if coh == "all" else e[e.disease_cohort == coh]
        for g in ("head", "tail"):
            y = x[x.drug_group == g]
            rows.append({"split": sp, "cohort": coh, "drug_group": g, "pairs": len(y),
                         "share_of_pairs": round(len(y) / len(x), 3), "diseases_with_>=1": y.disease_index.nunique()})
s = pd.DataFrame(rows)
s.to_csv(out / "head_tail_counts.csv", index=False)
print(f"head drugs: {(d.drug_group == 'head').sum()} (train_degree >= {HEAD_MIN_DEGREE}); C2 tail drugs: {((d.drug_group == 'tail') & d.in_C2).sum()}")
print(s.to_string(index=False))

# Popularity reference positive ranks (same rule as the official baseline: score = train degree, ties -> drug_index asc)
cand = lb.candidates("C2")
score = d.set_index("drug_index").train_degree.reindex(cand).fillna(0).to_numpy()
order = cand[np.lexsort((cand, -score))]  # descending score, then drug_index ascending
rank_of = {int(x): i + 1 for i, x in enumerate(order)}
pr = []
for sp in ("val", "test"):
    for dis, (pos, drop) in lb.eval_queries(sp, "known+unknown").items():
        drop = drop - pos
        kept = [x for x in order if x not in drop]
        r = {int(x): i + 1 for i, x in enumerate(kept)}
        for dr in pos:
            pr.append({"split": sp, "disease_index": dis, "drug_index": dr, "rank": r.get(dr), "n_candidates": len(kept)})
pr = pd.DataFrame(pr)
pr.to_parquet(out / "popularity_positive_ranks.parquet", index=False)
