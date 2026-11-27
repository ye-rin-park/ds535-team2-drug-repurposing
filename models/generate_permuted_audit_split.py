"""R7 전제조건: degree-preserving permutation audit용 분할 생성 — 한 번 실행해서 저장.

목적(narrative.md R7, project.md 6.4): 모델이 실제 drug-disease 관계 구조를
학습하는지, 아니면 그냥 degree(popularity)만 외우는지("shortcut")를 분리해서
재는 것. 공식 train positive(`bm.train_positives()`, v1.2.1 기준 25,272쌍)의
disease-drug 짝(쌍)만 degree-preserving double edge swap으로 무작위로
재배정한다 — 각 약물·질병의 train 내 degree(연결 수)는 정확히 그대로
유지하면서, "어떤 약물이 어떤 질병에 붙는가"라는 관계 정보만 파괴한다.

val/test/candidates/known_pairs는 전혀 건드리지 않는다 — 공식(temporal)
평가 프로토콜을 그대로 재사용한다(R4처럼 새 candidates/known_pairs를 만들 필요
없음, 범위는 train positive 쌍 재배정뿐). 그 결과 모델이 이 "관계를 파괴한"
train 데이터로 학습하고도 실제(미변경) test positive를 잘 맞춘다면, 그건
진짜 관계 신호가 아니라 degree 분포(=Popularity와 동등한 정보)만으로
설명되는 성능이라는 뜻이다. "shortcut 비중" = permuted 성능 / 원본(R3) 성능
(project.md 6.4에서 제안한 정의를 그대로 채택).

알고리즘: 표준 degree-preserving double edge swap(bipartite configuration
model 무작위화) — 매 반복마다 서로 다른 두 train 엣지 (d1,r1),(d2,r2)를 뽑아
d1≠d2, r1≠r2이고 교환 결과 (d1,r2),(d2,r1)가 기존에 없을 때만 맞바꾼다. 이
연산은 모든 약물·질병의 degree를 정확히 보존한다(각 노드가 매번 엣지 1개를
잃고 1개를 얻을 뿐). 반복 횟수는 관행적으로 쓰이는 "edge 수의 20배"
(충분한 혼합, Milo et al. 2003 switching algorithm 관행치).

사용법: python3 generate_permuted_audit_split.py --split_seed 0 1 2
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from official_data import DATA_VERSION, bm

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ROOT = os.path.join(TEAMREPO, "runs", f"permuted_audit_{DATA_VERSION}")

SWAPS_PER_EDGE = 20


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _degree_preserving_swap(diseases, drugs, seed, swaps_per_edge=SWAPS_PER_EDGE):
    """bipartite double edge swap. (diseases[i], drugs[i])가 i번째 엣지.

    반환: (new_diseases, new_drugs, 실제 성사된 swap 수, 시도한 swap 수)
    """
    rng = np.random.default_rng(seed)
    n = len(diseases)
    edges = np.stack([diseases, drugs], axis=1)
    edge_set = {(int(d), int(r)) for d, r in edges}
    assert len(edge_set) == n, "train positive에 중복 쌍이 있음 — 가정 위반"

    n_attempts = swaps_per_edge * n
    n_success = 0
    for _ in range(n_attempts):
        i, j = rng.choice(n, size=2, replace=False)
        d1, r1 = edges[i]
        d2, r2 = edges[j]
        if d1 == d2 or r1 == r2:
            continue
        new_e1 = (int(d1), int(r2))
        new_e2 = (int(d2), int(r1))
        if new_e1 in edge_set or new_e2 in edge_set:
            continue
        edge_set.discard((int(d1), int(r1)))
        edge_set.discard((int(d2), int(r2)))
        edge_set.add(new_e1)
        edge_set.add(new_e2)
        edges[i] = new_e1
        edges[j] = new_e2
        n_success += 1

    return edges[:, 0], edges[:, 1], n_success, n_attempts


def generate(split_seed):
    train_df = bm.train_positives()
    diseases = train_df["disease_index"].to_numpy()
    drugs = train_df["drug_index"].to_numpy()
    n = len(train_df)

    orig_disease_degree = pd.Series(diseases).value_counts().sort_index()
    orig_drug_degree = pd.Series(drugs).value_counts().sort_index()

    new_diseases, new_drugs, n_success, n_attempts = _degree_preserving_swap(
        diseases, drugs, seed=split_seed
    )

    new_disease_degree = pd.Series(new_diseases).value_counts().sort_index()
    new_drug_degree = pd.Series(new_drugs).value_counts().sort_index()
    assert orig_disease_degree.equals(new_disease_degree), "질병 degree가 보존되지 않음"
    assert orig_drug_degree.equals(new_drug_degree), "약물 degree가 보존되지 않음"

    new_pairs = set(zip(new_diseases.tolist(), new_drugs.tolist()))
    assert len(new_pairs) == n, "swap 후 중복 쌍 발생 — 알고리즘 버그"
    orig_pairs = set(zip(diseases.tolist(), drugs.tolist()))
    n_unchanged = len(orig_pairs & new_pairs)

    out_dir = os.path.join(OUT_ROOT, f"split_seed{split_seed}")
    os.makedirs(out_dir, exist_ok=True)
    out_df = pd.DataFrame(
        {
            "disease_index": new_diseases,
            "drug_index": new_drugs,
            "split": "train",
        }
    )
    out_path = os.path.join(out_dir, "pairs_permuted.parquet")
    out_df.to_parquet(out_path, index=False)

    manifest = {
        "data_version": DATA_VERSION,
        "split_seed": split_seed,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "algorithm": "bipartite degree-preserving double edge swap",
        "swaps_per_edge_target": SWAPS_PER_EDGE,
        "n_edges": n,
        "n_swap_attempts": n_attempts,
        "n_swap_success": n_success,
        "n_pairs_unchanged_from_original": n_unchanged,
        "degree_preserved": {
            "disease": bool(orig_disease_degree.equals(new_disease_degree)),
            "drug": bool(orig_drug_degree.equals(new_drug_degree)),
        },
        "files": {"pairs_permuted.parquet": {"sha256": _sha256(out_path), "rows": n}},
    }
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    print(
        f"split_seed={split_seed}: n={n} swaps={n_success}/{n_attempts} "
        f"unchanged={n_unchanged} ({100*n_unchanged/n:.1f}%) -> {out_dir}"
    )
    return out_dir


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split_seed", type=int, nargs="+", required=True)
    args = p.parse_args()
    for s in args.split_seed:
        generate(s)
