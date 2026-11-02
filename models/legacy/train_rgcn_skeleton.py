"""R-GCN 골격 end-to-end 동작 확인 스크립트.

약물/질병/유전자 서브그래프 위에서:
  1. kg.csv 로드 -> 서브그래프 추출 + 재인덱싱
  2. drug-disease indication/off-label use 엣지를 positive label로 추출
  3. 임시 무작위 분할 (train/val/test)  -- 예린 님 시간 분할로 교체 예정
  4. val/test 쌍을 message passing 그래프에서 제거 (데이터 누수 방지)
  5. R-GCN(encoder) + DistMult(decoder)를 랜덤 negative로 몇 epoch 학습
  6. val/test AUROC로 "끝까지 동작하는지"만 확인

전체 그래프 학습, 정식 negative sampler, 정식 Top-K 평가(Recall@K 등)는
교체 대상이며, 이 스크립트는 뼈대가 돌아가는지 보는 용도다.
"""

import argparse
import os
import time

import numpy as np
import torch
import torch.nn.functional as F
from sklearn.metrics import roc_auc_score

from data_loading import (
    build_relation_vocab,
    extract_drug_disease_positive_edges,
    load_primekg,
    node_ids_by_type,
    to_edge_tensors,
)
from models.rgcn import RGCNLinkPredictor
from negative_sampling import sample_random_negatives
from splits import mask_out_edges_from_graph, pairs_to_edge_index, random_split_pairs
from subgraph import build_small_subgraph, use_full_graph


def evaluate_auc(model, z, pos_edge_index, drug_ids, disease_ids, all_pos_pairs, target_rel_id, device, seed):
    n = pos_edge_index.size(1)
    neg_edge_index = sample_random_negatives(
        drug_ids, disease_ids, all_pos_pairs, num_neg=n, seed=seed
    ).to(device)

    query_edge_index = torch.cat([pos_edge_index, neg_edge_index], dim=1)
    query_edge_type = torch.full(
        (query_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device
    )
    scores = model.decode(z, query_edge_index, query_edge_type).sigmoid().cpu().numpy()
    labels = np.concatenate([np.ones(n), np.zeros(n)])
    return roc_auc_score(labels, scores)


def main(args):
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"device: {device}")

    print(f"loading {args.kg_path} ...")
    t0 = time.time()
    df = load_primekg(args.kg_path)
    print(f"  loaded {len(df):,} edges in {time.time() - t0:.1f}s")

    if args.full_graph:
        print("using full graph (no node-type filtering) ...")
        sub_df, old2new, new2old = use_full_graph(df)
        scope = "full"
    else:
        print("extracting drug/disease/gene-protein subgraph ...")
        sub_df, old2new, new2old = build_small_subgraph(df)
        scope = "subgraph"
    num_nodes = len(new2old)
    print(f"  graph scope={scope}: {len(sub_df):,} edges, {num_nodes:,} nodes")

    rel2id = build_relation_vocab(sub_df)
    num_relations_half = len(rel2id)
    edge_index, edge_type, num_relations = to_edge_tensors(sub_df, rel2id, add_inverse=True)
    print(f"  relations (fwd only): {num_relations_half}, with inverse: {num_relations}")

    pos_df = extract_drug_disease_positive_edges(sub_df)
    print(f"  drug-disease positive pairs (local ids): {len(pos_df):,}")
    if len(pos_df) < 50:
        raise RuntimeError(
            "drug-disease positive pair가 너무 적음 — relation 이름/타입 필터를 확인할 것"
        )

    splits = random_split_pairs(
        len(pos_df), val_frac=args.val_frac, test_frac=args.test_frac, seed=args.seed
    )
    train_edge_index = pairs_to_edge_index(pos_df, splits["train"])
    val_edge_index = pairs_to_edge_index(pos_df, splits["val"])
    test_edge_index = pairs_to_edge_index(pos_df, splits["test"])
    print(
        f"  train/val/test pairs: "
        f"{train_edge_index.size(1)}/{val_edge_index.size(1)}/{test_edge_index.size(1)}"
    )

    remove_pairs = torch.cat([val_edge_index, test_edge_index], dim=1)
    mp_edge_index, mp_edge_type = mask_out_edges_from_graph(
        edge_index, edge_type, remove_pairs, num_relations_half
    )
    print(
        f"  message passing edges after removing val/test: "
        f"{mp_edge_index.size(1):,} (was {edge_index.size(1):,})"
    )

    drug_ids = node_ids_by_type(sub_df, "drug")
    disease_ids = node_ids_by_type(sub_df, "disease")
    print(f"  drug nodes: {len(drug_ids):,}, disease nodes: {len(disease_ids):,}")

    all_pos_pairs = set(zip(pos_df["drug_index"].tolist(), pos_df["disease_index"].tolist()))
    target_rel_id = next(rel2id[r] for r in ("indication", "off-label use") if r in rel2id)

    mp_edge_index, mp_edge_type = mp_edge_index.to(device), mp_edge_type.to(device)
    train_edge_index = train_edge_index.to(device)
    val_edge_index = val_edge_index.to(device)
    test_edge_index = test_edge_index.to(device)

    model = RGCNLinkPredictor(
        num_nodes=num_nodes,
        num_relations=num_relations,
        hidden_channels=args.hidden_channels,
        num_bases=args.num_bases,
        num_layers=args.num_layers,
    ).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)

    print("training ...")
    for epoch in range(1, args.epochs + 1):
        model.train()
        optimizer.zero_grad()

        neg_edge_index = sample_random_negatives(
            drug_ids,
            disease_ids,
            all_pos_pairs,
            num_neg=train_edge_index.size(1),
            seed=args.seed * 1000 + epoch,
        ).to(device)

        z = model.encode(mp_edge_index, mp_edge_type)

        pos_type = torch.full(
            (train_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device
        )
        neg_type = torch.full(
            (neg_edge_index.size(1),), target_rel_id, dtype=torch.long, device=device
        )
        pos_score = model.decode(z, train_edge_index, pos_type)
        neg_score = model.decode(z, neg_edge_index, neg_type)

        scores = torch.cat([pos_score, neg_score])
        labels = torch.cat([torch.ones_like(pos_score), torch.zeros_like(neg_score)])
        loss = F.binary_cross_entropy_with_logits(scores, labels)
        loss.backward()
        optimizer.step()

        if epoch % args.log_every == 0 or epoch == args.epochs:
            model.eval()
            with torch.no_grad():
                z = model.encode(mp_edge_index, mp_edge_type)
                val_auc = evaluate_auc(
                    model, z, val_edge_index, drug_ids, disease_ids, all_pos_pairs,
                    target_rel_id, device, seed=args.seed,
                )
            print(f"  epoch {epoch:3d} | loss {loss.item():.4f} | val AUROC {val_auc:.4f}")

    model.eval()
    with torch.no_grad():
        z = model.encode(mp_edge_index, mp_edge_type)
        test_auc = evaluate_auc(
            model, z, test_edge_index, drug_ids, disease_ids, all_pos_pairs,
            target_rel_id, device, seed=args.seed + 1,
        )
    print(f"final test AUROC: {test_auc:.4f}")

    os.makedirs(args.ckpt_dir, exist_ok=True)
    ckpt_path = os.path.join(args.ckpt_dir, f"rgcn_{scope}_seed{args.seed}.pt")
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "config": {
                "num_nodes": num_nodes,
                "num_relations": num_relations,
                "hidden_channels": args.hidden_channels,
                "num_bases": args.num_bases,
                "num_layers": args.num_layers,
                "scope": scope,
                "seed": args.seed,
            },
            "rel2id": rel2id,
            "target_rel_id": target_rel_id,
            "node_embeddings": z.detach().cpu(),
            "drug_ids": drug_ids,
            "disease_ids": disease_ids,
            "split": {k: pos_df.iloc[v][["drug_index", "disease_index"]].to_numpy() for k, v in splits.items()},
            "val_auc": val_auc,
            "test_auc": test_auc,
        },
        ckpt_path,
    )
    print(f"checkpoint saved to {ckpt_path}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--kg_path", type=str, default="data/raw/kg.csv")
    p.add_argument("--hidden_channels", type=int, default=64)
    p.add_argument("--num_bases", type=int, default=30)
    p.add_argument("--num_layers", type=int, default=2)
    p.add_argument("--lr", type=float, default=1e-2)
    p.add_argument("--epochs", type=int, default=50)
    p.add_argument("--log_every", type=int, default=10)
    p.add_argument("--val_frac", type=float, default=0.1)
    p.add_argument("--test_frac", type=float, default=0.1)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--full_graph", action="store_true", help="서브그래프 대신 전체 PrimeKG 사용")
    p.add_argument("--ckpt_dir", type=str, default="../outputs/checkpoints")
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
