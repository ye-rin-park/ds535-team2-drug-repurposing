"""R7 전제조건: degree-preserving permutation audit 분할 로드 (narrative.md R7).

공식 train positive의 disease-drug 짝을, 각 노드의 degree는 정확히 보존한
채 무작위로 재배정한 버전을 불러온다. val/test/candidates/known_pairs는
전혀 바꾸지 않는다 — 공식(temporal) 평가 프로토콜을 그대로 쓰고, train
쪽 관계 정보만 파괴해서 "모델이 degree(=popularity shortcut) 이상의
것을 학습하는가"를 측정한다(project.md 6.4, PAPER_RESULTS_NARRATIVE R7).

분할 자체는 이 모듈이 생성하지 않는다 — `generate_permuted_audit_split.py`로
미리 한 번 생성해 디스크에 저장하고, 이 모듈은 그 파일을 그대로 불러오기만
한다(R4의 `r4_matched_split.py`와 동일한 패턴).
"""

import os

import pandas as pd

from official_data import DATA_VERSION

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERMUTED_ROOT = os.path.join(TEAMREPO, "runs", f"permuted_audit_{DATA_VERSION}")


def build_permuted_split(split_seed):
    """미리 생성해 저장해둔 permuted_audit 분할(train positive만, degree 보존
    double edge swap 적용됨)을 로드한다.

    파일이 없으면 `generate_permuted_audit_split.py --split_seed <seed>`를
    먼저 실행하라는 에러를 낸다.
    """
    path = os.path.join(PERMUTED_ROOT, f"split_seed{split_seed}", "pairs_permuted.parquet")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"permuted_audit split for split_seed={split_seed} ({DATA_VERSION})이 없습니다: {path}\n"
            f"먼저 실행: python3 generate_permuted_audit_split.py --split_seed {split_seed}"
        )
    return pd.read_parquet(path)


def train_positives_permuted(pairs_p):
    return pairs_p[pairs_p["split"] == "train"].reset_index(drop=True)
