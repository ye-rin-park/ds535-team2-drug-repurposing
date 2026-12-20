"""item-kNN test Recall@20 by cohort and by whether the disease has disease genes.

Scoring is copied from models/export_scores.py (score_item_knn) and models/encoders/txgnn.py
(build_disease_similarity_topk) so that it runs without torch_geometric.

    python artifacts/benchmark_v1/v1.2.1_diagnostics/genetic/item_knn_by_gene_info.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1] / "v1.2.1"
K_NEIGHBOURS = 10
TOP_K = 20
TABLE2 = {"all": 0.0917, "warm": 0.0919, "cold": 0.0901}


def build_disease_similarity_topk(disease_genes_df, k=10):
    diseases = np.sort(disease_genes_df["disease_index"].unique())
    genes = np.sort(disease_genes_df["gene_index"].unique())
    d_pos = {d: i for i, d in enumerate(diseases)}
    g_pos = {g: i for i, g in enumerate(genes)}
    rows = disease_genes_df["disease_index"].map(d_pos).to_numpy()
    cols = disease_genes_df["gene_index"].map(g_pos).to_numpy()
    data = np.ones(len(rows), dtype=np.float32)
    M = sp.csr_matrix((data, (rows, cols)), shape=(len(diseases), len(genes)))
    inter = (M @ M.T).tocsr()
    gene_counts = np.asarray(M.sum(axis=1)).ravel()
    per_disease = {}
    inter_coo = inter.tocoo()
    for i, j, v in zip(inter_coo.row, inter_coo.col, inter_coo.data):
        if i == j:
            continue
        union = gene_counts[i] + gene_counts[j] - v
        sim = float(v / union) if union > 0 else 0.0
        per_disease.setdefault(i, []).append((j, sim))
    topk = {}
    for i, d in enumerate(diseases):
        sims = sorted(per_disease.get(i, []), key=lambda x: -x[1])[:k]
        topk[int(d)] = [(int(diseases[j]), s) for j, s in sims]
    return topk


def score_item_knn(bm, drug_idx_arr, disease_idx_arr, k=10):
    neighbor_topk = build_disease_similarity_topk(bm.load("disease_genes"), k=k)
    train = bm.train_positives()
    known_by_disease = {d: set(g) for d, g in train.groupby("disease_index")["drug_index"]}
    drug_row = {int(d): i for i, d in enumerate(drug_idx_arr)}
    scores = np.zeros((len(drug_idx_arr), len(disease_idx_arr)), dtype=float)
    for j, disease in enumerate(disease_idx_arr):
        for neighbor, sim in neighbor_topk.get(int(disease), ()):
            for drug in known_by_disease.get(neighbor, ()):
                i = drug_row.get(int(drug))
                if i is not None:
                    scores[i, j] += sim
    return scores


def main(bench_dir):
    sys.path.insert(0, str(bench_dir))
    import load_benchmark as bm

    cand = np.sort(np.array(bm.candidates("C2")))
    queries = bm.eval_queries("test")
    diseases = np.array(sorted(queries))
    scores = score_item_knn(bm, cand, diseases, k=K_NEIGHBOURS)

    warm = set(bm.train_positives()["disease_index"])
    with_genes = set(bm.load("disease_genes")["disease_index"])

    rows = []
    for j, d in enumerate(diseases):
        pos, removed = queries[d]
        pos = {int(x) for x in pos}
        keep = ~np.isin(cand, np.fromiter((int(x) for x in removed), dtype=np.int64, count=len(removed)))
        c, s = cand[keep], scores[keep, j]
        order = np.lexsort((c, -s))   # score descending, drug_index ascending
        top = set(c[order][:TOP_K].tolist())
        rows.append({"disease_index": int(d), "cohort": "warm" if d in warm else "cold",
                     "gene_info": "yes" if d in with_genes else "no",
                     "recall@20": len(pos & top) / len(pos)})
    per = pd.DataFrame(rows)

    got = {"all": per["recall@20"].mean(), "warm": per[per.cohort == "warm"]["recall@20"].mean(),
           "cold": per[per.cohort == "cold"]["recall@20"].mean()}
    for name in ("all", "warm", "cold"):
        print(f"{name:5s} {got[name]:.4f}  (Table 2: {TABLE2[name]:.4f})")

    out = (per.groupby(["cohort", "gene_info"])["recall@20"].agg(diseases="size", recall20="mean")
           .round(4).reset_index())
    print(out.to_string(index=False))
    out.to_csv(HERE / "item_knn_recall_by_gene_info.csv", index=False)


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else BENCH)
