"""KGE (PyKEEN) — 공식 benchmark_v1.1 데이터, N0(임시) negative로 학습.

legacy/train_kge.py와 동일한 저수준 PyKEEN API(SLCWATrainingLoop) 사용 — 내장 평가는
전체 그래프 규모에서 비현실적으로 느려서 제외하고 점수만 직접 추출한다.

결과는 R-GCN과 마찬가지로 **임시(temporary)** — 동빈 님 공식 N0~N3 sampler로
교체 대상.

R5(N0~N3 고정 negative) 통합: R-GCN/BPR-MF/LightGCN과 달리 이 스크립트는 학습
negative를 `negative_sampling.py`가 아니라 PyKEEN `SLCWATrainingLoop`의 내장
negative sampler에 전부 위임한다(배경 KG 포함 전체 triple을 대상으로 head/tail을
무작위 corrupt). 그래서 동빈 님 고정 negative set을 쓰려면 PyKEEN의
`NegativeSampler`를 상속해 **target relation(drug-disease) triple만 골라
고정 negative로 덮어쓰고, 나머지(배경 KG) triple은 기존 PyKEEN 기본 동작을
그대로 쓰는** `FixedTargetNegativeSampler`가 필요하다 — 아래 정의.
"""

import argparse
import csv
import os
import sys
import time

import numpy as np
import torch
from pykeen.models import model_resolver
from pykeen.sampling import BasicNegativeSampler, NegativeSampler
from pykeen.triples import TriplesFactory
from pykeen.training import SLCWATrainingLoop
from pykeen.training.callbacks import TrainingCallback
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from negative_sampling import known_positive_sets, load_fixed_negatives_aligned, sample_n0_negatives
from official_data import DATA_VERSION, TARGET_RELATION, bm
from r4_matched_split import build_random_split, eval_queries_random, train_positives_random
from r7_permuted_split import build_permuted_split, train_positives_permuted
from val_selection import BestCheckpointTracker, macro_val_ndcg20


class ValNDCGCheckpointCallback(TrainingCallback):
    """매 epoch 끝에 val macro NDCG@20을 계산해 최고 epoch의 state_dict를 보관한다
    (evaluation_protocol_20261101.md §2). PyKEEN 내장 평가(전체 entity 대상)가
    아니라 C2 후보(~2,852개)로만 제한해서 비용을 억제한다."""

    def __init__(self, candidates, val_queries, factory, target_rel_id, tracker):
        super().__init__()
        self.candidates = np.sort(np.asarray(candidates))
        self.val_queries = val_queries
        self.factory = factory
        self.target_rel_id = target_rel_id
        self.tracker = tracker
        self.best_state = None

    def score_fn(self, drug_idx_arr, disease_idx_arr):
        h_ids = np.array([self.factory.entity_to_id[str(int(d))] for d in drug_idx_arr])
        t_ids = np.array([self.factory.entity_to_id[str(int(s))] for s in disease_idx_arr])
        n_d, n_s = len(h_ids), len(t_ids)
        h_grid = np.repeat(h_ids, n_s)
        t_grid = np.tile(t_ids, n_d)
        r_grid = np.full(n_d * n_s, self.target_rel_id)
        hrt = torch.tensor(np.stack([h_grid, r_grid, t_grid], axis=1), dtype=torch.long)
        self.model.eval()
        with torch.no_grad():
            scores = self.model.score_hrt(hrt).squeeze(-1).cpu().numpy()
        return scores.reshape(n_d, n_s)

    def post_epoch(self, epoch, epoch_loss, **kwargs):
        val_ndcg20 = macro_val_ndcg20(self.score_fn, self.candidates, self.val_queries, k=20)
        is_best = self.tracker.update(epoch, val_ndcg20)
        if is_best:
            self.best_state = {k: v.detach().clone() for k, v in self.model.state_dict().items()}
        ndcg_str = f"{val_ndcg20:.4f}" if val_ndcg20 is not None else "n/a"
        print(
            f"  epoch {epoch:3d} | loss {epoch_loss:.4f} "
            f"| val NDCG@20 {ndcg_str}{' *best*' if is_best else ''}"
        )


class FixedTargetNegativeSampler(NegativeSampler):
    """target relation triple(drug, TARGET_RELATION, disease)만 동빈 님 고정
    negative(disease 고정, drug만 교체)로 덮어쓰고 나머지 triple(배경 KG)은
    PyKEEN 기본 `BasicNegativeSampler`(head/tail 무작위 corrupt) 그대로 둔다.

    매 epoch 전체 triple(~800만)을 순회하지만 target relation만 골라 파이썬
    루프를 도므로(epoch당 train positive 수 = 27,798회) R-GCN의 기존 동적 N0
    샘플링과 비용이 비슷하다 — 전체 triple을 다 도는 게 아님.
    """

    def __init__(self, *, mapped_triples, target_rel_id, pos_to_neg_drug, **kwargs):
        super().__init__(mapped_triples=mapped_triples, **kwargs)
        self.target_rel_id = target_rel_id
        self.pos_to_neg_drug = pos_to_neg_drug
        self._fallback = BasicNegativeSampler(
            mapped_triples=mapped_triples,
            num_entities=self.num_entities,
            num_relations=self.num_relations,
            num_negs_per_pos=self.num_negs_per_pos,
        )

    def corrupt_batch(self, positive_batch):
        negative_batch = self._fallback.corrupt_batch(positive_batch)
        flat_pos = positive_batch.view(-1, 3)
        flat_neg = negative_batch.view(-1, negative_batch.shape[-2], 3)

        target_idx = (flat_pos[:, 1] == self.target_rel_id).nonzero(as_tuple=True)[0]
        for i in target_idx.tolist():
            h, t = int(flat_pos[i, 0]), int(flat_pos[i, 2])
            neg_drug = self.pos_to_neg_drug.get((h, t))
            if neg_drug is not None:
                flat_neg[i, 0, 0] = neg_drug  # head(drug) = 고정 negative
                flat_neg[i, 0, 2] = t  # tail(disease) = 원래 positive와 동일(고정) 유지

        return negative_batch


def build_training_triples(graph_df, train_df):
    bg = graph_df[["x_index", "relation", "y_index"]].astype(str).to_numpy()
    train_triples = np.stack(
        [
            train_df["drug_index"].astype(str).to_numpy(),
            np.full(len(train_df), TARGET_RELATION),
            train_df["disease_index"].astype(str).to_numpy(),
        ],
        axis=1,
    )
    return np.concatenate([bg, train_triples], axis=0)


def build_full_entity_to_id(num_nodes):
    return {str(i): i for i in range(num_nodes)}


def evaluate_auc(model, factory, split, candidates, seed, queries=None):
    from negative_sampling import eval_pairs_with_n0_negatives

    pos_edge_index, neg_edge_index = eval_pairs_with_n0_negatives(split, candidates, seed, queries=queries)
    rel_id = factory.relation_to_id[TARGET_RELATION]

    def to_hrt(edge_index):
        h = [factory.entity_to_id[str(int(x))] for x in edge_index[0].tolist()]
        t = [factory.entity_to_id[str(int(x))] for x in edge_index[1].tolist()]
        r = [rel_id] * len(h)
        return list(zip(h, r, t))

    hrt = torch.tensor(to_hrt(pos_edge_index) + to_hrt(neg_edge_index), dtype=torch.long)
    model.eval()
    with torch.no_grad():
        scores = model.score_hrt(hrt).squeeze(-1).cpu().numpy()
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
    t0 = time.time()
    bm.verify()
    graph_df = bm.graph("primary")
    nodes = bm.load("nodes")
    num_nodes = len(nodes)
    print(f"graph_train: {len(graph_df):,} edges, num_nodes={num_nodes:,} (loaded in {time.time()-t0:.1f}s)")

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
    print(
        f"train positives: {len(train_df):,} | candidates (C2): {len(candidates):,} | "
        f"split_mode={args.split_mode}"
    )

    triples_array = build_training_triples(graph_df, train_df)
    entity_to_id = build_full_entity_to_id(num_nodes)
    factory = TriplesFactory.from_labeled_triples(triples_array, entity_to_id=entity_to_id)
    print(f"triples: {factory.num_triples:,}, entities: {factory.num_entities:,}, relations: {factory.num_relations}")

    target_rel_id = factory.relation_to_id[TARGET_RELATION]
    fixed_negatives = args.negatives_path is not None
    if fixed_negatives:
        drug_pos_np, disease_pos_np, neg_drug_np = load_fixed_negatives_aligned(
            train_df, args.negatives_path, args.strategy
        )
        pos_to_neg_drug = {
            (int(d), int(s)): int(n) for d, s, n in zip(drug_pos_np, disease_pos_np, neg_drug_np)
        }
        negative_sampler = FixedTargetNegativeSampler(
            mapped_triples=factory.mapped_triples,
            num_entities=factory.num_entities,
            num_relations=factory.num_relations,
            target_rel_id=target_rel_id,
            pos_to_neg_drug=pos_to_neg_drug,
        )
        print(f"fixed negatives: strategy={args.strategy} ({args.negatives_path})")
    else:
        negative_sampler = None

    model_cls = model_resolver.lookup(args.model)
    model = model_cls(triples_factory=factory, embedding_dim=args.embedding_dim, random_seed=args.seed)
    loop = SLCWATrainingLoop(
        model=model, triples_factory=factory, optimizer="adam", negative_sampler=negative_sampler
    )

    val_queries = (
        bm.eval_queries("val") if args.split_mode in ("temporal", "permuted_audit") else query_fn("val")
    )
    tracker = BestCheckpointTracker()
    ndcg_callback = ValNDCGCheckpointCallback(candidates, val_queries, factory, target_rel_id, tracker)

    print(f"training {args.model} (strategy={args.strategy}) ...")
    t0 = time.time()
    losses = loop.train(
        triples_factory=factory, num_epochs=args.epochs, batch_size=args.batch_size, use_tqdm=False,
        callbacks=ndcg_callback,
    )
    print(f"trained in {time.time()-t0:.1f}s, final loss={losses[-1]:.4f}")

    if ndcg_callback.best_state is not None:
        model.load_state_dict(ndcg_callback.best_state)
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
        loss_log_path = os.path.join(
            args.loss_log_dir, f"{args.model.lower()}_{args.strategy}_seed{args.seed}_loss.csv"
        )
        with open(loss_log_path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["model", "strategy", "seed", "epoch", "loss", "n_train_pairs", "neg_per_positive"])
            for epoch_i, loss_val in enumerate(losses, start=1):
                w.writerow([args.model.lower(), args.strategy, args.seed, epoch_i, loss_val, len(train_df), 1])
        print(f"loss log saved to {loss_log_path}")

    val_auc, n_val, val_raw = evaluate_auc(
        model, factory, "val", candidates, seed=args.seed, queries=query_fn("val")
    )
    test_auc, n_test, test_raw = evaluate_auc(
        model, factory, "test", candidates, seed=args.seed + 1, queries=query_fn("test")
    )
    print(f"{args.model}: val AUROC={val_auc:.4f} (n={n_val}) | test AUROC={test_auc:.4f} (n={n_test})")

    os.makedirs(args.ckpt_dir, exist_ok=True)
    if fixed_negatives:
        ckpt_path = os.path.join(args.ckpt_dir, f"{args.model.lower()}_{args.strategy}_seed{args.seed}.pt")
    else:
        suffix = f"{args.split_mode}_seed{args.seed}"
        ckpt_path = os.path.join(args.ckpt_dir, f"{args.model.lower()}_official_N0_{suffix}.pt")
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "config": {
                "model": args.model,
                "num_entities": factory.num_entities,
                "num_relations": factory.num_relations,
                "embedding_dim": args.embedding_dim,
                "seed": args.seed,
            },
            "entity_to_id": entity_to_id,
            "relation_to_id": dict(factory.relation_to_id),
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
    p.add_argument("--model", type=str, default="TransE")
    p.add_argument("--embedding_dim", type=int, default=64)
    p.add_argument("--epochs", type=int, default=5)
    p.add_argument("--batch_size", type=int, default=2048)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--ckpt_dir", type=str, default="/data/user_home/ysk6491/DS535/outputs/checkpoints")
    p.add_argument(
        "--split_mode", type=str, default="temporal",
        choices=["temporal", "random_matched", "permuted_audit"],
    )
    p.add_argument("--split_seed", type=int, default=0)
    p.add_argument(
        "--negatives_path", type=str, default=None,
        help="동빈 님 고정 negative set parquet 경로 (R5). 주면 target relation triple만 고정 negative로 덮어씀",
    )
    p.add_argument("--strategy", type=str, default="N0", choices=["N0", "N1", "N2", "N3"])
    p.add_argument("--loss_log_dir", type=str, default="/data/user_home/ysk6491/DS535/outputs/r5_logs")
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
