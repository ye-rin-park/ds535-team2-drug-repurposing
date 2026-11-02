"""Popularity / Degree-product baseline 평가.

train_rgcn_skeleton.py와 **동일한 random_split_pairs(seed) 호출**을 그대로 써서
R-GCN과 정확히 같은 train/val/test 분할로 평가한다 — 그래야 "R-GCN이 popularity
baseline보다 얼마나 더 잘하는가"를 직접 비교할 수 있다 (오늘 대화에서 나온
popularity shortcut 검증 목적).
"""

import argparse
import time

import numpy as np
from sklearn.metrics import roc_auc_score

from baselines import compute_degree_from_pairs, make_degree_product_scorer, make_popularity_scorer
from data_loading import extract_drug_disease_positive_edges, load_primekg, node_ids_by_type
from negative_sampling import sample_random_negatives
from splits import random_split_pairs
from subgraph import build_small_subgraph, use_full_graph


def evaluate_scorer(score_fn, pos_df_split, drug_ids, disease_ids, all_pos_pairs, seed):
    n = len(pos_df_split)
    pos_pairs = list(zip(pos_df_split["drug_index"].tolist(), pos_df_split["disease_index"].tolist()))

    neg_edge_index = sample_random_negatives(drug_ids, disease_ids, all_pos_pairs, num_neg=n, seed=seed)
    neg_pairs = list(zip(neg_edge_index[0].tolist(), neg_edge_index[1].tolist()))

    scores = [score_fn(d, s) for d, s in pos_pairs] + [score_fn(d, s) for d, s in neg_pairs]
    labels = np.concatenate([np.ones(n), np.zeros(n)])
    return roc_auc_score(labels, scores)


def main(args):
    print(f"loading {args.kg_path} ...")
    t0 = time.time()
    df = load_primekg(args.kg_path)
    print(f"  loaded {len(df):,} edges in {time.time() - t0:.1f}s")

    if args.full_graph:
        print("using full graph ...")
        sub_df, _, new2old = use_full_graph(df)
    else:
        print("extracting drug/disease/gene-protein subgraph ...")
        sub_df, _, new2old = build_small_subgraph(df)
    print(f"  graph: {len(sub_df):,} edges, {len(new2old):,} nodes")

    pos_df = extract_drug_disease_positive_edges(sub_df)
    print(f"  drug-disease positive pairs: {len(pos_df):,}")

    # train_rgcn_skeleton.py와 동일한 호출 -> 동일 seed/num_pairs면 동일 분할 생성
    splits = random_split_pairs(
        len(pos_df), val_frac=args.val_frac, test_frac=args.test_frac, seed=args.seed
    )
    train_df = pos_df.iloc[splits["train"]]
    val_df = pos_df.iloc[splits["val"]]
    test_df = pos_df.iloc[splits["test"]]
    print(f"  train/val/test pairs: {len(train_df)}/{len(val_df)}/{len(test_df)}")

    drug_ids = node_ids_by_type(sub_df, "drug")
    disease_ids = node_ids_by_type(sub_df, "disease")
    all_pos_pairs = set(zip(pos_df["drug_index"].tolist(), pos_df["disease_index"].tolist()))

    drug_degree, disease_degree = compute_degree_from_pairs(train_df)
    print(f"  train 기준 drug degree: max={max(drug_degree.values())}, "
          f"median={sorted(drug_degree.values())[len(drug_degree)//2]}")

    scorers = {
        "Popularity": make_popularity_scorer(drug_degree),
        "Degree-product": make_degree_product_scorer(drug_degree, disease_degree),
    }

    for name, fn in scorers.items():
        val_auc = evaluate_scorer(fn, val_df, drug_ids, disease_ids, all_pos_pairs, seed=args.seed)
        test_auc = evaluate_scorer(fn, test_df, drug_ids, disease_ids, all_pos_pairs, seed=args.seed + 1)
        print(f"{name:16s} | val AUROC={val_auc:.4f} | test AUROC={test_auc:.4f}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--kg_path", type=str, default="../data/raw/kg.csv")
    p.add_argument("--full_graph", action="store_true")
    p.add_argument("--val_frac", type=float, default=0.1)
    p.add_argument("--test_frac", type=float, default=0.1)
    p.add_argument("--seed", type=int, default=0)
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
