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
from negative_sampling import known_positive_sets
from official_data import DATA_VERSION, TARGET_RELATION, bm

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CKPT_DIR = "/data/user_home/ysk6491/DS535/outputs/checkpoints"
# v1.1 기본값은 과거 scores.parquet들과 글자 그대로 맞춰야 하므로 그대로 둔다.
CANDIDATE_VERSION = "C2_benchmark_v1.1" if DATA_VERSION == "benchmark_v1.1_20261027" else f"C2_{DATA_VERSION}"


def get_query_diseases():
    diseases = bm.load("diseases")
    q = diseases[diseases["val_query"] | diseases["test_query"]]
    return q["disease_index"].to_numpy()


def get_random_split_dir(split_seed):
    return os.path.join(TEAMREPO, "runs", f"random_matched_{DATA_VERSION}", f"split_seed{split_seed}")


def get_query_diseases_random(split_seed):
    """R4: candidates.parquet(generate_random_matched_split.py가 random split 자신의
    val/test query 질병 합집합으로 재구성해둔 것)에서 그대로 읽어온다 — 공식
    query 질병 집합(824개)과는 다른 집합이라 재사용하면 안 된다(실측: 38%가 밖에
    있었음)."""
    candidates = pd.read_parquet(os.path.join(get_random_split_dir(split_seed), "candidates.parquet"))
    return np.sort(candidates["disease_id"].astype(int).unique())


def ckpt_path(model, strategy, seed, split_mode="temporal"):
    """R5(N0~N3, 고정 negative)와 N0_temporary(pre-sampler pilot, temporal/random_matched)
    두 명명 규칙 지원."""
    if strategy == "N0_temporary":
        legacy = f"{CKPT_DIR}/{model}_official_N0_{split_mode}_seed{seed}.pt"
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


def score_popularity(drug_idx_arr, disease_idx_arr, drug_degree=None, **_):
    """drug_degree가 주어지면 그걸 쓴다(R4 random_matched — train 구성이 바뀌므로
    공식 train_degree를 그대로 쓰면 안 됨, EXTENDED_QUICKSTART.md 2절 참고).
    없으면 공식(temporal) train_degree."""
    deg = drug_degree if drug_degree is not None else bm.load("drugs").set_index("drug_index")["train_degree"].to_dict()
    row = np.array([deg.get(int(d), 0) for d in drug_idx_arr], dtype=float)
    return np.tile(row[:, None], (1, len(disease_idx_arr))), {"selection_criterion": "n/a (rule-based)"}


def score_degree_product(drug_idx_arr, disease_idx_arr, drug_degree=None, disease_degree=None, **_):
    ddeg = drug_degree if drug_degree is not None else bm.load("drugs").set_index("drug_index")["train_degree"].to_dict()
    sdeg = disease_degree if disease_degree is not None else bm.load("diseases").set_index("disease_index")["n_train_pos"].to_dict()
    drow = np.array([ddeg.get(int(d), 0) for d in drug_idx_arr], dtype=float)
    scol = np.array([sdeg.get(int(s), 0) for s in disease_idx_arr], dtype=float)
    return np.outer(drow, scol), {"selection_criterion": "n/a (rule-based)"}


def score_item_knn(drug_idx_arr, disease_idx_arr, k=10, **_):
    """item-kNN disease-similarity voting (규칙 기반, 학습 없음).

    질병 간 유사도는 유전자 집합 Jaccard(encoders.txgnn.build_disease_similarity_topk,
    train-cutoff 이전 disease_genes 스냅샷이라 누수 없음)로 정의한다. 질의 질병의
    top-k 비슷한 질병들이 train에서 치료제로 쓴 약물에, 유사도를 가중치로 투표한다
    — 전형적 item-kNN collaborative filtering을 disease 축으로 뒤집은 것.
    유전자 정보가 없는(이웃 0개) 질병은 전부 0점 — cold-start를 메우는 게
    목적이 아니라 '비슷한 질병 신호'의 유용성 자체를 보는 진단용 baseline이다.
    """
    from encoders.txgnn import build_disease_similarity_topk

    disease_genes = bm.load("disease_genes")
    neighbor_topk = build_disease_similarity_topk(disease_genes, k=k)
    known_by_disease = known_positive_sets(bm.train_positives())

    drug_row = {int(d): i for i, d in enumerate(drug_idx_arr)}
    scores = np.zeros((len(drug_idx_arr), len(disease_idx_arr)), dtype=float)
    for j, disease in enumerate(disease_idx_arr):
        for neighbor, sim in neighbor_topk.get(int(disease), ()):
            for drug in known_by_disease.get(neighbor, ()):
                i = drug_row.get(int(drug))
                if i is not None:
                    scores[i, j] += sim
    return scores, {"selection_criterion": f"n/a (rule-based item-kNN, k={k})"}


def score_dwpc_path(drug_idx_arr, disease_idx_arr, w=0.4, **_):
    """DWPC(Degree-Weighted Path Count; Himmelstein & Baranzini 2015, Hetionet/
    Rephetio) 간이 버전 — Drug-Gene-Disease metapath 하나만 쓴다(유전적 근거).

    score(drug, disease) = sum_g A[drug,g] * B[disease,g] * deg(g)^(-w)
    deg(g) = 이 gene과 연결된 drug_targets + disease_genes 엣지 총수. 중간
    노드(gene)의 차수가 높을수록(흔한 타깃/범용 유전자) 가중치를 깎아 허브를
    통한 가짜 경로를 억누른다. 공식 Rephetio는 여러 metapath를 logistic
    regression으로 합치지만, 여기서는 단일 유전적 경로의 raw 신호만 본다.
    """
    import scipy.sparse as sp

    drug_targets = bm.load("drug_targets")
    disease_genes = bm.load("disease_genes")
    drugs_all = np.sort(bm.load("drugs")["drug_index"].unique())
    diseases_all = np.sort(bm.load("diseases")["disease_index"].unique())
    genes = np.sort(np.union1d(drug_targets["gene_index"].unique(), disease_genes["gene_index"].unique()))

    d_pos = {int(d): i for i, d in enumerate(drugs_all)}
    s_pos = {int(s): i for i, s in enumerate(diseases_all)}
    g_pos = {int(g): i for i, g in enumerate(genes)}

    dt_rows = drug_targets["drug_index"].map(d_pos).to_numpy()
    dt_cols = drug_targets["gene_index"].map(g_pos).to_numpy()
    A = sp.csr_matrix((np.ones(len(dt_rows)), (dt_rows, dt_cols)), shape=(len(drugs_all), len(genes)))

    dg_rows = disease_genes["disease_index"].map(s_pos).to_numpy()
    dg_cols = disease_genes["gene_index"].map(g_pos).to_numpy()
    B = sp.csr_matrix((np.ones(len(dg_rows)), (dg_rows, dg_cols)), shape=(len(diseases_all), len(genes)))

    gene_deg = np.asarray(A.sum(axis=0)).ravel() + np.asarray(B.sum(axis=0)).ravel()
    gene_weight = np.where(gene_deg > 0, gene_deg ** (-w), 0.0)
    full_scores = (A @ sp.diags(gene_weight) @ B.T).toarray()

    drug_rows = [d_pos[int(d)] for d in drug_idx_arr]
    disease_cols = [s_pos[int(s)] for s in disease_idx_arr]
    scores = full_scores[np.ix_(drug_rows, disease_cols)]
    return scores, {"selection_criterion": f"n/a (rule-based DWPC, w={w})"}


def score_rgcn(model, strategy, seed, drug_idx_arr, disease_idx_arr, split_mode="temporal"):
    ckpt = torch.load(ckpt_path(model, strategy, seed, split_mode), map_location="cpu", weights_only=False)
    z = ckpt["node_embeddings"]
    rel_vec = ckpt["model_state_dict"]["decoder.rel_emb"][ckpt["target_rel_id"]]
    drug_emb = z[torch.tensor(drug_idx_arr, dtype=torch.long)] * rel_vec
    disease_emb = z[torch.tensor(disease_idx_arr, dtype=torch.long)]
    return (drug_emb @ disease_emb.T).numpy(), selection_metadata(ckpt)


def score_bipartite(model, strategy, seed, drug_idx_arr, disease_idx_arr, split_mode="temporal"):
    ckpt = torch.load(ckpt_path(model, strategy, seed, split_mode), map_location="cpu", weights_only=False)
    z = ckpt["node_embeddings"] if "node_embeddings" in ckpt else ckpt["model_state_dict"]["emb.weight"]
    drug_emb = z[torch.tensor(drug_idx_arr, dtype=torch.long)]
    disease_emb = z[torch.tensor(disease_idx_arr, dtype=torch.long)]
    return (drug_emb @ disease_emb.T).numpy(), selection_metadata(ckpt)


def score_kge(model, strategy, seed, drug_idx_arr, disease_idx_arr, split_mode="temporal"):
    """TransE/DistMult 등 PyKEEN 모델. score_hrt는 모델별 공식이 달라서(거리 vs
    쌍선형) embedding을 직접 다루지 않고 모델을 복원해 score_hrt를 그대로 쓴다."""
    from pykeen.models import model_resolver

    import types

    ckpt = torch.load(ckpt_path(model, strategy, seed, split_mode), map_location="cpu", weights_only=False)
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


def _popularity_degrees(split_mode, split_seed):
    """random_matched면 그 split의 train positive로 다시 센 degree(R4,
    EXTENDED_QUICKSTART.md 2절: "train popularity와 cold-start도 각 분할의
    train positive에서 다시 계산해야 한다"), 아니면 공식(temporal) train_degree."""
    if split_mode != "random_matched":
        return None, None
    from r4_matched_split import build_random_split, recompute_degree_random

    pairs_r = build_random_split(split_seed)
    return recompute_degree_random(pairs_r)


SCORERS = {
    "popularity": lambda m, s, seed, split_mode, split_seed, d, q: score_popularity(
        d, q, drug_degree=_popularity_degrees(split_mode, split_seed)[0]
    ),
    "degree_product": lambda m, s, seed, split_mode, split_seed, d, q: score_degree_product(
        d, q, *_popularity_degrees(split_mode, split_seed)
    ),
    "rgcn": lambda m, s, seed, split_mode, split_seed, d, q: score_rgcn(m, s, seed, d, q, split_mode=split_mode),
    "txgnn": lambda m, s, seed, split_mode, split_seed, d, q: score_rgcn(m, s, seed, d, q, split_mode=split_mode),
    "hgt": lambda m, s, seed, split_mode, split_seed, d, q: score_rgcn(m, s, seed, d, q, split_mode=split_mode),
    "drdm": lambda m, s, seed, split_mode, split_seed, d, q: score_rgcn(m, s, seed, d, q, split_mode=split_mode),
    "bprmf": lambda m, s, seed, split_mode, split_seed, d, q: score_bipartite(m, s, seed, d, q, split_mode=split_mode),
    "lightgcn": lambda m, s, seed, split_mode, split_seed, d, q: score_bipartite(m, s, seed, d, q, split_mode=split_mode),
    "transe": lambda m, s, seed, split_mode, split_seed, d, q: score_kge(m, s, seed, d, q, split_mode=split_mode),
    "distmult": lambda m, s, seed, split_mode, split_seed, d, q: score_kge(m, s, seed, d, q, split_mode=split_mode),
    "rotate": lambda m, s, seed, split_mode, split_seed, d, q: score_kge(m, s, seed, d, q, split_mode=split_mode),
    "complex": lambda m, s, seed, split_mode, split_seed, d, q: score_kge(m, s, seed, d, q, split_mode=split_mode),
    "item_knn": lambda m, s, seed, split_mode, split_seed, d, q: score_item_knn(d, q),
    "dwpc_path": lambda m, s, seed, split_mode, split_seed, d, q: score_dwpc_path(d, q),
}


def git_short_hash(repo_dir):
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=repo_dir, stderr=subprocess.DEVNULL
        ).decode().strip()
    except Exception:
        return "unknown"


def main(args):
    global CKPT_DIR
    CKPT_DIR = args.ckpt_dir
    t0 = time.time()
    bm.verify()

    if args.split_mode == "random_matched":
        disease_idx = get_query_diseases_random(args.split_seed)
    else:
        disease_idx = get_query_diseases()
    drug_idx = np.sort(np.array(bm.candidates("C2")))
    print(
        f"query diseases: {len(disease_idx):,} | candidates (C2): {len(drug_idx):,} "
        f"-> {len(disease_idx) * len(drug_idx):,} rows"
    )

    score_matrix, sel_meta = SCORERS[args.model](
        args.model, args.strategy, args.seed, args.split_mode, args.split_seed, drug_idx, disease_idx
    )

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

    run_id = f"{args.model}_{args.strategy}_seed{args.seed}{args.run_tag}"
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
        f.write(f"data_version: {DATA_VERSION}\n")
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
                run_id, git_short_hash(TEAMREPO), DATA_VERSION,
                f"models/{args.model} split_mode={args.split_mode}", args.seed,
                args.strategy, f"selection={sel_meta['selection_criterion']}",
                "완료", "",
            ]
        )
    print(f"run_registry.csv 갱신: {registry_path}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, choices=list(SCORERS.keys()))
    p.add_argument("--split_mode", default="temporal", choices=["temporal", "random_matched", "permuted_audit"])
    p.add_argument("--split_seed", type=int, default=0, help="random_matched일 때만 사용 — runs/random_matched_<DATA_VERSION>/split_seed{N} 선택")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument(
        "--strategy", default="N0", choices=["N0", "N1", "N2", "N3", "N0_temporary"],
        help="N0~N3 = R5 고정 negative 체크포인트. N0_temporary = sampler 이전 pilot 체크포인트.",
    )
    p.add_argument("--ckpt_dir", default=CKPT_DIR, help="체크포인트 디렉터리 (다른 benchmark 버전용으로 분리 가능)")
    p.add_argument("--run_tag", default="", help="run_id/runs/<run_id> 접미사 (다른 benchmark 버전 결과와 겹치지 않도록)")
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
