"""Negative sampler — 모든 N0~N3 negative sampling 로직은 이 파일 하나에만 둔다.

- `sample_n0_negatives`/`eval_pairs_with_n0_negatives`: R2~R4에서 쓴 **임시** N0
  placeholder(질병 고정, 매 epoch 재샘플링). 동빈 님 공식 N0~N3가 나오기 전까지의
  결과용이고, 평가(val/test) negative는 R5에서도 계속 이 함수로 고정해서 쓴다
  (조건 간 비교 가능하려면 평가 방식은 전부 동일해야 함 — evaluation/README.md).
- `load_fixed_negatives`: 2026-10-29 동빈 님이 전달한 공식 N0~N3 샘플러
  (`sampling/dongbeen_sampler_benchmark_v11.py`)의 출력을 읽는 함수. 그 샘플러는
  seed 하나당 N0~N3 네 조건을 한 번에 생성해 고정 parquet로 저장하는 구조라,
  **학습 negative는 이제 매 epoch 재샘플링하지 않고 이 함수로 한 번만 로드해서
  학습 전체에서 재사용**한다(동빈 님과 합의, 매 epoch 재샘플링은 KGE 기준 epoch당
  수십 초가 걸려 학습 자체보다 비용이 훨씬 커서 비현실적).

구 버전(both-side 무작위 negative, `sample_random_negatives`)은 구 파이프라인과 함께
`legacy/negative_sampling_old.py`로 옮겼다 — 프로토콜 §6 N0 정의(disease 고정)와
다른 정의라 현재 공식 파이프라인에서는 쓰지 않는다.
"""

import numpy as np
import pandas as pd
import torch


def known_positive_sets(df):
    """disease_index -> set(drug_index). df는 pairs 서브셋(예: train만)."""
    return {d: set(g) for d, g in df.groupby("disease_index")["drug_index"]}


def sample_n0_negatives(disease_indices, known_by_disease, candidates, rng):
    """프로토콜 §6 N0 정의: 각 (disease, drug) positive마다 disease는 고정하고,
    drug만 해당 disease의 unlabeled pool(candidates - known)에서 균등 추출."""
    neg_drugs = np.empty(len(disease_indices), dtype=np.int64)
    n_cand = len(candidates)
    for i, d in enumerate(disease_indices):
        known = known_by_disease.get(int(d), ())
        while True:
            cand = candidates[rng.integers(n_cand)]
            if cand not in known:
                neg_drugs[i] = cand
                break
    return neg_drugs


def eval_pairs_with_n0_negatives(split, candidates, seed, queries=None):
    """eval_queries(split)의 신규 positive를 펼치고, 같은 수의 N0 negative를
    같은 split의 known(=train/(train+val)) 제외 기준으로 뽑는다.

    queries: {disease: (new_pos, known)} 딕셔너리를 직접 넘기면 공식 bm.eval_queries
    대신 사용한다 (예: r4_matched_split.py의 조건 매칭 무작위 분할). N0 샘플링 로직
    자체는 여기 한 곳에만 있고 호출부에서 다시 구현하지 않는다.

    반환: pos_edge_index [2,N], neg_edge_index [2,N] (row0=drug, row1=disease)
    """
    rng = np.random.default_rng(seed)
    if queries is None:
        from official_data import bm

        queries = bm.eval_queries(split)
    q = queries

    pos_drug, pos_disease = [], []
    neg_drug, neg_disease = [], []
    for d, (new_pos, known) in q.items():
        for r in new_pos:
            pos_drug.append(r)
            pos_disease.append(d)
            while True:
                cand = candidates[rng.integers(len(candidates))]
                if cand not in known and cand != r:
                    neg_drug.append(cand)
                    neg_disease.append(d)
                    break

    pos_edge_index = torch.tensor([pos_drug, pos_disease], dtype=torch.long)
    neg_edge_index = torch.tensor([neg_drug, neg_disease], dtype=torch.long)
    return pos_edge_index, neg_edge_index


def load_fixed_negatives(negatives_path, strategy):
    """동빈 님 고정 negative set(seed별 parquet, N0~N3 전부 포함)에서 strategy 하나만
    추출. (disease_index, drug_index) 배열 반환 — neg_per_positive=1 기준 train
    positive 수와 같은 길이. 학습 loss가 pos/neg를 독립 BCE/BPR로 다루는 한(쌍별
    대응 불필요) 이 배열 순서는 train positive 순서와 맞출 필요가 없다."""
    df = pd.read_parquet(negatives_path)
    sub = df[df["strategy"] == strategy]
    if len(sub) == 0:
        raise ValueError(f"{negatives_path}: strategy={strategy!r} 행이 없음")
    return sub["disease_index"].to_numpy(), sub["drug_index"].to_numpy()


def load_fixed_negatives_aligned(train_df, negatives_path, strategy):
    """BPR류 pairwise loss(`-logsigmoid(pos_score - neg_score)`)용. R-GCN의 BCE와
    달리 pos[i]/neg[i]가 같은 disease를 가리키도록 정렬되어 있어야 한다.

    train_df와 동빈 님 negative 둘 다 disease_index로 stable sort하면(neg_per_positive=1
    이므로 disease별 positive 수 == negative 수) i번째 원소끼리 자동으로 같은 disease가
    된다 — disease 안에서 구체적으로 어떤 positive가 어떤 negative와 짝지어지는지는
    임의지만, 학습 전체에서 고정 재사용되는 한 BPR loss 의미에는 영향 없다.

    반환: (drug_pos_sorted, disease_pos_sorted, drug_neg_sorted) — 전부 train_df와
    같은 길이, disease_index 기준 정렬된 순서.
    """
    disease_neg, drug_neg = load_fixed_negatives(negatives_path, strategy)
    order_pos = np.argsort(train_df["disease_index"].to_numpy(), kind="stable")
    order_neg = np.argsort(disease_neg, kind="stable")

    drug_pos_sorted = train_df["drug_index"].to_numpy()[order_pos]
    disease_pos_sorted = train_df["disease_index"].to_numpy()[order_pos]
    disease_neg_sorted = np.asarray(disease_neg)[order_neg]
    drug_neg_sorted = np.asarray(drug_neg)[order_neg]

    if len(drug_pos_sorted) != len(drug_neg_sorted) or not np.array_equal(disease_pos_sorted, disease_neg_sorted):
        raise AssertionError(
            "positive와 고정 negative의 disease 정렬이 안 맞음 — neg_per_positive=1 가정이나 "
            "train_df 소스(temporal/random_matched)가 동빈 님 샘플러 생성 시점과 다를 가능성"
        )
    return drug_pos_sorted, disease_pos_sorted, drug_neg_sorted
