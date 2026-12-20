"""Table 12: how much the top-20 lists of the 70 cold test diseases differ between diseases.

    python artifacts/benchmark_v1/v1.2.1_diagnostics/cold_top20/table12_cold_top20_variation.py
"""
import argparse
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DIAG = HERE.parent
ROOT = DIAG.parents[2]

MODELS = {
    "Popularity": ["popularity_N0_seed0"],
    "R-GCN + KG contrast": [f"rgcn_kgcontrast0.1_N0_seed{s}" for s in range(3)],
    "TxGNN-lite": [f"txgnn_N0_seed{s}" for s in range(3)],
    "DRDM-lite": [f"drdm_N0_seed{s}" for s in range(3)],
    "LightGCN": [f"lightgcn_N0_seed{s}" for s in range(3)],
}


def top_sets(path, diseases, k):
    t = pd.read_parquet(path)
    t["di"] = t.disease_id.astype(int)
    t["dr"] = t.drug_id.astype(int)
    t = t[t.di.isin(diseases) & (t["rank"] <= k)]
    return t.groupby("di").dr.agg(set).to_dict()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default=str(ROOT / "artifacts/benchmark_v1/v1.2.1/data/pairs.parquet"))
    ap.add_argument("--topk-dir", default=str(DIAG / "topk_test"))
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--out", default=str(HERE / "cold_top20_variation.csv"))
    a = ap.parse_args()

    p = pd.read_parquet(a.pairs)
    test = p[p.split == "test"]
    pos = test.groupby("disease_index").drug_index.apply(set).to_dict()
    cold = sorted(set(test.disease_index) - set(p[p.split == "train"].disease_index))
    pairs = list(itertools.combinations(cold, 2))

    pop = top_sets(Path(a.topk_dir) / "popularity_N0_seed0.parquet", cold, a.k)
    rows = []
    for m, stems in MODELS.items():
        for s, st in enumerate(stems):
            T = top_sets(Path(a.topk_dir) / f"{st}.parquet", cold, a.k)
            rows.append({
                "model": m, "seed": s,
                "pairwise_overlap": np.mean([len(T[x] & T[y]) / a.k for x, y in pairs]),
                "distinct_drugs": len(set().union(*T.values())),
                "overlap_with_popularity": np.mean([len(T[d] & pop[d]) / a.k for d in cold]),
                "cold_recall20": np.mean([len(pos[d] & T[d]) / len(pos[d]) for d in cold]),
            })
    D = pd.DataFrame(rows)
    D.round(4).to_csv(a.out, index=False, encoding="utf-8")

    def span(v, fmt):
        lo, hi = fmt.format(v.min()), fmt.format(v.max())
        return lo if lo == hi else f"{lo}-{hi}"

    print(f"{len(cold)} cold test diseases, top-{a.k}, min-max over seeds")
    print(f"  {'model':20s} {'pairwise':10s} {'distinct':9s} {'with Pop.':10s} recall@{a.k}")
    for m in MODELS:
        g = D[D.model == m]
        print(f"  {m:20s} {span(g.pairwise_overlap, '{:.2f}'):10s} {span(g.distinct_drugs, '{:d}'):9s} "
              f"{span(g.overlap_with_popularity, '{:.2f}'):10s} {g.cold_recall20.mean():.4f}")
    print(f"saved {a.out}")


if __name__ == "__main__":
    main()
