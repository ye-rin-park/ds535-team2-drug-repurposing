"""TxGNN(Huang et al., Nature Medicine 2024) 간이 재구현 학습 스크립트 —
공식 benchmark_v1.1, N0~N3 고정 negative(R5).

구조는 `r3_train_rgcn.py`와 거의 같다(같은 graph/negative/val-selection
인프라를 공유) — 차이는 두 가지뿐이다.
1. 본 학습 전에 배경 KG 전체 relation으로 self-supervised 사전학습을 한 번
   거친다(`encoders.txgnn.pretrain_encoder`).
2. decoder에 넣기 전에 disease 임베딩을 유전자-Jaccard 기반 이웃 질병들과
   섞는 `DiseaseSignatureModule`을 통과시킨다.

재현 범위와 한계는 `encoders/txgnn.py` 모듈 docstring 참고 — 공식 TxGNN
코드의 포팅이 아니라 핵심 아이디어만 이 프로젝트 인프라에 맞춰 재구현한
것이다. 체크포인트 포맷은 R-GCN과 동일해서 `export_scores.py`의
`score_rgcn()`을 그대로 재사용한다(SCORERS 딕셔너리에 "txgnn" 추가).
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
from encoders.txgnn import TxGNNModel, build_disease_similarity_topk, pretrain_encoder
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
    graph_to_tensors,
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

    rel2id = build_relation_vocab(graph_df)
    target_rel_id = rel2id[TARGET_RELATION]
    num_relations = len(rel2id)
    print(f"relations: {num_relations} (background {num_relations-1} + target 1)")

    mp_edge_index, mp_edge_type = graph_to_tensors(graph_df, rel2id)
    mp_edge_index, mp_edge_type = mp_edge_index.to(device), mp_edge_type.to(device)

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

    t0 = time.time()
    disease_genes = bm.load("disease_genes")
    neighbor_topk = build_disease_similarity_topk(disease_genes, k=args.signature_k)
    n_with_neighbors = sum(1 for v in neighbor_topk.values() if v)
    print(
        f"disease signature: {n_with_neighbors:,}/{len(neighbor_topk):,} diseases have "
        f">=1 유전자-Jaccard 이웃 (k={args.signature_k}, {time.time()-t0:.1f}s)"
    )

    model = TxGNNModel(
        num_nodes=num_nodes,
        num_relations=num_relations,
        neighbor_topk=neighbor_topk,
        hidden_channels=args.hidden_channels,
        num_bases=args.num_bases,
        num_layers=args.num_layers,
    ).to(device)

    print(f"pretraining (배경 KG {num_relations-1}개 relation, self-supervised link prediction) ...")
    t0 = time.time()
    pretrain_losses = pretrain_encoder(
        model, mp_edge_index, mp_edge_type, num_nodes, num_relations, device,
        epochs=args.pretrain_epochs, batch_edges=args.pretrain_batch_edges,
        lr=args.pretrain_lr, seed=args.seed,
    )
    print(f"pretrained in {time.time()-t0:.1f}s, final loss={pretrain_losses[-1]:.4f}")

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
    print(f"training (TxGNN-lite, strategy={args.strategy}) ...")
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

        z = model.encode(mp_edge_index, mp_edge_type)
        z_sig = model.signature(z)

        pos_type = torch.full((train_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device)
        neg_type = torch.full((neg_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device)
        pos_score = model.decode(z_sig, train_edge_index, pos_type)
        neg_score = model.decode(z_sig, neg_edge_index, neg_type)

        scores = torch.cat([pos_score, neg_score])
        labels = torch.cat([torch.ones_like(pos_score), torch.zeros_like(neg_score)])
        loss = F.binary_cross_entropy_with_logits(scores, labels)
        loss.backward()
        optimizer.step()
        loss_log.append(loss.item())

        if epoch % args.log_every == 0 or epoch == args.epochs:
            model.eval()
            with torch.no_grad():
                z = model.encode(mp_edge_index, mp_edge_type)
                z_sig = model.signature(z)
                val_auc, n_val, _ = evaluate_auc(
                    model, z_sig, "val", candidates, target_rel_id, device, seed=args.seed, queries=query_fn("val")
                )
                val_ndcg20 = macro_val_ndcg20(
                    lambda d, s: score_fn(d, s, z_sig), candidates, val_queries, k=20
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
        loss_log_path = os.path.join(args.loss_log_dir, f"txgnn_{args.strategy}_seed{args.seed}_loss.csv")
        with open(loss_log_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["model", "strategy", "seed", "epoch", "loss", "n_train_pairs", "neg_per_positive"])
            for epoch_i, loss_val in enumerate(loss_log, start=1):
                w.writerow(["txgnn", args.strategy, args.seed, epoch_i, loss_val, len(train_disease_np), 1])
        print(f"loss log saved to {loss_log_path}")

    model.eval()
    with torch.no_grad():
        z = model.encode(mp_edge_index, mp_edge_type)
        z_sig = model.signature(z)
        val_auc, n_val, val_raw = evaluate_auc(
            model, z_sig, "val", candidates, target_rel_id, device, seed=args.seed, queries=query_fn("val")
        )
        test_auc, n_test, test_raw = evaluate_auc(
            model, z_sig, "test", candidates, target_rel_id, device, seed=args.seed + 1, queries=query_fn("test")
        )
    print(f"final: val AUROC={val_auc:.4f} (n={n_val}) | test AUROC={test_auc:.4f} (n={n_test})")

    os.makedirs(args.ckpt_dir, exist_ok=True)
    if fixed_negatives:
        ckpt_path = os.path.join(args.ckpt_dir, f"txgnn_{args.strategy}_seed{args.seed}.pt")
    else:
        suffix = f"{args.split_mode}_seed{args.seed}"
        ckpt_path = os.path.join(args.ckpt_dir, f"txgnn_official_N0_{suffix}.pt")
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "config": {
                "num_nodes": num_nodes,
                "num_relations": num_relations,
                "hidden_channels": args.hidden_channels,
                "num_bases": args.num_bases,
                "num_layers": args.num_layers,
                "seed": args.seed,
                "method": "TxGNN-lite (Huang et al. 2024 Nat Med 영감, 공식 코드 미포팅)",
                "pretrain_epochs": args.pretrain_epochs,
                "pretrain_final_loss": pretrain_losses[-1],
                "signature_k": args.signature_k,
                "n_diseases_with_signature_neighbors": n_with_neighbors,
            },
            "rel2id": rel2id,
            "target_rel_id": target_rel_id,
            "node_embeddings": z_sig.detach().cpu(),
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
    p.add_argument("--hidden_channels", type=int, default=64)
    p.add_argument("--num_bases", type=int, default=30)
    p.add_argument("--num_layers", type=int, default=2)
    p.add_argument("--lr", type=float, default=1e-2)
    p.add_argument("--epochs", type=int, default=100)
    p.add_argument("--pretrain_epochs", type=int, default=20)
    p.add_argument("--pretrain_batch_edges", type=int, default=200_000)
    p.add_argument("--pretrain_lr", type=float, default=1e-2)
    p.add_argument("--signature_k", type=int, default=10, help="질병당 유전자-Jaccard 이웃 수")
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
    p.add_argument("--loss_log_dir", type=str, default="/data/user_home/ysk6491/DS535/outputs/r5_logs")
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
