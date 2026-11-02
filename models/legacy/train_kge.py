"""KGE baseline (PyKEEN) — project md 6.1/6.6절.

train_rgcn_skeleton.py와 동일한 random_split_pairs(seed)로 분할해서
R-GCN·Popularity/Degree-product와 직접 비교 가능하게 만든다.

PyKEEN의 pipeline()이 자동으로 돌리는 내장 평가(filtered ranking)는 매 test
triple마다 전체 엔티티(~13만 개)와 점수를 비교해야 해서 전체 그래프
규모에서는 비현실적으로 느리다 (6.6절 "PyKEEN 내장 평가 대신 점수만 추출"
지침과 동일한 이유). 그래서 pipeline() 대신 저수준 API(SLCWATrainingLoop)로
학습만 하고, 평가는 R-GCN과 동일한 AUROC 방식으로 직접 계산한다.
"""

import argparse
import time

import numpy as np
import torch
from pykeen.models import model_resolver
from pykeen.triples import TriplesFactory
from pykeen.training import SLCWATrainingLoop
from sklearn.metrics import roc_auc_score

from data_loading import extract_drug_disease_positive_edges, load_primekg, node_ids_by_type
from negative_sampling import sample_random_negatives
from splits import random_split_pairs
from subgraph import build_small_subgraph, use_full_graph

TARGET_RELATION = "indication_or_offlabel"
ORIGINAL_DD_RELATIONS = {"indication", "off-label use"}


def build_training_triples(sub_df, train_df):
    """원본 indication/off-label 행(방향이 뒤섞여 있고 val/test도 포함)은 빼고,
    train split만 정규화된 방향(drug->disease)으로 canonical relation 하나로
    다시 넣는다. 나머지 relation(단백질, 경로 등)은 원본 그대로 background로 사용."""
    background = sub_df[~sub_df["relation"].astype(str).isin(ORIGINAL_DD_RELATIONS)]
    bg_triples = background[["x_index", "relation", "y_index"]].astype(str).to_numpy()

    train_triples = np.stack(
        [
            train_df["drug_index"].astype(str).to_numpy(),
            np.full(len(train_df), TARGET_RELATION),
            train_df["disease_index"].astype(str).to_numpy(),
        ],
        axis=1,
    )
    return np.concatenate([bg_triples, train_triples], axis=0)


def build_full_entity_to_id(num_nodes):
    """training triples에 한 번도 안 나오는 노드(= 다른 연결이 전혀 없는데
    drug-disease 엣지가 val/test로 빠진 고립 노드)도 PyKEEN entity 공간에
    미리 등록해둔다. 안 그러면 평가 시 KeyError가 나고, 이런 노드는 cold-start
    취급으로 임베딩이 학습되지 않은 채(사실상 무작위) 평가되는 게 맞는 동작이다.

    sub_df/pos_df의 x_index/y_index는 (subgraph든 full graph든) 이미 0..num_nodes-1
    로컬 연속 인덱스이므로, 그대로 문자열화한 것을 PyKEEN entity id로 쓴다."""
    return {str(i): i for i in range(num_nodes)}


def evaluate_auc(model, factory, pos_df_split, drug_ids, disease_ids, all_pos_pairs, seed):
    n = len(pos_df_split)
    neg_edge_index = sample_random_negatives(drug_ids, disease_ids, all_pos_pairs, num_neg=n, seed=seed)
    rel_id = factory.relation_to_id[TARGET_RELATION]

    def to_hrt(drug_idx_list, disease_idx_list):
        h = [factory.entity_to_id[str(int(d))] for d in drug_idx_list]
        t = [factory.entity_to_id[str(int(s))] for s in disease_idx_list]
        r = [rel_id] * len(h)
        return list(zip(h, r, t))

    pos_hrt = to_hrt(pos_df_split["drug_index"].tolist(), pos_df_split["disease_index"].tolist())
    neg_hrt = to_hrt(neg_edge_index[0].tolist(), neg_edge_index[1].tolist())
    hrt = torch.tensor(pos_hrt + neg_hrt, dtype=torch.long)

    model.eval()
    with torch.no_grad():
        scores = model.score_hrt(hrt).squeeze(-1).cpu().numpy()
    labels = np.concatenate([np.ones(n), np.zeros(n)])
    return roc_auc_score(labels, scores)


def main(args):
    torch.manual_seed(args.seed)
    print(f"loading {args.kg_path} ...")
    t0 = time.time()
    df = load_primekg(args.kg_path)
    print(f"  loaded {len(df):,} edges in {time.time() - t0:.1f}s")

    if args.full_graph:
        print("using full graph ...")
        sub_df, _, new2old = use_full_graph(df)
    else:
        print("extracting drug/disease/gene-protein subgraph ...")
        sub_df, _, new2old = build_small_subgraph(df)
    print(f"  graph: {len(sub_df):,} edges, {len(new2old):,} nodes")

    pos_df = extract_drug_disease_positive_edges(sub_df)
    print(f"  drug-disease positive pairs: {len(pos_df):,}")

    # train_rgcn_skeleton.py / eval_baselines.py와 동일한 호출 -> 동일 분할
    splits = random_split_pairs(
        len(pos_df), val_frac=args.val_frac, test_frac=args.test_frac, seed=args.seed
    )
    train_df = pos_df.iloc[splits["train"]]
    val_df = pos_df.iloc[splits["val"]]
    test_df = pos_df.iloc[splits["test"]]
    print(f"  train/val/test pairs: {len(train_df)}/{len(val_df)}/{len(test_df)}")

    drug_ids = node_ids_by_type(sub_df, "drug")
    disease_ids = node_ids_by_type(sub_df, "disease")
    all_pos_pairs = set(zip(pos_df["drug_index"].tolist(), pos_df["disease_index"].tolist()))

    print("building training triples (val/test drug-disease pairs excluded) ...")
    triples_array = build_training_triples(sub_df, train_df)
    num_nodes = len(new2old)
    entity_to_id = build_full_entity_to_id(num_nodes)
    factory = TriplesFactory.from_labeled_triples(triples_array, entity_to_id=entity_to_id)
    print(f"  triples: {factory.num_triples:,}, entities: {factory.num_entities:,} (graph has {num_nodes:,}), relations: {factory.num_relations}")

    model_cls = model_resolver.lookup(args.model)
    model = model_cls(triples_factory=factory, embedding_dim=args.embedding_dim, random_seed=args.seed)

    loop = SLCWATrainingLoop(model=model, triples_factory=factory, optimizer="adam")
    print(f"training {args.model} ...")
    t0 = time.time()
    losses = loop.train(
        triples_factory=factory,
        num_epochs=args.epochs,
        batch_size=args.batch_size,
        use_tqdm=False,
    )
    print(f"  trained in {time.time() - t0:.1f}s, final loss={losses[-1]:.4f}")

    val_auc = evaluate_auc(model, factory, val_df, drug_ids, disease_ids, all_pos_pairs, seed=args.seed)
    test_auc = evaluate_auc(model, factory, test_df, drug_ids, disease_ids, all_pos_pairs, seed=args.seed + 1)
    print(f"{args.model}: val AUROC={val_auc:.4f}, test AUROC={test_auc:.4f}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--kg_path", type=str, default="../data/raw/kg.csv")
    p.add_argument("--full_graph", action="store_true")
    p.add_argument("--model", type=str, default="TransE", help="TransE/DistMult/ComplEx/RotatE 등")
    p.add_argument("--embedding_dim", type=int, default=64)
    p.add_argument("--epochs", type=int, default=5)
    p.add_argument("--batch_size", type=int, default=1024)
    p.add_argument("--val_frac", type=float, default=0.1)
    p.add_argument("--test_frac", type=float, default=0.1)
    p.add_argument("--seed", type=int, default=0)
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
