"""Table 11: model - Popularity in test Recall@20 after removing audited test pairs.

Removed pairs are dropped from the positives and from the ranking. Per-disease recall is averaged
over seeds, then diseases are resampled (paired bootstrap, 5,000 draws).

    python artifacts/benchmark_v1/v1.2.1_diagnostics/label_audit/table11_label_sensitivity.py
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DIAG = HERE.parent
ROOT = DIAG.parents[2]

MODELS = {
    "Popularity": ["popularity_N0_seed0"],
    "LightGCN": [f"lightgcn_N0_seed{s}" for s in range(3)],
    "R-GCN + KG contrast": [f"rgcn_kgcontrast0.1_N0_seed{s}" for s in range(3)],
    "TxGNN-lite": [f"txgnn_N0_seed{s}" for s in range(3)],
    "DRDM-lite": [f"drdm_N0_seed{s}" for s in range(3)],
}
LISTS = ["none", "X1", "X1c", "X2", "X2c"]   # keep this order, the draws depend on it
COHORTS = ["all", "cold", "warm"]


def per_disease(t, excl, pos_all, k):
    t = t[~t.set_index(["di", "dr"]).index.isin(excl)].copy()
    t["r2"] = t.groupby("di")["rank"].rank(method="first")
    top = t[t.r2 <= k].groupby("di").dr.apply(set).to_dict()
    out = {}
    for d, pos in pos_all.items():
        pos = {x for x in pos if (d, x) not in excl}
        if pos:
            out[d] = len(pos & top.get(d, set())) / len(pos)
    return pd.Series(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pairs", default=str(ROOT / "artifacts/benchmark_v1/v1.2.1/data/pairs.parquet"))
    ap.add_argument("--topk-dir", default=str(DIAG / "topk_test"))
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument("--draws", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=20261207)
    ap.add_argument("--out", default=str(HERE / "table11_paired_bootstrap.csv"))
    a = ap.parse_args()

    p = pd.read_parquet(a.pairs)
    test = p[p.split == "test"]
    pos_all = test.groupby("disease_index").drug_index.apply(set).to_dict()
    train_d = set(p[p.split == "train"].disease_index)

    excl = {"none": set()}
    for nm in LISTS[1:]:
        x = pd.read_csv(HERE / f"exclusion_test_{nm}.csv")
        excl[nm] = set(zip(x.disease_index, x.drug_index))

    tabs = {}
    for m, stems in MODELS.items():
        tabs[m] = []
        for st in stems:
            t = pd.read_parquet(Path(a.topk_dir) / f"{st}.parquet")
            t["di"] = t.disease_id.astype(int)
            t["dr"] = t.drug_id.astype(int)
            tabs[m].append(t)

    rng = np.random.default_rng(a.seed)
    rows = []
    for nm in LISTS:
        ex = excl[nm]
        pdis = {m: pd.concat([per_disease(t, ex, pos_all, a.k) for t in ts], axis=1).mean(axis=1)
                for m, ts in tabs.items()}
        for coh in COHORTS:
            idx = list(pdis["Popularity"].index)
            if coh == "cold":
                idx = [d for d in idx if d not in train_d]
            elif coh == "warm":
                idx = [d for d in idx if d in train_d]
            draws = [rng.integers(0, len(idx), len(idx)) for _ in range(a.draws)]
            for m in tabs:
                if m == "Popularity":
                    continue
                diff = (pdis[m].loc[idx] - pdis["Popularity"].loc[idx]).to_numpy()
                bs = np.array([diff[d].mean() for d in draws])
                lo, hi = np.percentile(bs, 2.5), np.percentile(bs, 97.5)
                rows.append({
                    "exclusion": nm, "excluded_pairs": len(ex), "cohort": coh, "n_diseases": len(idx), "model": m,
                    "model_recall20": round(pdis[m].loc[idx].mean(), 4),
                    "popularity_recall20": round(pdis["Popularity"].loc[idx].mean(), 4),
                    "diff": round(diff.mean(), 4), "ci_low": round(lo, 4), "ci_high": round(hi, 4),
                    "verdict": "better" if lo > 0 else "worse" if hi < 0 else "not distinguished",
                })
    D = pd.DataFrame(rows)
    D.to_csv(a.out, index=False, encoding="utf-8")

    L = D[D.model == "LightGCN"].set_index(["exclusion", "cohort"])
    print("LightGCN - Popularity, test Recall@20")
    for nm in ["none", "X1", "X2"]:
        n = "/".join(str(L.loc[(nm, c), "n_diseases"]) for c in ["all", "warm", "cold"])
        cells = "  ".join(
            f"{c} {L.loc[(nm, c), 'diff']:+.4f} [{L.loc[(nm, c), 'ci_low']:+.3f}, {L.loc[(nm, c), 'ci_high']:+.3f}]"
            for c in ["all", "warm", "cold"])
        print(f"  {nm:5s} ({len(excl[nm]):3d} removed)  {n:11s}  {cells}")
    print(f"saved {a.out}")


if __name__ == "__main__":
    main()
