"""Chanhyeok(evaluation/)으로 넘길 disease x candidate 전체 점수표 생성.

팀 저장소 계약(models/README.md, 2026-10-29 확인):
  runs/<run_id>/scores.parquet : disease_id, drug_id, score, candidate_version
  runs/<run_id>/config.yaml    : encoder, sampler 조건, seed, data/code hash
  reports/run_registry.csv     : 실행마다 한 줄 추가

주의: 팀 공식 candidates.parquet/splits.parquet가 아직 handoff.md로 공유되지
않았다(2026-10-29 기준). 지금 쓰는 diseases.parquet(val_query|test_query ==
True인 질병 전체) x candidates("C2")는 그 전까지의 잠정 재현이다. 공식 파일이
오면 get_query_diseases/get_candidate_ids만 교체하면 된다.

negative sampler는 sampling/(동빈 님)이 아직 없어 모든 run의 sampler 조건은
N0_temporary(이 저장소 negative_sampling.py의 placeholder 구현)로 고정.
"""

import argparse
import csv
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from official_data import bm

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CKPT_DIR = "/data/user_home/ysk6491/DS535/outputs/checkpoints"


def get_query_diseases():
    diseases = bm.load("diseases")
    q = diseases[diseases["val_query"] | diseases["test_query"]]
    return q["disease_index"].to_numpy(), q.set_index("disease_index")["disease_id"].to_dict()


def get_candidate_ids():
    candidates = np.array(bm.candidates("C2"))
    drug_id_map = bm.load("drugs").set_index("drug_index")["drug_id"].to_dict()
    return candidates, drug_id_map


def score_popularity(drug_idx_arr, disease_idx_arr):
    deg = bm.load("drugs").set_index("drug_index")["train_degree"].to_dict()
    row = np.array([deg.get(int(d), 0) for d in drug_idx_arr], dtype=float)
    return np.tile(row[:, None], (1, len(disease_idx_arr)))


def score_degree_product(drug_idx_arr, disease_idx_arr):
    ddeg = bm.load("drugs").set_index("drug_index")["train_degree"].to_dict()
    sdeg = bm.load("diseases").set_index("disease_index")["n_train_pos"].to_dict()
    drow = np.array([ddeg.get(int(d), 0) for d in drug_idx_arr], dtype=float)
    scol = np.array([sdeg.get(int(s), 0) for s in disease_idx_arr], dtype=float)
    return np.outer(drow, scol)


def score_rgcn(split_mode, seed, drug_idx_arr, disease_idx_arr):
    path = f"{CKPT_DIR}/rgcn_official_N0_{split_mode}_seed{seed}.pt"
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    z = ckpt["node_embeddings"]
    rel_vec = ckpt["model_state_dict"]["decoder.rel_emb"][ckpt["target_rel_id"]]
    drug_emb = z[torch.tensor(drug_idx_arr, dtype=torch.long)] * rel_vec
    disease_emb = z[torch.tensor(disease_idx_arr, dtype=torch.long)]
    return (drug_emb @ disease_emb.T).numpy()


def score_bipartite(model_tag, split_mode, seed, drug_idx_arr, disease_idx_arr):
    path = f"{CKPT_DIR}/{model_tag}_official_N0_{split_mode}_seed{seed}.pt"
    ckpt = torch.load(path, map_location="cpu", weights_only=False)
    z = ckpt["node_embeddings"] if "node_embeddings" in ckpt else ckpt["model_state_dict"]["emb.weight"]
    drug_emb = z[torch.tensor(drug_idx_arr, dtype=torch.long)]
    disease_emb = z[torch.tensor(disease_idx_arr, dtype=torch.long)]
    return (drug_emb @ disease_emb.T).numpy()


SCORERS = {
    "popularity": lambda sm, sd, d, q: score_popularity(d, q),
    "degree_product": lambda sm, sd, d, q: score_degree_product(d, q),
    "rgcn": lambda sm, sd, d, q: score_rgcn(sm, sd, d, q),
    "bprmf": lambda sm, sd, d, q: score_bipartite("bprmf", sm, sd, d, q),
    "lightgcn": lambda sm, sd, d, q: score_bipartite("lightgcn", sm, sd, d, q),
}

SAMPLER_NOTE = "N0_temporary (sampling/ 미구현 - negative_sampling.py placeholder)"


def git_short_hash(repo_dir):
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo_dir, stderr=subprocess.DEVNULL
        ).decode().strip()
    except Exception:
        return "unknown"


def main(args):
    t0 = time.time()
    bm.verify()

    disease_idx, disease_id_map = get_query_diseases()
    drug_idx, drug_id_map = get_candidate_ids()
    print(
        f"query diseases: {len(disease_idx):,} | candidates (C2): {len(drug_idx):,} "
        f"-> {len(disease_idx) * len(drug_idx):,} rows"
    )

    score_matrix = SCORERS[args.model](args.split_mode, args.seed, drug_idx, disease_idx)  # [drug, disease]

    rows_disease_id = np.repeat([disease_id_map[int(s)] for s in disease_idx], len(drug_idx))
    rows_drug_id = np.tile([drug_id_map[int(d)] for d in drug_idx], len(disease_idx))
    scores_flat = score_matrix.T.reshape(-1)  # disease-major, matches repeat/tile order above

    df = pd.DataFrame(
        {
            "disease_id": rows_disease_id,
            "drug_id": rows_drug_id,
            "score": scores_flat,
            "candidate_version": "C2_local_v1.1",
        }
    )

    run_id = f"{args.model}_N0_{args.split_mode}_seed{args.seed}"
    run_dir = os.path.join(TEAMREPO, "runs", run_id)
    os.makedirs(run_dir, exist_ok=True)
    out_path = os.path.join(run_dir, "scores.parquet")
    df.to_parquet(out_path, index=False)
    print(f"scores saved to {out_path} ({len(df):,} rows, {time.time()-t0:.1f}s)")

    config_path = os.path.join(run_dir, "config.yaml")
    with open(config_path, "w") as f:
        f.write(f"run_id: {run_id}\n")
        f.write(f"encoder: {args.model}\n")
        f.write(f"sampler: {SAMPLER_NOTE}\n")
        f.write(f"split_mode: {args.split_mode}\n")
        f.write(f"seed: {args.seed}\n")
        f.write("data_version: benchmark_v1.1_20261027\n")
        f.write(
            "candidate_version: C2_local_v1.1 (팀 candidates.parquet 미수신 - "
            "diseases.parquet val_query|test_query로 재현한 잠정 후보집합)\n"
        )
        f.write(f"code_hash: {git_short_hash(TEAMREPO)}\n")
        f.write(f"n_query_diseases: {len(disease_idx)}\n")
        f.write(f"n_candidates: {len(drug_idx)}\n")
        f.write(f"n_rows: {len(df)}\n")
    print(f"config saved to {config_path}")

    registry_path = os.path.join(TEAMREPO, "reports", "run_registry.csv")
    new_file = not os.path.exists(registry_path)
    with open(registry_path, "a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(
                [
                    "run_id", "code_hash", "data_version", "config", "seed",
                    "condition", "metric", "status", "failure_reason",
                ]
            )
        w.writerow(
            [
                run_id, git_short_hash(TEAMREPO), "benchmark_v1.1_20261027",
                f"models/{args.model} split_mode={args.split_mode}", args.seed,
                "N0", "n/a (evaluator 미실행, AUROC는 outputs/checkpoints 참고)",
                "완료", "",
            ]
        )
    print(f"run_registry.csv 갱신: {registry_path}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, choices=list(SCORERS.keys()))
    p.add_argument("--split_mode", default="temporal", choices=["temporal", "random_matched"])
    p.add_argument("--seed", type=int, default=0)
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
