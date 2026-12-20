"""R-GCN — 공식 benchmark_v1.1 데이터, N0(동빈 님 공식 sampler 전) 임시 negative로 학습.

프로토콜 §6 N0 정의를 그대로 구현: 각 train positive (disease d, drug r)마다
disease는 고정하고 drug만 d의 unlabeled pool(candidates C2 - d의 train positive)
에서 균등 추출한다.

결정 7 기본값(primary)을 따른다: graph_train에는 drug-disease 엣지가 전혀 없고,
train positive도 메시지 패싱 그래프에 넣지 않는다 (README: "학습 중 graph에
넣을지는 Seok Hwan이 정한다" -> 이번 실행은 안 넣는 쪽으로 결정, 넣는 버전은
추후 민감도 분석으로 돌릴 수 있음).

이 스크립트의 결과는 **임시(temporary)**로 취급한다 — 동빈 님의 공식 N0~N3
sampler가 나오면 교체 대상.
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
    recompute_degree_random,
    train_positives_random,
)
from r7_permuted_split import build_permuted_split, train_positives_permuted
from r7b_permuted_kg import build_permuted_kg_graph
from val_selection import BestCheckpointTracker, macro_val_ndcg20


def kg_contrast_discriminator_loss(z_real, z_perm, node_idx, W):
    """R11: 실제 KG vs degree 보존 교란 disease-adjacent KG(R7b)를 구분하는 보조
    Deep Graph Infomax류 판별 손실. summary(실제 그래프에서의 대상 노드 임베딩
    평균)에 대해 실제 노드 임베딩은 양성, 같은 노드의 교란-그래프 임베딩은
    음성으로 분류하도록 학습한다 — 교란은 각 노드의 degree를 정확히 보존하므로,
    구분하려면 degree 통계가 아니라 실제 이웃 내용(어떤 유전자/표현형/인접
    질병인지)을 인코딩해야 한다."""
    h_real = z_real[node_idx]
    h_perm = z_perm[node_idx]
    summary = torch.sigmoid(h_real.mean(dim=0))
    pos_score = (h_real @ W) @ summary
    neg_score = (h_perm @ W) @ summary
    scores = torch.cat([pos_score, neg_score])
    labels = torch.cat([torch.ones_like(pos_score), torch.zeros_like(neg_score)])
    return F.binary_cross_entropy_with_logits(scores, labels)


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
    graph_df = (build_permuted_kg_graph(args.split_seed) if args.permute_disease_adjacent_kg
                else bm.graph("primary"))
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

    pos_weight = None
    drug_degree_table = None
    if args.popularity_reweight_alpha > 0:
        # R9: 역도수 재가중 — 약물 train degree^-alpha로 positive BCE 항을 가중해
        # 인기 약물에 대한 loss 기여를 줄이고 꼬리 약물 비중을 높인다(표준 IPS류
        # popularity debiasing). negative는 N0 정의상 이미 전체 후보에서 균등
        # 추출이라 그대로 둔다 — 단, N1/N3(popularity-matched hard negative)에서는
        # 이 가정이 깨지므로 --popularity_reweight_negatives로 negative도 같이
        # 역가중할 수 있다(R9c 보정, 2026-12-01).
        drug_degree = train_df["drug_index"].value_counts()
        deg = drug_degree.loc[train_df["drug_index"].to_numpy()].to_numpy().astype(np.float32)
        w = deg ** (-args.popularity_reweight_alpha)
        w = w / w.mean()
        pos_weight = torch.tensor(w, dtype=torch.float32, device=device)
        print(
            f"popularity reweighting: alpha={args.popularity_reweight_alpha}, "
            f"weight range=[{w.min():.3f}, {w.max():.3f}]"
        )
        if args.popularity_reweight_negatives:
            drug_degree_table = bm.load("drugs").set_index("drug_index")["train_degree"].to_dict()
            print("popularity reweighting: negatives도 동일 alpha로 역가중(N1/N3 비대칭 보정)")

    assert not (args.kg_contrast_weight > 0 and args.permute_disease_adjacent_kg), (
        "R11 contrastive(보조 신호로 교란 그래프 사용)와 R7b 전체 교란 학습"
        "(--permute_disease_adjacent_kg, 메인 그래프 자체를 교란)은 동시에 쓰지 않는다"
    )
    kg_contrast_perm_tensors = []
    kg_contrast_disease_idx = None
    kg_contrast_W = None
    if args.kg_contrast_weight > 0:
        for pseed in args.kg_contrast_perm_seeds:
            perm_df = build_permuted_kg_graph(pseed)
            pe_idx, pe_type = graph_to_tensors(perm_df, rel2id)
            kg_contrast_perm_tensors.append((pe_idx.to(device), pe_type.to(device)))
        disease_idx_np = nodes.loc[nodes.node_type == "disease", "node_index"].to_numpy()
        kg_contrast_disease_idx = torch.tensor(disease_idx_np, dtype=torch.long, device=device)
        kg_contrast_W = torch.nn.Parameter(torch.eye(args.hidden_channels, device=device) * 0.1)
        print(
            f"R11 KG-contrast: weight={args.kg_contrast_weight}, "
            f"교란 variant {len(kg_contrast_perm_tensors)}개(seeds={args.kg_contrast_perm_seeds}), "
            f"대상 질병 노드 {len(disease_idx_np):,}개"
        )

    model = RGCNLinkPredictor(
        num_nodes=num_nodes,
        num_relations=num_relations,
        hidden_channels=args.hidden_channels,
        num_bases=args.num_bases,
        num_layers=args.num_layers,
        ablate_graph=args.ablate_background_kg,
    ).to(device)
    optimizer_params = list(model.parameters()) + ([kg_contrast_W] if kg_contrast_W is not None else [])
    optimizer = torch.optim.Adam(optimizer_params, lr=args.lr)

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
    print(f"training (R-GCN, strategy={args.strategy}) ...")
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

        scores = torch.cat([pos_score, neg_score])
        labels = torch.cat([torch.ones_like(pos_score), torch.zeros_like(neg_score)])
        if pos_weight is not None:
            if drug_degree_table is not None:
                neg_deg = np.array(
                    [drug_degree_table.get(int(d), 1) for d in neg_drug_np], dtype=np.float32
                )
                nw = neg_deg ** (-args.popularity_reweight_alpha)
                nw = nw / nw.mean()
                neg_w = torch.tensor(nw, dtype=torch.float32, device=device)
            else:
                neg_w = torch.ones_like(neg_score)
            weights = torch.cat([pos_weight, neg_w])
            loss = F.binary_cross_entropy_with_logits(scores, labels, weight=weights)
        else:
            loss = F.binary_cross_entropy_with_logits(scores, labels)

        contrast_loss_val = None
        if args.kg_contrast_weight > 0:
            perm_rng = np.random.default_rng(args.seed * 1000 + epoch + 999_000)
            perm_idx = int(perm_rng.integers(len(kg_contrast_perm_tensors)))
            pe_idx, pe_type = kg_contrast_perm_tensors[perm_idx]
            z_perm = model.encode(pe_idx, pe_type)
            contrast_loss = kg_contrast_discriminator_loss(z, z_perm, kg_contrast_disease_idx, kg_contrast_W)
            loss = loss + args.kg_contrast_weight * contrast_loss
            contrast_loss_val = contrast_loss.item()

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
            contrast_str = f" | kg_contrast {contrast_loss_val:.4f}" if contrast_loss_val is not None else ""
            print(
                f"  epoch {epoch:3d} | loss {loss.item():.4f} | val AUROC {val_auc:.4f} (n={n_val}) "
                f"| val NDCG@20 {ndcg_str}{contrast_str}{' *best*' if is_best else ''}"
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
        loss_log_path = os.path.join(args.loss_log_dir, f"rgcn_{args.strategy}_seed{args.seed}_loss.csv")
        with open(loss_log_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["model", "strategy", "seed", "epoch", "loss", "n_train_pairs", "neg_per_positive"])
            for epoch_i, loss_val in enumerate(loss_log, start=1):
                w.writerow(["rgcn", args.strategy, args.seed, epoch_i, loss_val, len(train_disease_np), 1])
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
    reweight_tag = (
        f"_popreweight{args.popularity_reweight_alpha:g}" if args.popularity_reweight_alpha > 0 else ""
    )
    negreweight_tag = (
        "_negreweight" if (args.popularity_reweight_alpha > 0 and args.popularity_reweight_negatives) else ""
    )
    ablate_tag = "_noKG" if args.ablate_background_kg else ""
    kgperm_tag = "_permKGdisadj" if args.permute_disease_adjacent_kg else ""
    kgcontrast_tag = f"_kgcontrast{args.kg_contrast_weight:g}" if args.kg_contrast_weight > 0 else ""
    if fixed_negatives:
        ckpt_path = os.path.join(
            args.ckpt_dir,
            f"rgcn_{args.strategy}_seed{args.seed}{reweight_tag}{negreweight_tag}{ablate_tag}{kgperm_tag}"
            f"{kgcontrast_tag}.pt",
        )
    else:
        suffix = f"{args.split_mode}_seed{args.seed}"
        ckpt_path = os.path.join(
            args.ckpt_dir,
            f"rgcn_official_N0_{suffix}{reweight_tag}{negreweight_tag}{ablate_tag}{kgperm_tag}{kgcontrast_tag}.pt",
        )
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
            "popularity_reweight_negatives": args.popularity_reweight_negatives,
            "ablate_background_kg": args.ablate_background_kg,
            "permute_disease_adjacent_kg": args.permute_disease_adjacent_kg,
            "kg_contrast_weight": args.kg_contrast_weight,
            "kg_contrast_perm_seeds": args.kg_contrast_perm_seeds if args.kg_contrast_weight > 0 else None,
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
    p.add_argument("--epochs", type=int, default=100)  # 11/11: LightGCN/BPR-MF와 동일 예산으로 통일(기존 30은 loss 미수렴 상태에서 컷)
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
    p.add_argument(
        "--popularity_reweight_negatives", action="store_true",
        help="R9c 보정: negative(특히 N1/N3 popularity-matched hard negative)도 "
        "동일 alpha로 역가중. 끄면(기본값) 기존 R9 동작과 동일(negative는 그대로 1.0).",
    )
    p.add_argument(
        "--ablate_background_kg", action="store_true",
        help="R8: 배경 KG ablation. 켜면 RGCNConv(메시지 패싱)를 전혀 돌리지 않고 "
        "학습된 노드 임베딩을 그대로 디코더에 넘긴다(그래프 유무만 바꾸는 비교군).",
    )
    p.add_argument(
        "--permute_disease_adjacent_kg", action="store_true",
        help="R7b: 배경 KG 중 질병-인접 relation(disease_protein/disease_phenotype_*/"
        "disease_disease/exposure_disease)만 degree 보존한 채 섞는다(--split_seed로 "
        "선택, generate_permuted_kg_split.py로 미리 생성 필요). drug-disease 라벨과 "
        "메시지 패싱 자체는 그대로 둔다 — R7(라벨 섞기)·R8(그래프 제거)과 상보적인 축.",
    )
    p.add_argument(
        "--kg_contrast_weight", type=float, default=0.0,
        help="R11: 실제 KG vs degree 보존 교란 disease-adjacent KG(R7b)를 구분하는 "
        "보조 DGI류 discriminator loss 가중치(0=off, 기본값). 질병 노드 임베딩이 "
        "degree 통계가 아니라 실제 관계 내용을 인코딩하도록 유도한다.",
    )
    p.add_argument(
        "--kg_contrast_perm_seeds", type=int, nargs="+", default=[100, 101, 102],
        help="R11 contrastive 보조신호용 교란 variant seed들(generate_permuted_kg_split.py로 "
        "미리 생성 필요, R7b 감사용 seed 0~2와 겹치지 않게 분리된 대역을 쓴다).",
    )
    p.add_argument("--loss_log_dir", type=str, default="/data/user_home/ysk6491/DS535/outputs/r5_logs")
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
