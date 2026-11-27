"""DRDM-lite — Meng et al. 2025 ("Adaptive debiasing learning for drug
repositioning", J Biomed Inform 167:104843, DOI 10.1016/j.jbi.2025.104843)의
핵심 아이디어만 간이 재구현한 popularity-aware debiasing 경쟁자.

원 논문 전문은 paywalled라 초록 수준 설명만으로 재구현했다 (TxGNN과 동일한
사정 — encoders/txgnn.py 참고). 원문이 구체적으로 명시하지 않은 손실 가중치
식·augmentation 방식·하이퍼파라미터는 이 프로젝트에서 직접 설계했고, 공식
코드베이스를 포팅한 것이 아니다. 초록이 설명하는 두 핵심 아이디어:
  1. adaptive reweighting: 학습 중 association(= train positive) 가중치를
     조정해 long-tail drug/disease 표현을 보강한다.
  2. dual-view contrastive learning: 보조 self-supervised 신호로 쓴다.

구현:
  1. popularity-inverse 가중 BCE: 각 train positive (drug, disease) 쌍에
     train 내 drug 등장 횟수^(-alpha) * disease 등장 횟수^(-alpha) 가중치를
     주고 평균 1로 정규화 — 인기 drug/disease 쌍의 loss 기여를 줄이고
     long-tail 쌍의 기여를 늘린다.
  2. dual-view graph contrastive: 배경 KG 엣지를 매 epoch 독립적으로 두 번
     random dropout해서(view1, view2) R-GCNEncoder로 각각 인코딩하고,
     같은 노드의 두 view 임베딩을 양성쌍으로 하는 batch 내 InfoNCE(NT-Xent)를
     보조 손실로 더한다.

인코더/디코더는 RGCNLinkPredictor(encoders/rgcn.py)를 그대로 재사용한다 —
구조는 R-GCN과 동일하고 손실 함수만 다르므로, 체크포인트 포맷도 동일해
export_scores.py의 score_rgcn()을 그대로 쓴다(SCORERS에 "drdm": score_rgcn).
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
from encoders.rgcn import RGCNLinkPredictor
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


def popularity_inverse_weights(drug_np, disease_np, alpha):
    """train positive 쌍마다 (drug 빈도 * disease 빈도)^(-alpha) 가중치,
    평균 1로 정규화. alpha=0이면 균등 가중치(원 R-GCN과 동일)."""
    drug_count = np.bincount(drug_np)
    disease_count = np.bincount(disease_np)
    w = (drug_count[drug_np].astype(float) ** -alpha) * (disease_count[disease_np].astype(float) ** -alpha)
    w = w / w.mean()
    return torch.tensor(w, dtype=torch.float32)


def dropout_edges(edge_index, edge_type, drop_rate, rng_seed):
    if drop_rate <= 0:
        return edge_index, edge_type
    g = torch.Generator(device="cpu").manual_seed(rng_seed)
    keep_mask = torch.rand(edge_index.size(1), generator=g) >= drop_rate
    return edge_index[:, keep_mask], edge_type[keep_mask]


def nt_xent_loss(z1, z2, node_idx, temperature):
    """같은 노드의 두 view 임베딩을 양성쌍으로 하는 batch 내 symmetric InfoNCE."""
    a = F.normalize(z1[node_idx], dim=-1)
    b = F.normalize(z2[node_idx], dim=-1)
    logits_ab = (a @ b.T) / temperature
    logits_ba = logits_ab.T
    labels = torch.arange(node_idx.size(0), device=z1.device)
    loss_ab = F.cross_entropy(logits_ab, labels)
    loss_ba = F.cross_entropy(logits_ba, labels)
    return (loss_ab + loss_ba) / 2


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

    train_drug_np = train_df["drug_index"].to_numpy()
    train_disease_np = train_df["disease_index"].to_numpy()
    pos_weight = popularity_inverse_weights(train_drug_np, train_disease_np, args.reweight_alpha).to(device)
    print(
        f"popularity-inverse reweighting: alpha={args.reweight_alpha} "
        f"(weight range [{pos_weight.min().item():.3f}, {pos_weight.max().item():.3f}])"
    )

    model = RGCNLinkPredictor(
        num_nodes=num_nodes,
        num_relations=num_relations,
        hidden_channels=args.hidden_channels,
        num_bases=args.num_bases,
        num_layers=args.num_layers,
    ).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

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

    contrast_node_pool = np.arange(num_nodes)

    tracker = BestCheckpointTracker()
    best_state = None

    loss_log = []
    print(f"training (DRDM-lite, strategy={args.strategy}) ...")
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

        pos_type = torch.full((train_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device)
        neg_type = torch.full((neg_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device)
        pos_score = model.decode(z, train_edge_index, pos_type)
        neg_score = model.decode(z, neg_edge_index, neg_type)

        pos_loss = F.binary_cross_entropy_with_logits(pos_score, torch.ones_like(pos_score), weight=pos_weight)
        neg_loss = F.binary_cross_entropy_with_logits(neg_score, torch.zeros_like(neg_score))
        bce_loss = (pos_loss + neg_loss) / 2

        edge_index_v1, edge_type_v1 = dropout_edges(
            mp_edge_index, mp_edge_type, args.contrast_drop_rate, rng_seed=args.seed * 10000 + 2 * epoch
        )
        edge_index_v2, edge_type_v2 = dropout_edges(
            mp_edge_index, mp_edge_type, args.contrast_drop_rate, rng_seed=args.seed * 10000 + 2 * epoch + 1
        )
        z1 = model.encode(edge_index_v1, edge_type_v1)
        z2 = model.encode(edge_index_v2, edge_type_v2)
        node_rng = np.random.default_rng(args.seed * 1000 + epoch)
        batch_nodes = torch.tensor(
            node_rng.choice(contrast_node_pool, size=args.contrast_batch_nodes, replace=False),
            dtype=torch.long, device=device,
        )
        contrast_loss = nt_xent_loss(z1, z2, batch_nodes, args.contrast_temperature)

        loss = bce_loss + args.contrast_weight * contrast_loss
        loss.backward()
        optimizer.step()
        loss_log.append(loss.item())

        if epoch % args.log_every == 0 or epoch == args.epochs:
            model.eval()
            with torch.no_grad():
                z = model.encode(mp_edge_index, mp_edge_type)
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
                f"  epoch {epoch:3d} | loss {loss.item():.4f} (bce {bce_loss.item():.4f}, "
                f"contrast {contrast_loss.item():.4f}) | val AUROC {val_auc:.4f} (n={n_val}) "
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
        loss_log_path = os.path.join(args.loss_log_dir, f"drdm_{args.strategy}_seed{args.seed}_loss.csv")
        with open(loss_log_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["model", "strategy", "seed", "epoch", "loss", "n_train_pairs", "neg_per_positive"])
            for epoch_i, loss_val in enumerate(loss_log, start=1):
                w.writerow(["drdm", args.strategy, args.seed, epoch_i, loss_val, len(train_disease_np), 1])
        print(f"loss log saved to {loss_log_path}")

    model.eval()
    with torch.no_grad():
        z = model.encode(mp_edge_index, mp_edge_type)
        val_auc, n_val, val_raw = evaluate_auc(
            model, z, "val", candidates, target_rel_id, device, seed=args.seed, queries=query_fn("val")
        )
        test_auc, n_test, test_raw = evaluate_auc(
            model, z, "test", candidates, target_rel_id, device, seed=args.seed + 1, queries=query_fn("test")
        )
    print(f"final: val AUROC={val_auc:.4f} (n={n_val}) | test AUROC={test_auc:.4f} (n={n_test})")

    os.makedirs(args.ckpt_dir, exist_ok=True)
    if fixed_negatives:
        ckpt_path = os.path.join(args.ckpt_dir, f"drdm_{args.strategy}_seed{args.seed}.pt")
    else:
        suffix = f"{args.split_mode}_seed{args.seed}"
        ckpt_path = os.path.join(args.ckpt_dir, f"drdm_official_N0_{suffix}.pt")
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
                "reweight_alpha": args.reweight_alpha,
                "contrast_weight": args.contrast_weight,
                "contrast_drop_rate": args.contrast_drop_rate,
                "contrast_temperature": args.contrast_temperature,
                "contrast_batch_nodes": args.contrast_batch_nodes,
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
    p.add_argument("--reweight_alpha", type=float, default=0.5, help="popularity-inverse 가중치 지수")
    p.add_argument("--contrast_weight", type=float, default=0.1, help="dual-view contrastive 보조 손실 가중치")
    p.add_argument("--contrast_drop_rate", type=float, default=0.15, help="contrastive view당 배경 KG edge dropout 비율")
    p.add_argument("--contrast_temperature", type=float, default=0.2)
    p.add_argument("--contrast_batch_nodes", type=int, default=4096)
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
