"""R4: 조건 매칭 무작위 vs 시간 분할 비교 + seed 반복 + bootstrap CI 최종 리포트.

seed {0,1,2} x split_mode {temporal, random_matched}에서 저장된 Popularity /
Degree-product(JSON) / R-GCN(체크포인트) raw score를 모아
1) seed별 test AUROC 표
2) seed 전체를 pooled한 질병 단위 cluster bootstrap CI
3) R-GCN - Popularity paired bootstrap CI (narrative.md R4 Panel B)
를 출력한다.
"""

import json
import os

import numpy as np
import torch
from sklearn.metrics import roc_auc_score

from r4_bootstrap import cluster_bootstrap_auc, describe_diff, paired_cluster_bootstrap_diff

CKPT_DIR = "/data/user_home/ysk6491/DS535/outputs/checkpoints"
SEEDS = [0, 1, 2]
N_BOOT = 2000


def load_baseline_raw(split_mode, seed, mode):
    if split_mode == "temporal":
        path = f"{CKPT_DIR}/baselines_by_seed/baselines_temporal_seed{seed}.json"
    else:
        path = f"{CKPT_DIR}/baselines_by_seed/baselines_random_matched_seed{seed}.json"
    with open(path) as f:
        d = json.load(f)
    raw = d["raw_scores"][mode]["test"]
    return raw["disease_index"], raw["pos_scores"], raw["neg_scores"], d["results"][mode]["test_auroc"]


def load_rgcn_raw(split_mode, seed):
    path = f"{CKPT_DIR}/rgcn_official_N0_{split_mode}_seed{seed}.pt"
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    raw = ckpt["test_raw"]
    return raw["disease_index"], raw["pos_scores"], raw["neg_scores"], ckpt["test_auc"]


def load_kge_raw(model_name, split_mode, seed):
    path = f"{CKPT_DIR}/{model_name.lower()}_official_N0_{split_mode}_seed{seed}.pt"
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    raw = ckpt["test_raw"]
    return raw["disease_index"], raw["pos_scores"], raw["neg_scores"], ckpt["test_auc"]


def load_bipartite_raw(model_tag, split_mode, seed):
    """model_tag: 'bprmf' or 'lightgcn' — 체크포인트 파일명 prefix."""
    path = f"{CKPT_DIR}/{model_tag}_official_N0_{split_mode}_seed{seed}.pt"
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    raw = ckpt["test_raw"]
    return raw["disease_index"], raw["pos_scores"], raw["neg_scores"], ckpt["test_auc"]


def pool(seed_tuples):
    d, p, n = [], [], []
    for di, pi, ni, _ in seed_tuples:
        d += di
        p += pi
        n += ni
    return d, p, n


def report_split_mode(split_mode):
    print(f"\n{'='*70}\nsplit_mode = {split_mode}\n{'='*70}")

    pop_by_seed = [load_baseline_raw(split_mode, s, "popularity") for s in SEEDS]
    dp_by_seed = [load_baseline_raw(split_mode, s, "degree_product") for s in SEEDS]
    rgcn_by_seed = [load_rgcn_raw(split_mode, s) for s in SEEDS]
    transe_by_seed = [load_kge_raw("TransE", split_mode, s) for s in SEEDS]
    distmult_by_seed = [load_kge_raw("DistMult", split_mode, s) for s in SEEDS]
    bprmf_by_seed = [load_bipartite_raw("bprmf", split_mode, s) for s in SEEDS]
    lightgcn_by_seed = [load_bipartite_raw("lightgcn", split_mode, s) for s in SEEDS]

    print("\n[per-seed test AUROC]")
    print(
        f"{'seed':<6}{'Popularity':<14}{'Degree-product':<16}{'R-GCN':<10}{'TransE':<10}{'DistMult':<10}"
        f"{'BPR-MF':<10}{'LightGCN':<10}"
    )
    for i, s in enumerate(SEEDS):
        print(
            f"{s:<6}{pop_by_seed[i][3]:<14.4f}{dp_by_seed[i][3]:<16.4f}{rgcn_by_seed[i][3]:<10.4f}"
            f"{transe_by_seed[i][3]:<10.4f}{distmult_by_seed[i][3]:<10.4f}"
            f"{bprmf_by_seed[i][3]:<10.4f}{lightgcn_by_seed[i][3]:<10.4f}"
        )

    pop_pool = pool(pop_by_seed)
    dp_pool = pool(dp_by_seed)
    rgcn_pool = pool(rgcn_by_seed)
    transe_pool = pool(transe_by_seed)
    distmult_pool = pool(distmult_by_seed)
    bprmf_pool = pool(bprmf_by_seed)
    lightgcn_pool = pool(lightgcn_by_seed)

    labeled_pools = [
        ("Popularity", pop_pool),
        ("Degree-product", dp_pool),
        ("R-GCN", rgcn_pool),
        ("TransE", transe_pool),
        ("DistMult", distmult_pool),
        ("BPR-MF", bprmf_pool),
        ("LightGCN", lightgcn_pool),
    ]

    print(f"\n[pooled ({len(SEEDS)} seeds) cluster bootstrap 95% CI, n_boot={N_BOOT}]")
    for label, (d, p, n) in labeled_pools:
        point, lo, hi, _ = cluster_bootstrap_auc(d, p, n, n_boot=N_BOOT, seed=0)
        print(f"  {label:<16} AUROC={point:.4f}  95% CI=[{lo:.4f}, {hi:.4f}]")

    print("\n[paired bootstrap: model - Popularity]")
    for label, (d, p, n) in labeled_pools:
        if label == "Popularity":
            continue
        describe_diff(
            f"{label} - Popularity",
            *paired_cluster_bootstrap_diff(
                d, p, n, pop_pool[1], pop_pool[2], n_boot=N_BOOT, seed=0
            )[:3],
        )

    return {
        "popularity": pop_pool,
        "degree_product": dp_pool,
        "rgcn": rgcn_pool,
        "transe": transe_pool,
        "distmult": distmult_pool,
        "bprmf": bprmf_pool,
        "lightgcn": lightgcn_pool,
    }


def main():
    temporal = report_split_mode("temporal")
    random_matched = report_split_mode("random_matched")

    print(f"\n{'='*70}\nR4 핵심 질문: 시간 분할에서 (R-GCN - Popularity) 격차가 무작위 분할보다 작은가?\n{'='*70}")
    for label, pool_data in [("temporal", temporal), ("random_matched", random_matched)]:
        point, lo, hi, _ = paired_cluster_bootstrap_diff(
            pool_data["rgcn"][0],
            pool_data["rgcn"][1],
            pool_data["rgcn"][2],
            pool_data["popularity"][1],
            pool_data["popularity"][2],
            n_boot=N_BOOT,
            seed=0,
        )
        print(f"  {label:<16} R-GCN - Popularity = {point:+.4f}  95% CI=[{lo:+.4f}, {hi:+.4f}]")
    print(
        "  (주의: 두 분할은 서로 다른 평가 표본이라 이 둘의 '차이의 차이'에 대한 "
        "formal paired test는 아님 — 두 CI를 나란히 비교하는 수준으로만 해석할 것)"
    )


if __name__ == "__main__":
    main()
