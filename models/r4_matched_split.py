"""R4 전제조건 1: 조건 매칭 무작위 분할 (PAPER_RESULTS_NARRATIVE.md R4).

같은 Open Targets 양성 라벨 전체(`pairs.parquet`, train+val+test 합쳐 전부 —
v1.2.1의 `unknown` 라벨 구간은 제외)를 cutoff 대신 무작위로, **공식 분할과
같은 train/val/test 크기**로 재배정한다. candidate pool(C2), N0 negative
정의(negative_sampling.py), 그래프 마스킹(결정7, `official_data.bm.graph
("primary")`)은 전부 동일하게 유지한다 — 바뀌는 것은 오직 "어떤 pair가
train/val/test인가"뿐이다. 이렇게 해야 "시간 분할 효과"를 다른 조건 차이와
분리해서 주장할 수 있다 (narrative.md R4 전제조건 1).

N0 negative 샘플링 자체는 여기서 다시 구현하지 않는다 — negative_sampling.py의
`eval_pairs_with_n0_negatives(..., queries=...)`에 이 파일의 `eval_queries_random()`
결과를 넘겨서 재사용한다.

분할 자체는 이 모듈이 그 자리에서 생성하지 않는다 — 팀 합의("random_matched
분할을 새로 만들어 팀 실험을 대체하지 않는다", `reports/status/2026-11-01_chanhyeok.md`)
에 따라 `generate_random_matched_split.py`로 **미리 한 번 생성해 디스크에
저장**하고, 이 모듈은 그 저장된 파일을 그대로 불러오기만 한다 — 모든 모델·
seed·prepare-inputs 호출이 같은 분할 파일을 보게 하기 위함.
"""

import os

import pandas as pd

from official_data import DATA_VERSION

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RANDOM_SPLIT_ROOT = os.path.join(TEAMREPO, "runs", f"random_matched_{DATA_VERSION}")


def build_random_split(split_seed):
    """미리 생성해 저장해둔 random_matched 분할(rsplit 컬럼 포함)을 로드한다.

    파일이 없으면 `generate_random_matched_split.py --split_seed <seed>`를
    먼저 실행하라는 에러를 낸다 — 이 함수가 그 자리에서 새 분할을 만들지 않는다.
    """
    path = os.path.join(RANDOM_SPLIT_ROOT, f"split_seed{split_seed}", "pairs_random_split.parquet")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"random_matched split for split_seed={split_seed} ({DATA_VERSION})이 없습니다: {path}\n"
            f"먼저 실행: python3 generate_random_matched_split.py --split_seed {split_seed}"
        )
    return pd.read_parquet(path)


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
