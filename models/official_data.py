"""Benchmark v1.1(공식 데이터) 로딩 유틸리티.

팀 공식 로더(load_benchmark.py)를 그대로 불러와서 쓰고, 그 위에 모델 학습에
필요한 텐서 변환만 얹는다. pool/filtering 정의를 다시 구현하지 않는다
(README 0번 규칙).
"""

import json
import os
import sys

import numpy as np
import torch

# DS535_BENCH_DIR로 다른 benchmark 패키지(예: v1.2.1)를 가리킬 수 있다. 미설정 시
# 기존 v1.1 경로 그대로 — 과거 실행/재현에 영향 없음.
_DEFAULT_BENCH_DIR = "/data/user_home/ysk6491/DS535/data/processed/benchmark_v1.1_20261027/Benchmark_v1.1"
BENCH_DIR = os.environ.get("DS535_BENCH_DIR", _DEFAULT_BENCH_DIR)

if BENCH_DIR == _DEFAULT_BENCH_DIR:
    # 기존 config.yaml/run_registry.csv 100여 건과 글자 그대로 맞춘다.
    DATA_VERSION = "benchmark_v1.1_20261027"
else:
    # evaluation 패키지의 evaluate-run이 요구하는 값(stats.json의 "version")과
    # 정확히 일치해야 한다 — 디렉터리 이름(날짜 포함)과는 다를 수 있다.
    with open(os.path.join(BENCH_DIR, "stats.json")) as f:
        DATA_VERSION = json.load(f)["version"]

if BENCH_DIR not in sys.path:
    sys.path.insert(0, BENCH_DIR)

import load_benchmark as bm  # noqa: E402

TARGET_RELATION = "drug_disease_target"


def build_relation_vocab(graph_df):
    """graph_train의 relation + decoder 질의용 canonical relation 하나.

    graph_train의 모든 relation은 이미 양방향 행으로 저장되어 있어
    (drug_protein 등 방향성 있는 관계도 역방향 행이 따로 존재) R-GCN/KGE
    쪽에서 별도로 역방향 relation id를 만들 필요가 없다.
    """
    rels = sorted(graph_df["relation"].unique().tolist())
    rel2id = {r: i for i, r in enumerate(rels)}
    rel2id[TARGET_RELATION] = len(rel2id)
    return rel2id


def graph_to_tensors(graph_df, rel2id):
    edge_index = torch.tensor(
        np.stack([graph_df["x_index"].to_numpy(), graph_df["y_index"].to_numpy()]),
        dtype=torch.long,
    )
    edge_type = torch.tensor(graph_df["relation"].map(rel2id).to_numpy(), dtype=torch.long)
    return edge_index, edge_type


def pairs_to_edge_index(df):
    return torch.tensor(
        np.stack([df["drug_index"].to_numpy(), df["disease_index"].to_numpy()]),
        dtype=torch.long,
    )


# negative sampling(N0~N3)은 negative_sampling.py로 이전함 — 동빈 님의 공식
# sampler로 통째로 교체될 지점이므로 이 파일에서 다시 구현하지 않는다.
# 필요하면 `from negative_sampling import sample_n0_negatives, known_positive_sets,
# eval_pairs_with_n0_negatives`로 가져다 쓸 것.
