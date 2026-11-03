"""Validation macro NDCG@20 기준 checkpoint 선택 (evaluation_protocol_20261101.md §2).

"향후 공통 모델/checkpoint 선택 기준은 validation macro NDCG@20 최대화로 고정한다.
동일한 validation 값이면 더 이른 epoch/checkpoint를 선택하고 실제 선택 기준·epoch를
기록한다. test 결과로 모델이나 평가 규칙을 고르지 않는다."

여기 구현은 학습 중 어느 epoch을 저장할지 고르기 위한 내부 proxy이며, evaluation/
패키지가 최종 공식 수치를 다시 계산한다(동점 처리 등 세부 규칙이 완전히 같지는
않음 — 여긴 K가 항상 후보 수보다 훨씬 작다고 가정해 effective-K truncation은
생략). queries는 호출 측에서 넘긴다 — temporal이면 official_data.bm.eval_queries,
random_matched면 r4_matched_split.eval_queries_random (형식은 둘 다 동일:
{disease_index: (positives, known_to_filter)}).
"""

import numpy as np


def _ndcg_at_k(ranks, k, n_positives):
    if n_positives == 0:
        return None
    ideal_len = min(k, n_positives)
    ideal = sum(1.0 / np.log2(r + 1) for r in range(1, ideal_len + 1))
    if ideal == 0:
        return 0.0
    dcg = sum(1.0 / np.log2(r + 1) for r in ranks if r <= k)
    return dcg / ideal


def macro_val_ndcg20(score_fn, candidates, queries, k=20):
    """score_fn(drug_idx_arr, disease_idx_arr) -> np.ndarray [len(drug_idx_arr), len(disease_idx_arr)].
    queries: {disease_index: (positives: set[int], known_to_filter: set[int])} (validation = train positive만 filter).

    candidates는 오름차순으로 정렬해 두고 stable sort로 순위를 매긴다 — 동점 처리
    (score 내림차순 -> drug_index 숫자 오름차순)가 확정 프로토콜 §1과 같아진다.
    """
    candidates = np.sort(np.asarray(candidates))
    disease_idx = np.array(sorted(queries.keys()))
    if len(disease_idx) == 0:
        return None
    scores = np.asarray(score_fn(candidates, disease_idx))

    macro = []
    for j, disease in enumerate(disease_idx):
        positives, known = queries[int(disease)]
        if not positives:
            continue
        mask = ~np.isin(candidates, list(known)) if known else np.ones(len(candidates), dtype=bool)
        eligible = candidates[mask]
        col = scores[mask, j]
        order = np.argsort(-col, kind="stable")
        rank_of = {int(d): r + 1 for r, d in enumerate(eligible[order])}
        ranks = sorted(rank_of[d] for d in positives if d in rank_of)
        ndcg = _ndcg_at_k(ranks, k, len(positives))
        if ndcg is not None:
            macro.append(ndcg)
    return float(np.mean(macro)) if macro else None


class BestCheckpointTracker:
    """동일 val NDCG@20이면 더 이른 epoch을 유지한다 (프로토콜 §2 동점 규칙)."""

    def __init__(self):
        self.best_value = None
        self.best_epoch = None
        self.history = []

    def update(self, epoch, value):
        self.history.append((epoch, value))
        if value is None:
            return False
        if self.best_value is None or value > self.best_value:
            self.best_value = value
            self.best_epoch = epoch
            return True
        return False
