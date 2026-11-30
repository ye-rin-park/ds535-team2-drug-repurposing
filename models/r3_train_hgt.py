"""HGT(Hu et al., WWW 2020) — 공식 benchmark_v1.1, N0~N3 고정 negative(R5).

`r3_train_rgcn.py`와 구조는 거의 같다 — message passing encoder만 RGCNConv
(relation-id 하나로 구분)에서 PyG 공식 `HGTConv`(타입별 attention, 10개 노드
타입 x 44개 meta-relation)로 바뀐다. 그래프 로딩, N0~N3 고정 negative, val
NDCG@20 checkpoint 선택, 체크포인트 포맷은 R-GCN과 동일 — `encoders/hgt.py`
의 `encode()`가 R-GCN과 같은 [num_nodes, hidden] global 텐서를 내놓기 때문에
`export_scores.py`의 `score_rgcn()`을 그대로 재사용한다(SCORERS에 "hgt" 추가).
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
from encoders.hgt import HGTLinkPredictor, build_hetero_graph
from negative_sampling import (
    eval_pairs_with_n0_negatives,
    known_positive_sets,
    load_fixed_negatives,
    sample_n0_negatives,
)
from official_data import (
    DATA_VERSION,
    TARGET_RELATION,
    bm,
    build_relation_vocab,
    pairs_to_edge_index,
)
from r4_matched_split import (
    build_random_split,
    eval_queries_random,
    train_positives_random,
)
from r7_permuted_split import build_permuted_split, train_positives_permuted
from val_selection import BestCheckpointTracker, macro_val_ndcg20


def evaluate_auc(model, z, split, candidates, target_rel_id, device, seed, queries=None):
    pos_edge_index, neg_edge_index = eval_pairs_with_n0_negatives(split, candidates, seed, queries=queries)
    pos_edge_index, neg_edge_index = pos_edge_index.to(device), neg_edge_index.to(device)

    query_edge_index = torch.cat([pos_edge_index, neg_edge_index], dim=1)
    query_edge_type = torch.full(
        (query_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device
    )
    scores = model.decode(z, query_edge_index, query_edge_type).sigmoid().cpu().numpy()
    n = pos_edge_index.size(1)
    labels = np.concatenate([np.ones(n), np.zeros(n)])
    auc = roc_auc_score(labels, scores)
    raw = {
        "disease_index": pos_edge_index[1].cpu().tolist(),
        "pos_scores": scores[:n].tolist(),
        "neg_scores": scores[n:].tolist(),
    }
    return auc, n, raw


def main(args):
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"device: {device}")

    t0 = time.time()
    bm.verify()
    graph_df = bm.graph("primary")
    nodes = bm.load("nodes")
    num_nodes = len(nodes)
    print(f"graph_train: {len(graph_df):,} edges, num_nodes={num_nodes:,} (loaded in {time.time()-t0:.1f}s)")

    rel2id = build_relation_vocab(graph_df)  # target_rel_id는 decoder 쪽 호환용으로만 씀
    target_rel_id = rel2id[TARGET_RELATION]
    num_relations = len(rel2id)

    t0 = time.time()
    metadata, type_sizes, type_global_idx, edge_index_dict, _ = build_hetero_graph(nodes, graph_df)
    edge_index_dict = {k: v.to(device) for k, v in edge_index_dict.items()}
    print(
        f"heterogeneous graph: {len(metadata[0])} node types, {len(metadata[1])} meta-relations "
        f"({time.time()-t0:.1f}s)"
    )
    for t, n in sorted(type_sizes.items(), key=lambda kv: -kv[1]):
        print(f"  - {t}: {n:,}")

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
    train_edge_index = pairs_to_edge_index(train_df).to(device)
    print(
        f"train positives: {len(train_df):,} | candidates (C2): {len(candidates):,} | "
        f"split_mode={args.split_mode}"
    )

    pos_weight = None
    if args.popularity_reweight_alpha > 0:
        drug_degree = train_df["drug_index"].value_counts()
        deg = drug_degree.loc[train_df["drug_index"].to_numpy()].to_numpy().astype(np.float32)
        w = deg ** (-args.popularity_reweight_alpha)
        w = w / w.mean()
        pos_weight = torch.tensor(w, dtype=torch.float32, device=device)
        print(
            f"popularity reweighting: alpha={args.popularity_reweight_alpha}, "
            f"weight range=[{w.min():.3f}, {w.max():.3f}]"
        )

    model = HGTLinkPredictor(
        type_sizes=type_sizes,
        metadata=metadata,
        type_global_idx=type_global_idx,
        num_nodes=num_nodes,
        num_relations=num_relations,
        hidden_channels=args.hidden_channels,
        num_layers=args.num_layers,
        heads=args.heads,
    ).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

    train_disease_np = train_df["disease_index"].to_numpy()

    fixed_negatives = args.negatives_path is not None
    if fixed_negatives:
        neg_disease_np, neg_drug_np = load_fixed_negatives(args.negatives_path, args.strategy)
        assert len(neg_disease_np) == len(train_disease_np), (
            f"고정 negative 수({len(neg_disease_np)}) != train positive 수({len(train_disease_np)}) "
            "— neg_per_positive=1 가정이 깨짐"
        )
        fixed_neg_edge_index = torch.tensor(
            np.stack([neg_drug_np, neg_disease_np]), dtype=torch.long, device=device
        )
        print(f"fixed negatives: strategy={args.strategy} ({args.negatives_path})")

    val_queries = (
        bm.eval_queries("val") if args.split_mode in ("temporal", "permuted_audit") else query_fn("val")
    )

    def score_fn(drug_idx_arr, disease_idx_arr, z_cur):
        rel_vec = model.decoder.rel_emb[target_rel_id]
        drug_emb = z_cur[torch.tensor(drug_idx_arr, dtype=torch.long, device=device)] * rel_vec
        disease_emb = z_cur[torch.tensor(disease_idx_arr, dtype=torch.long, device=device)]
        return (drug_emb @ disease_emb.T).detach().cpu().numpy()

    tracker = BestCheckpointTracker()
    best_state = None

    loss_log = []
    print(f"training (HGT, strategy={args.strategy}) ...")
    t0 = time.time()
    for epoch in range(1, args.epochs + 1):
        model.train()
        optimizer.zero_grad()

        if fixed_negatives:
            neg_edge_index = fixed_neg_edge_index
        else:
            rng = np.random.default_rng(args.seed * 1000 + epoch)
            neg_drug_np = sample_n0_negatives(train_disease_np, known_by_disease, candidates, rng)
            neg_edge_index = torch.tensor(
                np.stack([neg_drug_np, train_disease_np]), dtype=torch.long, device=device
            )

        z = model.encode(edge_index_dict)

        pos_type = torch.full((train_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device)
        neg_type = torch.full((neg_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device)
        pos_score = model.decode(z, train_edge_index, pos_type)
        neg_score = model.decode(z, neg_edge_index, neg_type)

        scores = torch.cat([pos_score, neg_score])
        labels = torch.cat([torch.ones_like(pos_score), torch.zeros_like(neg_score)])
        if pos_weight is not None:
            weights = torch.cat([pos_weight, torch.ones_like(neg_score)])
            loss = F.binary_cross_entropy_with_logits(scores, labels, weight=weights)
        else:
            loss = F.binary_cross_entropy_with_logits(scores, labels)
        loss.backward()
        optimizer.step()
        loss_log.append(loss.item())

        if epoch % args.log_every == 0 or epoch == args.epochs:
            model.eval()
            with torch.no_grad():
                z = model.encode(edge_index_dict)
                val_auc, n_val, _ = evaluate_auc(
                    model, z, "val", candidates, target_rel_id, device, seed=args.seed, queries=query_fn("val")
                )
                val_ndcg20 = macro_val_ndcg20(
                    lambda d, s: score_fn(d, s, z), candidates, val_queries, k=20
                )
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
        loss_log_path = os.path.join(args.loss_log_dir, f"hgt_{args.strategy}_seed{args.seed}_loss.csv")
        with open(loss_log_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["model", "strategy", "seed", "epoch", "loss", "n_train_pairs", "neg_per_positive"])
            for epoch_i, loss_val in enumerate(loss_log, start=1):
                w.writerow(["hgt", args.strategy, args.seed, epoch_i, loss_val, len(train_disease_np), 1])
        print(f"loss log saved to {loss_log_path}")

    model.eval()
    with torch.no_grad():
        z = model.encode(edge_index_dict)
        val_auc, n_val, val_raw = evaluate_auc(
            model, z, "val", candidates, target_rel_id, device, seed=args.seed, queries=query_fn("val")
        )
        test_auc, n_test, test_raw = evaluate_auc(
            model, z, "test", candidates, target_rel_id, device, seed=args.seed + 1, queries=query_fn("test")
        )
    print(f"final: val AUROC={val_auc:.4f} (n={n_val}) | test AUROC={test_auc:.4f} (n={n_test})")

    os.makedirs(args.ckpt_dir, exist_ok=True)
    reweight_tag = (
        f"_popreweight{args.popularity_reweight_alpha:g}" if args.popularity_reweight_alpha > 0 else ""
    )
    if fixed_negatives:
        ckpt_path = os.path.join(args.ckpt_dir, f"hgt_{args.strategy}_seed{args.seed}{reweight_tag}.pt")
    else:
        suffix = f"{args.split_mode}_seed{args.seed}"
        ckpt_path = os.path.join(args.ckpt_dir, f"hgt_official_N0_{suffix}{reweight_tag}.pt")
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "config": {
                "num_nodes": num_nodes,
                "num_relations": num_relations,
                "hidden_channels": args.hidden_channels,
                "num_layers": args.num_layers,
                "heads": args.heads,
                "seed": args.seed,
                "method": "HGT (Hu et al. 2020, PyG HGTConv)",
                "n_node_types": len(metadata[0]),
                "n_meta_relations": len(metadata[1]),
            },
            "rel2id": rel2id,
            "target_rel_id": target_rel_id,
            "node_embeddings": z.detach().cpu(),
            "candidates_C2": candidates,
            "val_auc": val_auc,
            "test_auc": test_auc,
            "val_raw": val_raw,
            "test_raw": test_raw,
            "data_version": DATA_VERSION,
            "negative_sampling": args.strategy if fixed_negatives else "N0_temporary",
            "negatives_path": args.negatives_path,
            "split_mode": args.split_mode,
            "popularity_reweight_alpha": args.popularity_reweight_alpha,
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
    p.add_argument("--hidden_channels", type=int, default=64)
    p.add_argument("--num_layers", type=int, default=2)
    p.add_argument("--heads", type=int, default=4)
    p.add_argument("--lr", type=float, default=1e-2)
    p.add_argument("--epochs", type=int, default=100)
    p.add_argument("--log_every", type=int, default=5)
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
    p.add_argument(
        "--popularity_reweight_alpha", type=float, default=0.0,
        help="R9: positive BCE를 약물 train degree^-alpha로 역가중(0=off, 기본값, R3와 동일)",
    )
    p.add_argument("--loss_log_dir", type=str, default="/data/user_home/ysk6491/DS535/outputs/r5_logs")
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
