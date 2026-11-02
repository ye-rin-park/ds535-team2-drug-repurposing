"""Train-only recommendation baselines. No evaluator/split reader dependency."""

from __future__ import annotations

import hashlib
import json
from numbers import Integral

import pandas as pd

from .schema import candidates_table, train_table


def popularity_scores(train_pairs: pd.DataFrame, candidates: pd.DataFrame,
                      candidate_version: str) -> pd.DataFrame:
    """Number of distinct train-positive diseases per drug; unseen drugs score 0."""
    train = train_table(train_pairs)
    result = candidates_table(candidates, candidate_version)
    degree = train.groupby("drug_id")["disease_id"].nunique()
    result["score"] = result["drug_id"].map(degree).fillna(0).astype(float)
    return result


def random_scores(candidates: pd.DataFrame, seed: int,
                  candidate_version: str) -> pd.DataFrame:
    """Stable pseudorandom score per (seed, disease, drug), independent of row order."""
    if isinstance(seed, bool) or not isinstance(seed, Integral) or seed < 0:
        raise ValueError("seed must be a nonnegative integer")
    result = candidates_table(candidates, candidate_version)

    def score(disease, drug):
        key = json.dumps([int(seed), disease, drug], ensure_ascii=True, separators=(",", ":"))
        bits = int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big") >> 11
        return bits / (1 << 53)

    result["score"] = [score(d, r) for d, r in result[["disease_id", "drug_id"]].itertuples(index=False, name=None)]
    return result
