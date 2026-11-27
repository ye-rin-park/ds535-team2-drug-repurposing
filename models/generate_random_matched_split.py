"""R4 무작위 매칭 분할(random_matched) 생성 — 한 번 실행해서 디스크에 저장.

`r4_matched_split.build_random_split()`가 호출될 때마다 그 자리에서 새로
permutation을 돌리던 기존 방식 대신, 이 스크립트를 **미리 한 번** 돌려
seed별로 고정된 분할을 `runs/random_matched_<DATA_VERSION>/split_seed{N}/`에
저장한다. 이후 모든 학습 스크립트·prepare-inputs 호출은 전부 이 저장된
파일을 그대로 불러와 쓴다 — "실행마다 다른 분할"이 아니라 "한 번 확정하고
모두가 같은 파일을 보는" 산출물로 만들기 위함 (2026-11-25, 사용자 요청).

같은 Open Targets 양성 라벨 풀(train+val+test, `unknown` 상태는 제외 —
v1.2.1에서 도입된 라벨 모호 구간이라 R4의 "train+val+test 합쳐 전부"
정의에 포함되지 않는다)을 cutoff 대신 무작위로, 공식 분할과 같은
train/val/test 크기로 재배정한다. candidate pool(C2)·negative 정의·그래프
마스킹은 전부 동일하게 유지 — 바뀌는 건 "어떤 pair가 train/val/test인가"뿐.

사용법: python3 generate_random_matched_split.py --split_seed 0 1 2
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
from r4_matched_split import eval_queries_random

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ROOT = os.path.join(TEAMREPO, "runs", f"random_matched_{DATA_VERSION}")

# candidate_version/data_version 수준 산출물이라 모델과 무관하게 동일함(sha256
# 대조로 확인, 2026-11-25) — 어느 기존 v1.2.1 eval 디렉터리에서 가져와도 된다.
CANONICAL_INPUTS_DIR = os.path.join(TEAMREPO, "outputs", "popularity_N0_seed0_v121_eval", "inputs")


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def generate(split_seed):
    pairs = bm.load("pairs").copy()
    labeled = pairs[pairs["split"] != "unknown"].reset_index(drop=True)

    n_train = int((labeled["split"] == "train").sum())
    n_val = int((labeled["split"] == "val").sum())
    n = len(labeled)

    rng = np.random.default_rng(split_seed)
    perm = rng.permutation(n)
    rsplit = np.empty(n, dtype=object)
    rsplit[perm[:n_train]] = "train"
    rsplit[perm[n_train : n_train + n_val]] = "val"
    rsplit[perm[n_train + n_val :]] = "test"
    labeled["rsplit"] = rsplit

    out_dir = os.path.join(OUT_ROOT, f"split_seed{split_seed}")
    os.makedirs(out_dir, exist_ok=True)

    internal_path = os.path.join(out_dir, "pairs_random_split.parquet")
    labeled.to_parquet(internal_path, index=False)

    schema_df = pd.DataFrame(
        {
            "disease_id": labeled["disease_index"].astype(str),
            "drug_id": labeled["drug_index"].astype(str),
            "split": labeled["rsplit"],
        }
    )
    splits_path = os.path.join(out_dir, "splits.parquet")
    schema_df.to_parquet(splits_path, index=False)

    # candidates.parquet: 공식(temporal) candidates.parquet를 그대로 재사용하면 안 됨 —
    # 그건 "공식 val/test query 질병(824개)" 기준으로만 만들어져 있는데, random split은
    # 질병-약물 쌍 단위로 재배정하므로 random val/test의 query 질병 집합이 달라진다
    # (실측: random query 808개 중 306개가 공식 824개 집합 밖에 있었음 — 실제로 이
    # 재구성 없이 공식 candidates.parquet를 그대로 쓰려다가 발견해서 고쳤다). random
    # split 자신의 val/test query 질병 합집합 × C2 전체 후보 약물로 다시 만든다.
    vq = eval_queries_random(labeled, "val")
    tq = eval_queries_random(labeled, "test")
    query_diseases = np.sort(np.array(sorted(set(vq.keys()) | set(tq.keys()))))
    c2_drugs = np.sort(np.array(bm.candidates("C2")))
    candidates = pd.DataFrame(
        {
            "disease_id": np.repeat(query_diseases, len(c2_drugs)).astype(str),
            "drug_id": np.tile(c2_drugs, len(query_diseases)).astype(str),
            "candidate_version": f"C2_{DATA_VERSION}",
        }
    )
    candidates.to_parquet(os.path.join(out_dir, "candidates.parquet"), index=False)
    unknown_pairs = pd.read_parquet(os.path.join(CANONICAL_INPUTS_DIR, "unknown_pairs.parquet"))
    unknown_pairs.to_parquet(os.path.join(out_dir, "unknown_pairs.parquet"), index=False)

    # known_pairs.parquet는 split 의존적이다 — 공식본은 "스냅샷 전용 known universe
    # (라벨된 train/val/test/unknown 풀과 전혀 겹치지 않음) ∪ 공식 train positives"
    # 구조임을 실측으로 확인(2026-11-25): 공식 known_pairs(42,475행)와 라벨 풀 전체의
    # 교집합이 정확히 공식 train 수(25,272)와 같고, test/val과는 0건 겹침. random split은
    # train 구성 자체가 바뀌므로, "스냅샷 전용" 부분만 떼어내 새 train positives와
    # 다시 합쳐야 target(val/test) 중복을 피할 수 있다(그렇지 않으면 evaluate-run의
    # overlap 검사에 걸림 — 실제로 처음엔 이 단계를 생략했다가 걸렸다).
    known_official = pd.read_parquet(os.path.join(CANONICAL_INPUTS_DIR, "known_pairs.parquet"))
    official_splits = pd.read_parquet(os.path.join(CANONICAL_INPUTS_DIR, "splits.parquet"))
    official_train = official_splits.loc[official_splits["split"] == "train", ["disease_id", "drug_id"]]
    known_snapshot_only = known_official.merge(
        official_train, on=["disease_id", "drug_id"], how="left", indicator=True
    )
    known_snapshot_only = known_snapshot_only[known_snapshot_only["_merge"] == "left_only"][
        ["disease_id", "drug_id"]
    ]
    random_train = schema_df.loc[schema_df["split"] == "train", ["disease_id", "drug_id"]]
    known_random = pd.concat([known_snapshot_only, random_train], ignore_index=True).drop_duplicates()

    for target_split in ("val", "test"):
        target = schema_df.loc[schema_df["split"] == target_split, ["disease_id", "drug_id"]]
        overlap = len(target.merge(known_random, on=["disease_id", "drug_id"]))
        if overlap:
            raise RuntimeError(f"split_seed={split_seed}: known_pairs overlaps random {target_split} target ({overlap} rows)")
    known_random.to_parquet(os.path.join(out_dir, "known_pairs.parquet"), index=False)

    manifest = {
        "data_version": DATA_VERSION,
        "split_seed": split_seed,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_pool": "pairs.parquet, split != 'unknown' (train+val+test only, matches R4 definition)",
        "n_pool": n,
        "n_excluded_unknown": int((pairs["split"] == "unknown").sum()),
        "split_pair_counts": {
            "train": n_train,
            "val": n_val,
            "test": n - n_train - n_val,
        },
        "official_split_pair_counts": {
            "train": int((pairs["split"] == "train").sum()),
            "val": int((pairs["split"] == "val").sum()),
            "test": int((pairs["split"] == "test").sum()),
        },
        "n_known_pairs_random": len(known_random),
        "n_known_snapshot_only": len(known_snapshot_only),
        "files": {
            "pairs_random_split.parquet": {"sha256": _sha256(internal_path), "rows": len(labeled)},
            "splits.parquet": {"sha256": _sha256(splits_path), "rows": len(schema_df)},
            "candidates.parquet": {"sha256": _sha256(os.path.join(out_dir, "candidates.parquet"))},
            "known_pairs.parquet": {"sha256": _sha256(os.path.join(out_dir, "known_pairs.parquet"))},
            "unknown_pairs.parquet": {"sha256": _sha256(os.path.join(out_dir, "unknown_pairs.parquet"))},
        },
    }
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"split_seed={split_seed}: train={n_train} val={n_val} test={n - n_train - n_val} -> {out_dir}")
    return out_dir


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split_seed", type=int, nargs="+", required=True)
    args = p.parse_args()
    for s in args.split_seed:
        generate(s)
