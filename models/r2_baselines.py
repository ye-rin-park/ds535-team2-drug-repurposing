"""R2: Popularity / Degree-product baseline — 공식 benchmark_v1.1 데이터 사용.

네거티브 샘플링이 전혀 필요 없는 버전 (학습도, negative도 없이 degree만으로 점수를
매김). 기본(temporal) 분할에서는 "최종 확정" 결과로 취급한다.

val/test AUROC는 참고용 확인 차원(예시 test)이며, 정식 Recall@K/NDCG@K 평가는
찬혁 님 파이프라인(결정 9)에서 한다.

Degree-product 재검토 (2026-10-28, narrative.md R2 주의사항) — **가설 기각**:
"train positive가 거의 없는 cold-start 질병에서 곱이 0으로 붕괴해 Degree-product가
Popularity보다 낮게(0.737) 나온다"는 가설을 검증하려고 전체 그래프(모든 relation,
drug-disease는 결정7로 이미 제거됨) degree로 다시 계산해봤다. 결과:
① test query 질병 중 n_train_pos==0인 비율은 11.6%뿐(지배적 원인이 아님)
② 전체 그래프 degree로 바꾸면 오히려 더 나빠짐(test AUROC 0.737→0.590) — 약물의
   전체 그래프 degree(대부분 promiscuous한 target/상호작용 수)가 "이 약이 이 병의
   치료제로 쓰였는가"보다 훨씬 덜 구체적인 신호이기 때문으로 보임.
→ 원래 정의(indication-specific degree)를 **그대로 최종 결과로 유지**하고, 전체
그래프 degree 버전은 "시도했지만 기각된 가설"로 진단용으로만 남겨둔다.
"""

import argparse
import json
import os
import time

import numpy as np
from sklearn.metrics import roc_auc_score

from negative_sampling import eval_pairs_with_n0_negatives
from official_data import bm
from r4_matched_split import (
    build_random_split,
    eval_queries_random,
    recompute_degree_random,
)


def fullgraph_degree(graph_df):
    """모든 relation을 합친 노드별 degree. graph_train은 이미 양방향으로 저장돼 있어
    x_index 등장 횟수만 세면 된다 (official_data.py의 build_relation_vocab 주석 참고)."""
    counts = graph_df.groupby("x_index").size()
    return counts.to_dict()


def evaluate(drug_degree, disease_degree, pos_edge_index, neg_edge_index, mode):
    def score(drug_idx, disease_idx):
        if mode == "popularity":
            return drug_degree.get(int(drug_idx), 0)
        return drug_degree.get(int(drug_idx), 0) * disease_degree.get(int(disease_idx), 0)

    pos_scores = [score(d, s) for d, s in zip(pos_edge_index[0].tolist(), pos_edge_index[1].tolist())]
    neg_scores = [score(d, s) for d, s in zip(neg_edge_index[0].tolist(), neg_edge_index[1].tolist())]
    n = len(pos_scores)
    labels = np.concatenate([np.ones(n), np.zeros(n)])
    scores = np.array(pos_scores + neg_scores, dtype=float)
    auc = roc_auc_score(labels, scores)
    return auc, n, pos_scores, neg_scores


def main(args):
    t0 = time.time()
    bm.verify()

    drugs = bm.load("drugs")
    diseases = bm.load("diseases")
    candidates = bm.candidates("C2")
    graph_df = bm.graph("primary")

    fg_degree = fullgraph_degree(graph_df)

    if args.split_mode == "temporal":
        degree_sets = {
            "popularity": (drugs.set_index("drug_index")["train_degree"].to_dict(), {}),
            "degree_product": (
                drugs.set_index("drug_index")["train_degree"].to_dict(),
                diseases.set_index("disease_index")["n_train_pos"].to_dict(),
            ),
            "degree_product_fullgraph_diagnostic": (fg_degree, fg_degree),
        }
        query_fn = lambda split: None  # noqa: E731  (None -> negative_sampling이 bm.eval_queries 사용)
    else:
        pairs_r = build_random_split(args.split_seed)
        rand_drug_degree, rand_disease_degree = recompute_degree_random(pairs_r)
        degree_sets = {
            "popularity": (rand_drug_degree, {}),
            "degree_product": (rand_drug_degree, rand_disease_degree),
            "degree_product_fullgraph_diagnostic": (fg_degree, fg_degree),
        }
        query_fn = lambda split: eval_queries_random(pairs_r, split)  # noqa: E731

    print(f"candidates (C2): {len(candidates):,} | split_mode={args.split_mode}")
    print(f"loaded in {time.time() - t0:.1f}s")

    results = {}
    raw_scores = {}
    for mode, (drug_degree, disease_degree) in degree_sets.items():
        pos_val, neg_val = eval_pairs_with_n0_negatives(
            "val", candidates, args.seed, queries=query_fn("val")
        )
        pos_test, neg_test = eval_pairs_with_n0_negatives(
            "test", candidates, args.seed + 1, queries=query_fn("test")
        )
        val_auc, n_val, val_pos_s, val_neg_s = evaluate(drug_degree, disease_degree, pos_val, neg_val, mode)
        test_auc, n_test, test_pos_s, test_neg_s = evaluate(
            drug_degree, disease_degree, pos_test, neg_test, mode
        )
        print(f"{mode:32s} | val AUROC={val_auc:.4f} (n={n_val}) | test AUROC={test_auc:.4f} (n={n_test})")
        mode_status = (
            "final"
            if args.split_mode == "temporal" and mode != "degree_product_fullgraph_diagnostic"
            else "diagnostic"
        )
        results[mode] = {
            "val_auroc": val_auc,
            "test_auroc": test_auc,
            "n_val": n_val,
            "n_test": n_test,
            "status": mode_status,
        }
        raw_scores[mode] = {
            "val": {"disease_index": pos_val[1].tolist(), "pos_scores": val_pos_s, "neg_scores": val_neg_s},
            "test": {"disease_index": pos_test[1].tolist(), "pos_scores": test_pos_s, "neg_scores": test_neg_s},
        }

    os.makedirs(args.ckpt_dir, exist_ok=True)
    out = {
        "results": results,
        "raw_scores": raw_scores,
        "data_version": "benchmark_v1.1",
        "split_mode": args.split_mode,
        "split_seed": args.split_seed,
        "eval_seed": args.seed,
        "status": "final" if args.split_mode == "temporal" else "diagnostic",
    }
    suffix = "final" if args.split_mode == "temporal" else f"random_matched_seed{args.split_seed}"
    path = os.path.join(args.ckpt_dir, f"baselines_official_{suffix}.json")
    with open(path, "w") as f:
        json.dump(out, f)
    print(f"saved to {path}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--ckpt_dir", type=str, default="/data/user_home/ysk6491/DS535/outputs/checkpoints")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--split_mode", type=str, default="temporal", choices=["temporal", "random_matched"])
    p.add_argument("--split_seed", type=int, default=0)
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
