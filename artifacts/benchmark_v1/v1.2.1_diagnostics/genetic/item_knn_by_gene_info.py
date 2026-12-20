"""item-kNN test Recall@20 for diseases with and without disease-gene annotation.

    python artifacts/benchmark_v1/v1.2.1_diagnostics/genetic/item_knn_by_gene_info.py \
        outputs/eval_item_knn/known_unknown/test/per_disease.csv
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
d = pd.read_csv(sys.argv[1])
genes = set(pd.read_parquet(ROOT / "artifacts/benchmark_v1/v1.2.1/data/disease_genes.parquet").disease_index)
d["gene_info"] = d.disease_id.astype(int).isin(genes)
d = d[d["recall@20"].notna()]
print(d.groupby(["cohort", "gene_info"])["recall@20"].agg(["size", "mean"]).round(4).to_string())
