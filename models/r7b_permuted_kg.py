"""R7b 전제조건: 배경 KG 중 질병-인접 relation만 degree-preserving하게 섞은
graph_train을 로드한다(narrative.md R7b, 동빈 님 제안 2026-11-30).

분할 자체는 이 모듈이 생성하지 않는다 — `generate_permuted_kg_split.py`로
미리 한 번 생성해 디스크에 저장하고, 이 모듈은 그 파일을 그대로 불러오기만
한다(R7의 `r7_permuted_split.py`와 동일한 패턴). drug-disease train
positive·메시지 패싱 자체는 전혀 건드리지 않는다 — graph_train 중
disease_protein/disease_phenotype_positive/disease_phenotype_negative/
disease_disease/exposure_disease 5개 relation만 교체된다.
"""

import os

import pandas as pd

from official_data import DATA_VERSION

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PERMUTED_KG_ROOT = os.path.join(TEAMREPO, "runs", f"permuted_kg_disease_adj_{DATA_VERSION}")


def build_permuted_kg_graph(split_seed):
    path = os.path.join(PERMUTED_KG_ROOT, f"split_seed{split_seed}", "graph_permuted.parquet")
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"permuted disease-adjacent KG (split_seed={split_seed}, {DATA_VERSION})이 없습니다: {path}\n"
            f"먼저 실행: python3 generate_permuted_kg_split.py --split_seed {split_seed}"
        )
    return pd.read_parquet(path)
