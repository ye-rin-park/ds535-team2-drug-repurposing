"""LightGCN — drug-disease 이분 그래프 전용 GNN (배경 KG 미사용).

R-GCN과의 차이: R-GCN은 27개 relation 전체 배경 KG 위에서 메시지 패싱하지만,
LightGCN은 drug-disease train positive 엣지만으로 이루어진 이분 그래프 위에서
propagation한다(linear, activation 없음, feature transform 없음 — 원 논문 그대로).
"BPR-MF(이분 그래프, 구조 없음) vs LightGCN(이분 그래프, 구조 있음) vs R-GCN(전체
KG, 구조 있음)" 3단 비교로 "어떤 종류의 구조 정보가 기여하는가"를 분리한다.
"""

import argparse
import csv
import os
import sys
import time

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from encoders.bipartite import LightGCN, build_norm_adj
from negative_sampling import (
    eval_pairs_with_n0_negatives,
    known_positive_sets,
    load_fixed_negatives_aligned,
    sample_n0_negatives,
)
from official_data import DATA_VERSION, bm, pairs_to_edge_index
from r4_matched_split import build_random_split, eval_queries_random, train_positives_random
from r7_permuted_split import build_permuted_split, train_positives_permuted
from val_selection import BestCheckpointTracker, macro_val_ndcg20


def evaluate_auc(model, z, split, candidates, seed, queries=None):
    pos_edge_index, neg_edge_index = eval_pairs_with_n0_negatives(split, candidates, seed, queries=queries)
    model.eval()
    with torch.no_grad():
        pos_scores = model.score(z, pos_edge_index[0], pos_edge_index[1]).sigmoid().numpy()
        neg_scores = model.score(z, neg_edge_index[0], neg_edge_index[1]).sigmoid().numpy()
    n = pos_edge_index.size(1)
    labels = np.concatenate([np.ones(n), np.zeros(n)])
    scores = np.concatenate([pos_scores, neg_scores])
    auc = roc_auc_score(labels, scores)
    raw = {
        "disease_index": pos_edge_index[1].tolist(),
        "pos_scores": pos_scores.tolist(),
        "neg_scores": neg_scores.tolist(),
    }
    return auc, n, raw


def main(args):
    torch.manual_seed(args.seed)
    t0 = time.time()
    bm.verify()
    nodes = bm.load("nodes")
    num_nodes = len(nodes)

    candidates = bm.candidates("C2")
    if args.split_mode == "temporal":
        train_df = bm.train_positives()
        query_fn = lambda split: None  # noqa: E731
    elif args.split_mode == "random_matched":
        pairs_r = build_random_split(args.split_seed)
        train_df = train_positives_random(pairs_r)
        query_fn = lambda split: eval_queries_random(pairs_r, split)  # noqa: E731
    else:  # permuted_audit
        pairs_p = build_permuted_split(args.split_seed)
        train_df = train_positives_permuted(pairs_p)
        query_fn = lambda split: None  # noqa: E731
    known_by_disease = known_positive_sets(train_df)
    train_edge_index = pairs_to_edge_index(train_df)
    print(
        f"train positives: {len(train_df):,} | candidates (C2): {len(candidates):,} | "
        f"split_mode={args.split_mode} (loaded in {time.time()-t0:.1f}s)"
    )

    norm_adj = build_norm_adj(train_edge_index[0], train_edge_index[1], num_nodes)

    model = LightGCN(num_nodes=num_nodes, dim=args.dim, num_layers=args.num_layers)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

    train_drug_np = train_df["drug_index"].to_numpy()
    train_disease_np = train_df["disease_index"].to_numpy()

    fixed_negatives = args.negatives_path is not None
    if fixed_negatives:
        drug_pos_np, disease_pos_np, neg_drug_fixed_np = load_fixed_negatives_aligned(
            train_df, args.negatives_path, args.strategy
        )
        fixed_pos_edge_index = torch.tensor(np.stack([drug_pos_np, disease_pos_np]), dtype=torch.long)
        fixed_neg_drug = torch.tensor(neg_drug_fixed_np, dtype=torch.long)
        print(f"fixed negatives: strategy={args.strategy} ({args.negatives_path})")

    val_queries = (
        bm.eval_queries("val") if args.split_mode in ("temporal", "permuted_audit") else query_fn("val")
    )

    def score_fn(drug_idx_arr, disease_idx_arr, z_cur):
        drug_t = torch.tensor(drug_idx_arr, dtype=torch.long)
        disease_t = torch.tensor(disease_idx_arr, dtype=torch.long)
        return (z_cur[drug_t] @ z_cur[disease_t].T).detach().numpy()

    tracker = BestCheckpointTracker()
    best_state = None

    loss_log = []
    print(f"training (LightGCN, strategy={args.strategy}) ...")
    t0 = time.time()
    for epoch in range(1, args.epochs + 1):
        model.train()
        optimizer.zero_grad()

        z = model.propagate(norm_adj)
        if fixed_negatives:
            pos_score = model.score(z, fixed_pos_edge_index[0], fixed_pos_edge_index[1])
            neg_score = model.score(z, fixed_neg_drug, fixed_pos_edge_index[1])
        else:
            rng = np.random.default_rng(args.seed * 1000 + epoch)
            neg_drug_np = sample_n0_negatives(train_disease_np, known_by_disease, candidates, rng)
            pos_score = model.score(z, train_edge_index[0], train_edge_index[1])
            neg_score = model.score(z, torch.tensor(neg_drug_np, dtype=torch.long), train_edge_index[1])

        loss = -F.logsigmoid(pos_score - neg_score).mean()
        loss.backward()
        optimizer.step()
        loss_log.append(loss.item())

        if epoch % args.log_every == 0 or epoch == args.epochs:
            model.eval()
            with torch.no_grad():
                z = model.propagate(norm_adj)
                val_auc, n_val, _ = evaluate_auc(
                    model, z, "val", candidates, seed=args.seed, queries=query_fn("val")
                )
                val_ndcg20 = macro_val_ndcg20(lambda d, s: score_fn(d, s, z), candidates, val_queries, k=20)
            is_best = tracker.update(epoch, val_ndcg20)
            if is_best:
                best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
            ndcg_str = f"{val_ndcg20:.4f}" if val_ndcg20 is not None else "n/a"
            print(
                f"  epoch {epoch:3d} | loss {loss.item():.4f} | val AUROC {val_auc:.4f} (n={n_val}) "
                f"| val NDCG@20 {ndcg_str}{' *best*' if is_best else ''}"
            )

    print(f"trained in {time.time()-t0:.1f}s")
    if best_state is not None:
        model.load_state_dict(best_state)
        print(
            f"selected checkpoint: epoch {tracker.best_epoch} "
            f"(val macro NDCG@20={tracker.best_value:.4f}, evaluation_protocol_20261101.md §2 기준)"
        )
        selection_criterion = "val_macro_ndcg@20"
        selected_epoch = tracker.best_epoch
        selected_val_ndcg20 = tracker.best_value
    else:
        print("selected checkpoint: final epoch (val NDCG@20 계산 불가 — val query 없음)")
        selection_criterion = "final_epoch (val_ndcg20_unavailable)"
        selected_epoch = args.epochs
        selected_val_ndcg20 = None

    if fixed_negatives:
        os.makedirs(args.loss_log_dir, exist_ok=True)
        loss_log_path = os.path.join(args.loss_log_dir, f"lightgcn_{args.strategy}_seed{args.seed}_loss.csv")
        with open(loss_log_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["model", "strategy", "seed", "epoch", "loss", "n_train_pairs", "neg_per_positive"])
            for epoch_i, loss_val in enumerate(loss_log, start=1):
                w.writerow(["lightgcn", args.strategy, args.seed, epoch_i, loss_val, len(train_disease_np), 1])
        print(f"loss log saved to {loss_log_path}")

    model.eval()
    with torch.no_grad():
        z = model.propagate(norm_adj)
        val_auc, n_val, val_raw = evaluate_auc(model, z, "val", candidates, seed=args.seed, queries=query_fn("val"))
        test_auc, n_test, test_raw = evaluate_auc(
            model, z, "test", candidates, seed=args.seed + 1, queries=query_fn("test")
        )
    print(f"final: val AUROC={val_auc:.4f} (n={n_val}) | test AUROC={test_auc:.4f} (n={n_test})")

    os.makedirs(args.ckpt_dir, exist_ok=True)
    if fixed_negatives:
        ckpt_path = os.path.join(args.ckpt_dir, f"lightgcn_{args.strategy}_seed{args.seed}.pt")
    else:
        suffix = f"{args.split_mode}_seed{args.seed}"
        ckpt_path = os.path.join(args.ckpt_dir, f"lightgcn_official_N0_{suffix}.pt")
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "config": {
                "num_nodes": num_nodes,
                "dim": args.dim,
                "num_layers": args.num_layers,
                "seed": args.seed,
            },
            "node_embeddings": z.detach(),
            "candidates_C2": candidates,
            "val_auc": val_auc,
            "test_auc": test_auc,
            "val_raw": val_raw,
            "test_raw": test_raw,
            "data_version": DATA_VERSION,
            "negative_sampling": args.strategy if fixed_negatives else "N0_temporary",
            "negatives_path": args.negatives_path,
            "split_mode": args.split_mode,
            "split_seed": args.split_seed,
            "status": "temporary",
            "selection_criterion": selection_criterion,
            "selected_epoch": selected_epoch,
            "val_ndcg20_at_selection": selected_val_ndcg20,
            "val_ndcg20_history": tracker.history,
            "total_epochs": args.epochs,
        },
        ckpt_path,
    )
    print(f"checkpoint saved to {ckpt_path}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--dim", type=int, default=64)
    p.add_argument("--num_layers", type=int, default=3)
    p.add_argument("--lr", type=float, default=1e-2)
    p.add_argument("--epochs", type=int, default=100)
    p.add_argument("--log_every", type=int, default=20)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--ckpt_dir", type=str, default="/data/user_home/ysk6491/DS535/outputs/checkpoints")
    p.add_argument(
        "--split_mode", type=str, default="temporal",
        choices=["temporal", "random_matched", "permuted_audit"],
    )
    p.add_argument("--split_seed", type=int, default=0)
    p.add_argument(
        "--negatives_path", type=str, default=None,
        help="동빈 님 고정 negative set parquet 경로 (R5). 주면 매 epoch 재샘플링 대신 이걸 고정해서 씀",
    )
    p.add_argument("--strategy", type=str, default="N0", choices=["N0", "N1", "N2", "N3"])
    p.add_argument("--loss_log_dir", type=str, default="/data/user_home/ysk6491/DS535/outputs/r5_logs")
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
