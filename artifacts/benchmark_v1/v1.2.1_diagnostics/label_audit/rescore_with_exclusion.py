"""Rescore Recall@K after removing excluded test pairs (label-audit sensitivity analysis).

The excluded pairs are removed from the answers AND from the ranking (the remaining drugs move up), then Recall@K
is averaged over diseases that still have answers. Same rule as the audit (s17_outputs.py / s20_paired_boot_all.py).

Usage:
  python rescore_with_exclusion.py --pairs <Benchmark_v1.2.1/data/pairs.parquet> \
      --topk <run>/known_unknown/test/topk.parquet [--topk <seed1 topk> ...] \
      --exclude ../data/exclusion_test_X1c.csv [--exclude ../data/exclusion_test_X2c.csv ...] [--k 20]

  --topk: one file per seed (columns disease_id, drug_id, rank; ids are the integer node indices, as written by the
          official evaluator). Several files = seeds; per-disease recall is averaged over seeds first.
  --exclude: exclusion CSV(s) from ../data (columns drug_index, disease_index). Each is scored separately; "none" is
          always added and should match the official Recall@K.
Output: one line per exclusion list x cohort (all / warm / cold), printed and optionally saved with --out.
"""
import argparse

import numpy as np
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--pairs", required=True)
ap.add_argument("--topk", action="append", required=True)
ap.add_argument("--exclude", action="append", default=[])
ap.add_argument("--k", type=int, default=20)
ap.add_argument("--out")
a = ap.parse_args()

p = pd.read_parquet(a.pairs)
test = p[p.split == "test"]
pos_all = test.groupby("disease_index").drug_index.apply(set).to_dict()
train_d = set(p[p.split == "train"].disease_index)

tabs = []
for f in a.topk:
    t = pd.read_parquet(f)
    t["di"] = t.disease_id.astype(int)
    t["dr"] = t.drug_id.astype(int)
    tabs.append(t)

lists = {"none": set()}
for f in a.exclude:
    x = pd.read_csv(f)
    lists[f.replace("\\", "/").split("/")[-1].replace(".csv", "")] = set(zip(x.disease_index, x.drug_index))


def per_disease(t, excl, k):
    t = t[~t.set_index(["di", "dr"]).index.isin(excl)].copy()
    t["r2"] = t.groupby("di")["rank"].rank(method="first")
    top = t[t.r2 <= k].groupby("di").dr.apply(set).to_dict()
    out = {}
    for d, pos in pos_all.items():
        pos = {x for x in pos if (d, x) not in excl}
        if pos:
            out[d] = len(pos & top.get(d, set())) / len(pos)
    return pd.Series(out)


rows = []
for nm, ex in lists.items():
    r = pd.concat([per_disease(t, ex, a.k) for t in tabs], axis=1).mean(axis=1)
    for coh, idx in [("all", r.index), ("warm", [d for d in r.index if d in train_d]),
                     ("cold", [d for d in r.index if d not in train_d])]:
        rows.append({"exclusion": nm, "cohort": coh, "n_diseases": len(idx), f"recall@{a.k}": round(r.loc[idx].mean(), 4),
                     "excluded_pairs": len(ex), "seeds": len(tabs)})
D = pd.DataFrame(rows)
print(D.to_string(index=False))
if a.out:
    D.to_csv(a.out, index=False, encoding="utf-8")
