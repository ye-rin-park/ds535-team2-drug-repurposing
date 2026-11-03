"""Chanhyeok(evaluation/)으로 넘길 disease x candidate 전체 점수표 생성.

팀 저장소 계약(models/README.md):
  runs/<run_id>/scores.parquet : disease_index, drug_index, score, candidate_version
  runs/<run_id>/config.yaml    : encoder, sampler 조건, seed, data/code hash
  reports/run_registry.csv     : 실행마다 한 줄 추가

evaluation/SEOKHWAN_QUICKSTART.md 권장대로 disease_index/drug_index(전역 PrimeKG
node index, raw logit)를 직접 쓴다 — drug_id/disease_id 같은 source ID로 변환하지
않는다(`--score-id-space index`로 바로 받을 수 있음).

candidate_version은 "C2_benchmark_v1.1"로 고정한다 — 2026-11-01 공식 패키지
수령·checksum 대조 완료(`reports/benchmark_v11_receipt.json`), C2=2,852 드럭으로
이전 "C2_local_v1.1" 잠정 재현과 내용이 같음을 확인했다.

N0~N3(R5, 동빈 님 공식 sampler + 고정 negative)과 N0_temporary(sampler 전 pilot)
체크포인트 두 가지 파일명 규칙을 모두 지원한다. 체크포인트에 저장된
val-NDCG@20 기반 checkpoint 선택 메타데이터(selection_criterion 등, 없으면
"unknown (pre-NDCG20-selection code)"로 표시)를 config.yaml에 그대로 적어
evaluation_protocol_20261101.md §2 "기존 checkpoint의 선택 기준은 모델 담당이
제공한다" 요건을 만족시킨다.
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
from official_data import TARGET_RELATION, bm

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CKPT_DIR = "/data/user_home/ysk6491/DS535/outputs/checkpoints"
CANDIDATE_VERSION = "C2_benchmark_v1.1"


def get_query_diseases():
    diseases = bm.load("diseases")
    q = diseases[diseases["val_query"] | diseases["test_query"]]
    return q["disease_index"].to_numpy()


def ckpt_path(model, strategy, seed):
    """R5(N0~N3, 고정 negative)와 N0_temporary(pre-sampler pilot) 두 명명 규칙 지원."""
    if strategy == "N0_temporary":
        legacy = f"{CKPT_DIR}/{model}_official_N0_temporal_seed{seed}.pt"
        if os.path.exists(legacy):
            return legacy
    return f"{CKPT_DIR}/{model}_{strategy}_seed{seed}.pt"


def selection_metadata(ckpt):
    return {
        "selection_criterion": ckpt.get("selection_criterion", "unknown (pre-NDCG20-selection code)"),
        "selected_epoch": ckpt.get("selected_epoch"),
        "val_ndcg20_at_selection": ckpt.get("val_ndcg20_at_selection"),
        "total_epochs": ckpt.get("total_epochs"),
    }


def score_popularity(drug_idx_arr, disease_idx_arr, **_):
    deg = bm.load("drugs").set_index("drug_index")["train_degree"].to_dict()
    row = np.array([deg.get(int(d), 0) for d in drug_idx_arr], dtype=float)
    return np.tile(row[:, None], (1, len(disease_idx_arr))), {"selection_criterion": "n/a (rule-based)"}


def score_degree_product(drug_idx_arr, disease_idx_arr, **_):
    ddeg = bm.load("drugs").set_index("drug_index")["train_degree"].to_dict()
    sdeg = bm.load("diseases").set_index("disease_index")["n_train_pos"].to_dict()
    drow = np.array([ddeg.get(int(d), 0) for d in drug_idx_arr], dtype=float)
    scol = np.array([sdeg.get(int(s), 0) for s in disease_idx_arr], dtype=float)
    return np.outer(drow, scol), {"selection_criterion": "n/a (rule-based)"}


def score_rgcn(model, strategy, seed, drug_idx_arr, disease_idx_arr):
    ckpt = torch.load(ckpt_path(model, strategy, seed), map_location="cpu", weights_only=False)
    z = ckpt["node_embeddings"]
    rel_vec = ckpt["model_state_dict"]["decoder.rel_emb"][ckpt["target_rel_id"]]
    drug_emb = z[torch.tensor(drug_idx_arr, dtype=torch.long)] * rel_vec
    disease_emb = z[torch.tensor(disease_idx_arr, dtype=torch.long)]
    return (drug_emb @ disease_emb.T).numpy(), selection_metadata(ckpt)


def score_bipartite(model, strategy, seed, drug_idx_arr, disease_idx_arr):
    ckpt = torch.load(ckpt_path(model, strategy, seed), map_location="cpu", weights_only=False)
    z = ckpt["node_embeddings"] if "node_embeddings" in ckpt else ckpt["model_state_dict"]["emb.weight"]
    drug_emb = z[torch.tensor(drug_idx_arr, dtype=torch.long)]
    disease_emb = z[torch.tensor(disease_idx_arr, dtype=torch.long)]
    return (drug_emb @ disease_emb.T).numpy(), selection_metadata(ckpt)


def score_kge(model, strategy, seed, drug_idx_arr, disease_idx_arr):
    """TransE/DistMult 등 PyKEEN 모델. score_hrt는 모델별 공식이 달라서(거리 vs
    쌍선형) embedding을 직접 다루지 않고 모델을 복원해 score_hrt를 그대로 쓴다."""
    from pykeen.models import model_resolver

    import types

    ckpt = torch.load(ckpt_path(model, strategy, seed), map_location="cpu", weights_only=False)
    cfg = ckpt["config"]
    entity_to_id = ckpt["entity_to_id"]
    relation_to_id = ckpt["relation_to_id"]

    dummy_factory = types.SimpleNamespace(
        num_entities=cfg["num_entities"],
        num_relations=cfg["num_relations"],
        entity_to_id=entity_to_id,
        relation_to_id=relation_to_id,
        create_inverse_triples=False,
    )

    model_cls = model_resolver.lookup(cfg["model"])
    pk_model = model_cls(
        triples_factory=dummy_factory, embedding_dim=cfg["embedding_dim"], random_seed=cfg.get("seed", 0)
    )
    pk_model.load_state_dict(ckpt["model_state_dict"])
    pk_model.eval()

    rel_id = relation_to_id[TARGET_RELATION]
    h_ids = np.array([entity_to_id[str(int(d))] for d in drug_idx_arr])
    t_ids = np.array([entity_to_id[str(int(s))] for s in disease_idx_arr])
    n_d, n_s = len(h_ids), len(t_ids)
    h_grid = np.repeat(h_ids, n_s)
    t_grid = np.tile(t_ids, n_d)
    r_grid = np.full(n_d * n_s, rel_id)
    hrt = torch.tensor(np.stack([h_grid, r_grid, t_grid], axis=1), dtype=torch.long)
    with torch.no_grad():
        scores = pk_model.score_hrt(hrt).squeeze(-1).numpy()
    return scores.reshape(n_d, n_s), selection_metadata(ckpt)


SCORERS = {
    "popularity": lambda m, s, seed, d, q: score_popularity(d, q),
    "degree_product": lambda m, s, seed, d, q: score_degree_product(d, q),
    "rgcn": score_rgcn,
    "bprmf": score_bipartite,
    "lightgcn": score_bipartite,
    "transe": score_kge,
    "distmult": score_kge,
}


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

    disease_idx = get_query_diseases()
    drug_idx = np.sort(np.array(bm.candidates("C2")))
    print(
        f"query diseases: {len(disease_idx):,} | candidates (C2): {len(drug_idx):,} "
        f"-> {len(disease_idx) * len(drug_idx):,} rows"
    )

    score_matrix, sel_meta = SCORERS[args.model](args.model, args.strategy, args.seed, drug_idx, disease_idx)

    rows_disease_idx = np.repeat(disease_idx, len(drug_idx))
    rows_drug_idx = np.tile(drug_idx, len(disease_idx))
    scores_flat = score_matrix.T.reshape(-1)  # disease-major, matches repeat/tile order above

    df = pd.DataFrame(
        {
            "disease_index": rows_disease_idx,
            "drug_index": rows_drug_idx,
            "score": scores_flat,
            "candidate_version": CANDIDATE_VERSION,
        }
    )

    run_id = f"{args.model}_{args.strategy}_seed{args.seed}"
    run_dir = os.path.join(TEAMREPO, "runs", run_id)
    os.makedirs(run_dir, exist_ok=True)
    out_path = os.path.join(run_dir, "scores.parquet")
    df.to_parquet(out_path, index=False)
    print(f"scores saved to {out_path} ({len(df):,} rows, {time.time()-t0:.1f}s)")

    config_path = os.path.join(run_dir, "config.yaml")
    with open(config_path, "w") as f:
        f.write(f"run_id: {run_id}\n")
        f.write(f"encoder: {args.model}\n")
        f.write(f"sampler: {args.strategy}\n")
        f.write(f"split_mode: {args.split_mode}\n")
        f.write(f"seed: {args.seed}\n")
        f.write("data_version: benchmark_v1.1_20261027\n")
        f.write(f"candidate_version: {CANDIDATE_VERSION}\n")
        f.write(f"code_hash: {git_short_hash(TEAMREPO)}\n")
        f.write(f"n_query_diseases: {len(disease_idx)}\n")
        f.write(f"n_candidates: {len(drug_idx)}\n")
        f.write(f"n_rows: {len(df)}\n")
        for key, value in sel_meta.items():
            f.write(f"{key}: {value}\n")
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
                args.strategy, f"selection={sel_meta['selection_criterion']}",
                "완료", "",
            ]
        )
    print(f"run_registry.csv 갱신: {registry_path}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, choices=list(SCORERS.keys()))
    p.add_argument("--split_mode", default="temporal", choices=["temporal", "random_matched"])
    p.add_argument("--seed", type=int, default=0)
    p.add_argument(
        "--strategy", default="N0", choices=["N0", "N1", "N2", "N3", "N0_temporary"],
        help="N0~N3 = R5 고정 negative 체크포인트. N0_temporary = sampler 이전 pilot 체크포인트.",
    )
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
