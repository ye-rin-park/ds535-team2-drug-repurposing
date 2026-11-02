"""Binary relevance metrics; ranks are one-based and positives are in-candidate."""

from __future__ import annotations

import math
from numbers import Integral


def validate_ks(ks) -> tuple[int, ...]:
    ks = tuple(ks)
    if not ks or any(isinstance(k, bool) or not isinstance(k, Integral) or k < 1 for k in ks):
        raise ValueError("K values must be positive integers")
    return tuple(sorted(set(int(k) for k in ks)))


def ranking_metrics(positive_ranks, n_candidates: int, ks=(10, 20, 50), *, n_positives=None) -> dict:
    ks = validate_ks(ks)
    if isinstance(n_candidates, bool) or not isinstance(n_candidates, Integral) or n_candidates < 0:
        raise ValueError("n_candidates must be a nonnegative integer")
    ranks = list(positive_ranks)
    if any(isinstance(r, bool) or not isinstance(r, Integral) or r < 1 or r > n_candidates for r in ranks):
        raise ValueError("positive ranks must be integers within 1..n_candidates")
    if len(set(ranks)) != len(ranks):
        raise ValueError("positive ranks must be unique")
    n_positives = len(ranks) if n_positives is None else n_positives
    if (isinstance(n_positives, bool) or not isinstance(n_positives, Integral)
            or n_positives < len(ranks)):
        raise ValueError("n_positives must be an integer at least the number of ranked positives")
    result = {}
    for k in ks:
        cutoff = min(k, n_candidates)
        hits = [r for r in ranks if r <= cutoff]
        ideal = math.fsum(1 / math.log2(r + 1) for r in range(1, min(cutoff, n_positives) + 1))
        result[f"recall@{k}"] = len(hits) / n_positives if n_positives else None
        result[f"ndcg@{k}"] = (math.fsum(1 / math.log2(r + 1) for r in hits) / ideal
                               if ideal else (0.0 if n_positives else None))
    result["mrr"] = 1 / min(ranks) if ranks else (0.0 if n_positives else None)
    return result
