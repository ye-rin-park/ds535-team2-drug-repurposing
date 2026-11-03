"""R4 전제조건 1: 조건 매칭 무작위 분할 (PAPER_RESULTS_NARRATIVE.md R4).

같은 Open Targets 양성 라벨 전체(`pairs.parquet`, train+val+test 합쳐 전부)를
cutoff 대신 무작위로, **공식 분할과 같은 train/val/test 크기**로 재배정한다.
candidate pool(C2), N0 negative 정의(negative_sampling.py), 그래프 마스킹(결정7,
`official_data.bm.graph("primary")`)은 전부 동일하게 유지한다 — 바뀌는 것은 오직
"어떤 pair가 train/val/test인가"뿐이다. 이렇게 해야 "시간 분할 효과"를 다른 조건
차이와 분리해서 주장할 수 있다 (narrative.md R4 전제조건 1).

N0 negative 샘플링 자체는 여기서 다시 구현하지 않는다 — negative_sampling.py의
`eval_pairs_with_n0_negatives(..., queries=...)`에 이 파일의 `eval_queries_random()`
결과를 넘겨서 재사용한다.
"""

import numpy as np

from official_data import bm


def build_random_split(split_seed):
    """공식 split과 같은 크기로 pairs를 무작위 재배정한 복사본(rsplit 컬럼 추가)을 반환."""
    pairs = bm.load("pairs").copy()
    n_train = int((pairs["split"] == "train").sum())
    n_val = int((pairs["split"] == "val").sum())
    n = len(pairs)

    rng = np.random.default_rng(split_seed)
    perm = rng.permutation(n)
    rsplit = np.empty(n, dtype=object)
    rsplit[perm[:n_train]] = "train"
    rsplit[perm[n_train : n_train + n_val]] = "val"
    rsplit[perm[n_train + n_val :]] = "test"
    pairs["rsplit"] = rsplit
    return pairs


def train_positives_random(pairs_r):
    return pairs_r[pairs_r["rsplit"] == "train"].reset_index(drop=True)


def _known_random(pairs_r, splits):
    p = pairs_r[pairs_r["rsplit"].isin(splits)]
    return {d: set(g) for d, g in p.groupby("disease_index")["drug_index"]}


def eval_queries_random(pairs_r, split):
    """bm.eval_queries와 같은 규칙(val은 train만 filter, test는 train+val)을
    cutoff 대신 무작위 배정(rsplit) 기준으로 적용."""
    filt_splits = {"val": ("train",), "test": ("train", "val")}[split]
    new = _known_random(pairs_r, (split,))
    known = _known_random(pairs_r, filt_splits)
    return {d: (pos, known.get(d, set())) for d, pos in new.items()}


def recompute_degree_random(pairs_r):
    """무작위 train 쪽으로 train_degree / n_train_pos를 다시 센다.

    공식 drugs.train_degree / diseases.n_train_pos는 cutoff 기준 train이라
    무작위 분할에는 그대로 쓸 수 없음 — train 구성 자체가 바뀌었기 때문.
    """
    train_df = train_positives_random(pairs_r)
    drug_degree = train_df.groupby("drug_index").size().to_dict()
    disease_degree = train_df.groupby("disease_index").size().to_dict()
    return drug_degree, disease_degree
