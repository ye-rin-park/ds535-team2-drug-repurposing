"""R5: N0~N3 negative 품질 비교 (동빈 님 공식 샘플러, 2026-10-29).

seed {0,1,2} x strategy {N0,N1,N2,N3}에서 저장된 체크포인트의 raw test score를
모아 1) seed별 test AUROC 표, 2) pooled 질병 단위 cluster bootstrap CI,
3) strategy - N0 paired bootstrap CI를 모델별로 출력한다. r4_report.py와 같은
패턴(r4_bootstrap.py 재사용).

paired bootstrap이 성립하려면 같은 seed의 평가 negative가 strategy와 무관하게
동일해야 한다 — 각 r3_train_*.py의 evaluate_auc가 val/test negative를 항상
args.seed(만)로 뽑으므로(학습 negative strategy와 무관) 보장됨.

사용: python r5_report.py [model ...]  (기본: rgcn bprmf lightgcn)
"""

import sys

import numpy as np
import torch

from r4_bootstrap import (
    _auc_from_groups,
    _group_by_disease,
    cluster_bootstrap_auc,
    describe_diff,
    paired_cluster_bootstrap_diff,
)

CKPT_DIR = "/data/user_home/ysk6491/DS535/outputs/checkpoints"
SEEDS = [0, 1, 2]
STRATEGIES = ["N0", "N1", "N2", "N3"]
N_BOOT = 2000


def load_r5_raw(model, strategy, seed):
    path = f"{CKPT_DIR}/{model}_{strategy}_seed{seed}.pt"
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


def report_model(model):
    print(f"\n{'='*70}\nmodel = {model}\n{'='*70}")
    by_strategy = {s: [load_r5_raw(model, s, seed) for seed in SEEDS] for s in STRATEGIES}

    print(f"[per-seed test AUROC, {model}]")
    print(f"{'seed':<6}" + "".join(f"{s:<10}" for s in STRATEGIES))
    for i, seed in enumerate(SEEDS):
        print(f"{seed:<6}" + "".join(f"{by_strategy[s][i][3]:<10.4f}" for s in STRATEGIES))

    pools = {s: pool(by_strategy[s]) for s in STRATEGIES}

    print(f"\n[pooled (3 seeds) cluster bootstrap 95% CI, n_boot={N_BOOT}]")
    for s in STRATEGIES:
        d, p, n = pools[s]
        point, lo, hi, _ = cluster_bootstrap_auc(d, p, n, n_boot=N_BOOT, seed=0)
        print(f"  {s:<4} AUROC={point:.4f}  95% CI=[{lo:.4f}, {hi:.4f}]")

    print("\n[paired bootstrap: strategy - N0]")
    for s in STRATEGIES:
        if s == "N0":
            continue
        d, p, n = pools[s]
        describe_diff(
            f"{s} - N0",
            *paired_cluster_bootstrap_diff(d, p, n, pools["N0"][1], pools["N0"][2], n_boot=N_BOOT, seed=0)[:3],
        )

    print("\n[N1 -> N3: popularity 통제 고정한 상태에서 ambiguity 통제 추가 효과 (가장 깨끗한 비교)]")
    d, p, n = pools["N3"]
    describe_diff(
        "N3 - N1",
        *paired_cluster_bootstrap_diff(d, p, n, pools["N1"][1], pools["N1"][2], n_boot=N_BOOT, seed=0)[:3],
    )

    print("\n[상호작용: (N3-N2) - (N1-N0)]")
    groups = {s: _group_by_disease(*pools[s]) for s in STRATEGIES}
    diseases = np.array(sorted(groups["N0"].keys()))
    point = (
        (_auc_from_groups(groups["N3"], diseases) - _auc_from_groups(groups["N2"], diseases))
        - (_auc_from_groups(groups["N1"], diseases) - _auc_from_groups(groups["N0"], diseases))
    )
    rng = np.random.default_rng(0)
    boots = np.empty(N_BOOT)
    for b in range(N_BOOT):
        sample = rng.choice(diseases, size=len(diseases), replace=True)
        boots[b] = (
            (_auc_from_groups(groups["N3"], sample) - _auc_from_groups(groups["N2"], sample))
            - (_auc_from_groups(groups["N1"], sample) - _auc_from_groups(groups["N0"], sample))
        )
    lo, hi = np.percentile(boots, [2.5, 97.5])
    describe_diff("(N3-N2) - (N1-N0)", point, lo, hi)
    return pools


def main():
    models = sys.argv[1:] or ["rgcn", "bprmf", "lightgcn"]
    for model in models:
        report_model(model)


if __name__ == "__main__":
    main()
