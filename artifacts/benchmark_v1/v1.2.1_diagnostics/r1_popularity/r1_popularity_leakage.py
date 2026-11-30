"""R1 data diagnostics re-computed on Benchmark v1.2.1 (same definitions as G0 / 261022 scripts/g1_options.py).

popularity: drug train degree = # train positive pairs of the drug; top10% = first len(deg)//10 drugs of
            value_counts() (G0 definition). Share of val/test pairs whose drug is in that set.
leakage:    val/test pairs that already have a PrimeKG direct drug-disease relation (pairs.primekg_direct_relations).
v1.1 / v1.2 columns are recomputed from split_v11 / split_v12 in the same pairs table for comparison.
Usage: python -I r1_popularity_leakage.py <Benchmark_v1.2.1 dir> <out dir>
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

bench, out = Path(sys.argv[1]), Path(sys.argv[2])
p = pd.read_parquet(bench / "data/pairs.parquet")
g = pd.read_parquet(bench / "data/graph_train.parquet", columns=["relation"])
DD = {"indication", "contraindication", "off-label use"}


def gini(x):
    x = np.sort(np.asarray(x, float)); n = len(x)
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def stats(col):
    s = p[col]
    tr, va, te = p[s == "train"], p[s == "val"], p[s == "test"]
    deg = tr.drug_index.value_counts()
    res = {"train_pairs": len(tr), "val_pairs": len(va), "test_pairs": len(te),
           "train_drugs": len(deg), "train_degree_gini": round(gini(deg.values), 3),
           "train_degree_median_all_train_drugs": float(deg.median())}
    for q in (1, 5, 10):
        top = set(deg.index[: max(1, len(deg) * q // 100)])
        res[f"top{q}pct_drugs"] = len(top)
        res[f"top{q}pct_share_of_train_pairs"] = round(tr.drug_index.isin(top).mean(), 3)
        for nm, d in (("val", va), ("test", te)):
            k = int(d.drug_index.isin(top).sum())
            res[f"{nm}_pairs_with_top{q}pct_drug"] = k
            res[f"{nm}_share_top{q}pct"] = round(k / len(d), 3)
    # tie-robust variant: degree >= degree of the 10%-th drug
    thr = deg.iloc[max(1, len(deg) // 10) - 1]
    res["top10pct_degree_threshold"] = int(thr)
    res["test_share_degree_ge_threshold"] = round(te.drug_index.map(deg).fillna(0).ge(thr).mean(), 3)
    res["train_degree_median_test_drugs"] = float(te.drug_index.map(deg).fillna(0).median())
    res["test_pairs_drug_unseen_in_train"] = int((~te.drug_index.isin(deg.index)).sum())
    # warm / cold test diseases (disease has >=1 train positive)
    warm = te.disease_index.isin(set(tr.disease_index))
    top10 = set(deg.index[: max(1, len(deg) // 10)])
    for nm, m in (("warm", warm), ("cold", ~warm)):
        d = te[m]
        res[f"test_{nm}_diseases"] = int(d.disease_index.nunique())
        res[f"test_{nm}_pairs"] = len(d)
        res[f"test_{nm}_share_top10pct"] = round(d.drug_index.isin(top10).mean(), 3) if len(d) else None
    # PrimeKG direct-relation leakage
    for nm, d in (("val", va), ("test", te)):
        rel = d.primekg_direct_relations.fillna("")
        res[f"{nm}_pairs_with_primekg_direct"] = int((rel != "").sum())
        res[f"{nm}_share_primekg_direct"] = round((rel != "").mean(), 3)
        res[f"{nm}_primekg_direct_by_relation"] = {r: int(rel.str.split(";").map(lambda l: r in l).sum()) for r in sorted(DD)}
    return res


r = {"v1.1": stats("split_v11"), "v1.2": stats("split_v12"), "v1.2.1": stats("split")}
r["graph_train_drug_disease_edges"] = int(g.relation.isin(DD).sum())
out.mkdir(parents=True, exist_ok=True)
(out / "r1_stats.json").write_text(json.dumps(r, indent=2, ensure_ascii=False))
pd.DataFrame({k: v for k, v in r.items() if isinstance(v, dict)}).to_csv(out / "r1_stats.csv")
print(json.dumps(r, indent=1, ensure_ascii=False))
