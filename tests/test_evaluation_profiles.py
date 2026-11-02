"""Freeze the primary rules and retain explicit historical-profile regression tests."""

import math

import pandas as pd
import pytest

from evaluation.metrics import ranking_metrics
from evaluation.ranking import evaluate
from evaluation.schema import PAIR


def test_protocol_profiles_cover_outside_positives_numeric_ties_and_query_exclusion():
    candidates = pd.DataFrame([(d, r) for d in ("100", "200", "300") for r in ("2", "10")], columns=PAIR)
    splits = pd.DataFrame([("100", "10", "test"), ("100", "99", "test"), ("200", "99", "test")],
                          columns=PAIR + ["split"])
    scores = candidates.assign(score=1)
    draft = evaluate(scores, candidates, splits, split="test", candidate_version="fixture", ks=[1, 2], protocol_profile="chanhyeok-draft")
    rc = evaluate(scores, candidates, splits, split="test", candidate_version="fixture", ks=[1, 2], protocol_profile="v1.1-rc")
    assert draft.summary["macro"]["all"]["n_diseases"] == 1
    assert draft.summary["macro"]["all"]["recall@1"] == 1
    assert rc.summary["macro"]["all"]["n_diseases"] == 2
    assert rc.summary["macro"]["all"]["recall@1"] == 0
    assert rc.summary["macro"]["all"]["recall@2"] == .25
    assert rc.summary["macro"]["all"]["mrr"] == .25
    expected_ndcg = (1 / math.log2(3)) / (1 + 1 / math.log2(3)) / 2
    assert rc.summary["macro"]["all"]["ndcg@2"] == pytest.approx(expected_ndcg)
    assert rc.summary["coverage"]["disease_coverage"] == .5
    assert rc.summary["coverage"]["n_no_candidate_positive_diseases"] == 1
    assert rc.summary["rules"] != draft.summary["rules"]
    # No flag must select the finalized numeric-tie, all-positive convention.
    final = evaluate(scores.iloc[::-1], candidates.iloc[::-1], splits, split="test", candidate_version="fixture", ks=[1, 2])
    assert final.summary["rules"]["protocol_profile"] == "all-positive-index"
    assert final.summary["macro"] == rc.summary["macro"]
    assert final.summary["coverage"] == rc.summary["coverage"]
    assert final.summary["coverage"]["n_zero_positive_diseases"] == 1
    pd.testing.assert_frame_equal(final.per_disease, rc.per_disease)
    pd.testing.assert_frame_equal(final.topk, rc.topk)


def test_all_positive_metrics_distinguish_unreachable_queries_from_empty_queries():
    assert ranking_metrics([], 2, [1], n_positives=1) == {"recall@1": 0., "ndcg@1": 0., "mrr": 0.}
    assert ranking_metrics([], 2, [1]) == {"recall@1": None, "ndcg@1": None, "mrr": None}
    with pytest.raises(ValueError, match="at least"):
        ranking_metrics([1], 2, n_positives=0)


def test_rc_profile_requires_node_indices_not_source_drug_ids():
    candidates = pd.DataFrame([("d", "DB001")], columns=PAIR)
    with pytest.raises(ValueError, match="requires canonical PrimeKG"):
        evaluate(candidates.assign(score=1), candidates, candidates.assign(split="test"),
                 split="test", candidate_version="fixture", protocol_profile="v1.1-rc")
