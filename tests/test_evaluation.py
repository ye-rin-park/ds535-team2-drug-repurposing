"""Hand-calculated synthetic fixtures; these are not benchmark results."""

import copy
import json
import math

import pandas as pd
import pytest

from evaluation import evaluate, popularity_scores, random_scores
from evaluation.cli import main
from evaluation.metrics import ranking_metrics
from evaluation.reporting import append_registry, comparison_tables
from evaluation.schema import PAIR, read_table, splits_table


@pytest.fixture
def data():
    candidates = pd.DataFrame([("warm", r) for r in "abcde"] +
                              [("cold", r) for r in "abc"] + [("zero", "a")], columns=PAIR)
    candidates["candidate_version"] = "C2-fixture"
    scores = candidates.copy()
    scores["score"] = [10, 9, 8, 7, 6, 9, 8, 7, 1]
    splits = pd.DataFrame([
        ("warm", "a", "train"), ("warm", "b", "validation"),
        ("warm", "c", "test"), ("warm", "e", "test"), ("warm", "outside", "test"),
        ("cold", "b", "test"), ("zero", "a", "train"), ("no_candidates", "x", "test"),
    ], columns=PAIR + ["split"])
    return scores, candidates, splits


def assess(data, **kwargs):
    # Preserve regression coverage for the explicitly selected historical proposal.
    kwargs.setdefault("protocol_profile", "chanhyeok-draft")
    return evaluate(*data, split=kwargs.pop("split", "test"), candidate_version="C2-fixture", ks=(1, 2, 10), **kwargs)


def test_filtered_ranking_hand_calculation_and_coverage(data):
    result = assess(data)
    rows = result.per_disease.set_index("disease_id")
    warm = rows.loc["warm"]
    assert warm["n_filtered"] == 2
    assert warm["recall@1"] == .5
    assert warm["recall@2"] == .5
    assert warm["recall@10"] == 1
    assert warm["ndcg@1"] == 1
    assert warm["ndcg@2"] == pytest.approx(1 / (1 + 1 / math.log2(3)))
    assert warm["ndcg@10"] == pytest.approx(1.5 / (1 + 1 / math.log2(3)))
    assert warm["mrr"] == 1
    assert warm["effective_k@10"] == 3
    assert warm["n_positives_outside_candidates"] == 1
    cold = rows.loc["cold"]
    assert cold["cohort"] == "cold"
    assert cold["recall@1"] == 0
    assert cold["recall@2"] == 1
    assert cold["ndcg@2"] == pytest.approx(1 / math.log2(3))
    assert cold["mrr"] == .5
    assert result.summary["macro"]["all"]["recall@1"] == .25
    assert result.summary["macro"]["all"]["mrr"] == .75
    assert result.summary["macro"]["all"]["n_diseases"] == 2
    assert rows.loc["zero", "status"] == "zero_positive"
    assert rows.loc["zero", "n_candidates"] == 0
    assert pd.isna(rows.loc["zero", "mrr"])
    assert rows.loc["no_candidates", "status"] == "no_candidate_positive"
    coverage = result.summary["coverage"]
    assert coverage["n_target_positives"] == 5
    assert coverage["n_candidate_positives"] == 3
    assert coverage["positive_coverage"] == .6
    assert coverage["disease_coverage"] == pytest.approx(2 / 3)
    assert coverage["n_filtered_pairs"] == 3
    assert coverage["catalog_at_k"]["1"] == {"recommended_drugs": 2, "eligible_drugs": 5, "coverage": .4}
    json.dumps(result.summary, allow_nan=False)


def test_validation_filters_only_train_and_does_not_use_test_labels(data):
    result = assess(data, split="validation")
    assert result.summary["macro"]["all"]["n_diseases"] == 1
    warm = result.topk.query("disease_id == 'warm'")
    assert warm.drug_id.tolist() == ["b", "c", "d", "e"]
    assert warm.is_positive.tolist() == [True, False, False, False]
    modified = data[2].loc[~data[2]["split"].eq("test")]
    no_future = assess((data[0], data[1], modified), split="val")
    pd.testing.assert_frame_equal(result.per_disease, no_future.per_disease)
    assert result.summary["macro"] == no_future.summary["macro"]


def test_legacy_ties_are_lexicographic_and_input_order_invariant():
    candidates = pd.DataFrame({"disease_id": [1] * 3, "drug_id": [2, 3, 10]})
    scores = candidates.assign(score=1)
    splits = pd.DataFrame({"disease_id": [1], "drug_id": [2], "split": ["test"]})
    one = evaluate(scores, candidates, splits, split="test", candidate_version="v", ks=(1, 2, 10), protocol_profile="chanhyeok-draft")
    two = evaluate(scores.iloc[::-1], candidates.iloc[::-1], splits, split="test", candidate_version="v", ks=(1, 2, 10), protocol_profile="chanhyeok-draft")
    assert one.topk.drug_id.tolist() == ["10", "2", "3"]
    assert one.summary["macro"]["all"]["mrr"] == .5
    assert one.per_disease.iloc[0].n_tied_candidates == 3
    pd.testing.assert_frame_equal(one.topk, two.topk)
    assert one.summary == two.summary


def test_no_positive_returns_null_not_perfect_or_zero(data):
    scores, candidates, splits = data
    result = assess((scores, candidates, splits.loc[splits["split"].eq("train")]))
    assert result.summary["macro"]["all"]["mrr"] is None
    assert result.summary["coverage"]["positive_coverage"] is None
    assert result.summary["coverage"]["n_evaluated_diseases"] == 0
    json.dumps(result.summary, allow_nan=False)


def test_untruncated_mrr_and_small_candidate_set():
    result = ranking_metrics([12], 12, [1, 2])
    assert result["recall@2"] == 0
    assert result["mrr"] == pytest.approx(1 / 12)
    assert ranking_metrics([1, 2], 2, [50])["ndcg@50"] == 1
    assert ranking_metrics([], 0, [1]) == {"recall@1": None, "ndcg@1": None, "mrr": None}


@pytest.mark.parametrize("ks", [[], [0], [-1], [1.5], [True]])
def test_invalid_k_rejected(data, ks):
    with pytest.raises(ValueError, match="K values"):
        evaluate(*data, split="test", candidate_version="C2-fixture", ks=ks)


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf"), "oops", None])
def test_invalid_scores_rejected(data, value):
    scores, candidates, splits = data
    scores = scores.astype({"score": object})
    scores.loc[0, "score"] = value
    with pytest.raises(ValueError, match="finite"):
        assess((scores, candidates, splits))


@pytest.mark.parametrize("mutation", ["missing", "extra", "duplicate", "version"])
def test_score_contract_is_strict_including_filtered_scores(data, mutation):
    scores, candidates, splits = data
    if mutation == "missing":
        scores = scores.iloc[1:]  # Train positive is filtered later but its score is still required.
    elif mutation == "extra":
        scores = pd.concat([scores, scores.iloc[[0]].assign(drug_id="extra")])
    elif mutation == "duplicate":
        scores = pd.concat([scores, scores.iloc[[0]]])
    else:
        scores = scores.assign(candidate_version="different")
    with pytest.raises(ValueError):
        assess((scores, candidates, splits))


@pytest.mark.parametrize("mutation", ["duplicate_candidate", "duplicate_label", "conflicting_split", "bad_split", "negative_label", "missing_id", "float_id"])
def test_bad_input_contract_rejected(data, mutation):
    scores, candidates, splits = data
    if mutation == "duplicate_candidate":
        candidates = pd.concat([candidates, candidates.iloc[[0]]])
    elif mutation == "duplicate_label":
        splits = pd.concat([splits, splits.iloc[[0]]])
    elif mutation == "conflicting_split":
        splits = pd.concat([splits, splits.iloc[[0]].assign(split="test")])
    elif mutation == "bad_split":
        splits = splits.assign(split="unknown")
    elif mutation == "negative_label":
        splits = splits.assign(label_state="unlabeled")
    elif mutation == "missing_id":
        candidates.loc[0, "drug_id"] = None
    else:
        candidates = candidates.astype({"drug_id": object})
        candidates.loc[0, "drug_id"] = 1.5
    with pytest.raises(ValueError):
        assess((scores, candidates, splits))


def test_pair_id_resolution_and_label_validation(data):
    splits = data[2].assign(pair_id=lambda df: [f"p{i}" for i in range(len(df))])
    pairs = splits.drop(columns="split").assign(label_state="positive")
    result = assess((data[0], data[1], splits[["pair_id", "split"]]), pairs=pairs)
    assert result.summary == assess(data).summary
    with pytest.raises(ValueError, match="missing from pairs"):
        splits_table(splits[["pair_id", "split"]], pairs.iloc[1:])
    with pytest.raises(ValueError, match="positive"):
        splits_table(splits[["pair_id", "split"]], pairs.assign(label_state="unlabeled"))
    with pytest.raises(ValueError, match="positive"):
        splits_table(splits[["pair_id", "split"]].assign(label_state="positive"),
                     pairs.assign(label_state="unlabeled"))


@pytest.mark.parametrize("column", ["label_state", "label", "candidate_version", "score"])
def test_nullable_metadata_cannot_bypass_validation(data, column):
    scores, candidates, splits = (frame.copy() for frame in data)
    if column == "label_state":
        splits[column] = pd.Series(["positive"] * len(splits), dtype="string")
        splits.loc[0, column] = pd.NA
    elif column == "label":
        splits[column] = pd.Series([1] * len(splits), dtype="Int64")
        splits.loc[0, column] = pd.NA
    elif column == "candidate_version":
        candidates[column] = candidates[column].astype("string")
        candidates.loc[0, column] = pd.NA
    else:
        scores[column] = scores[column].astype("Float64")
        scores.loc[0, column] = pd.NA
    with pytest.raises(ValueError):
        assess((scores, candidates, splits))


def test_popularity_train_only_unique_disease_degree_and_unseen_drug(data):
    train = pd.DataFrame([("x", "a", "train"), ("y", "a", "train"), ("x", "b", "train")], columns=PAIR + ["split"])
    scores = popularity_scores(train, data[1], "C2-fixture")
    assert scores.query("disease_id == 'warm'").score.tolist() == [2, 1, 0, 0, 0]
    with pytest.raises(ValueError, match="held-out"):
        popularity_scores(data[2], data[1], "C2-fixture")
    with pytest.raises(ValueError, match="duplicate"):
        popularity_scores(pd.concat([train, train.iloc[[0]]]), data[1], "C2-fixture")
    empty = popularity_scores(train.iloc[:0], data[1], "C2-fixture")
    assert empty.score.eq(0).all()


def test_random_stable_per_pair_across_reordering_and_subsets(data):
    one = random_scores(data[1], 7, "C2-fixture").set_index(PAIR).sort_index()
    two = random_scores(data[1].iloc[::-1], 7, "C2-fixture").set_index(PAIR).sort_index()
    pd.testing.assert_frame_equal(one, two)
    subset = random_scores(data[1].iloc[:2], 7, "C2-fixture").set_index(PAIR)
    pd.testing.assert_frame_equal(one.loc[subset.index], subset)
    assert not one.score.equals(random_scores(data[1], 8, "C2-fixture").set_index(PAIR).sort_index().score)
    assert one.score.between(0, 1, inclusive="left").all()


def test_csv_preserves_ids(tmp_path):
    path = tmp_path / "ids.csv"
    path.write_text("disease_id,drug_id,score\n001,NA,0.5\n", encoding="utf-8")
    table = read_table(path)
    assert table.loc[0, "disease_id"] == "001"
    assert table.loc[0, "drug_id"] == "NA"


def completed_summary(data, seed=0):
    return {**assess(data).summary, "run_id": f"run-{seed}", "model": "graph", "condition": "N0", "seed": seed,
            "data_kind": "fixture", "data_version": "fixture-v1", "status": "completed",
            "source_sha256": "fixture-source", "evaluator_source_sha256": "fixture-evaluator", "command": ["fixture"]}


def test_summary_seed_values_mean_std_and_missing_status(data):
    one = completed_summary(data)
    two = completed_summary(data, 1)
    two["macro"]["all"]["mrr"] = .5
    per_seed, comparison = comparison_tables([one, two])
    row = comparison.query("cohort == 'all' and metric == 'mrr'").iloc[0]
    assert per_seed.query("cohort == 'all' and metric == 'mrr'").value.tolist() == [.75, .5]
    assert row["mean"] == .625
    assert row["std"] == pytest.approx(math.sqrt(.03125))
    assert row["missing_seeds"] == "2"
    assert row["status"] == "incomplete"
    assert row["preliminary"]
    _, single = comparison_tables([one], expected_seeds=[0])
    assert single["std"].isna().all()
    assert single["preliminary"].all()


@pytest.mark.parametrize("field", ["data_kind", "data_version", "split", "ks", "fingerprints", "evaluator_source_sha256", "rules"])
def test_summary_refuses_incompatible_comparisons(data, field):
    one = completed_summary(data)
    two = completed_summary(data, 1)
    two[field] = "different"
    with pytest.raises(ValueError, match=field):
        comparison_tables([one, two])


def test_summary_refuses_duplicates_and_marks_empty_cohort(data):
    summary = completed_summary(data)
    with pytest.raises(ValueError, match="Duplicate"):
        comparison_tables([summary, copy.deepcopy(summary)])
    summary["macro"]["cold"] = {"n_diseases": 0, "mrr": None}
    _, comparison = comparison_tables([summary])
    assert comparison.query("cohort == 'cold'").iloc[0]["status"] == "no_evaluable_diseases"


def test_registry_rejects_fixtures_and_duplicate_real_runs(tmp_path, data):
    summary = completed_summary(data)
    registry = tmp_path / "registry.csv"
    with pytest.raises(ValueError, match="Fixture"):
        append_registry(registry, summary, tmp_path / "summary.json")
    assert not registry.exists()
    summary["data_kind"] = "benchmark"  # Isolated registry unit test, not a real experiment.
    append_registry(registry, summary, tmp_path / "summary.json")
    with pytest.raises(ValueError, match="already"):
        append_registry(registry, summary, tmp_path / "summary.json")


def test_cli_demo_end_to_end_and_no_overwrite(tmp_path):
    out = tmp_path / "demo"
    assert main(["demo", "--out-dir", str(out)]) == 0
    summary = json.loads((out / "fixture_popularity_s0/evaluation/summary.json").read_text())
    assert summary["data_kind"] == "fixture"
    assert summary["rules"]["protocol_profile"] == "all-positive-index"
    assert summary["macro"]["all"]["recall@1"] == pytest.approx(1 / 3)
    assert summary["macro"]["all"]["mrr"] == pytest.approx(2 / 3)
    assert summary["macro"]["all"]["n_diseases"] == 3
    comparison = pd.read_csv(out / "comparison/comparison.csv")
    assert comparison["data_kind"].eq("fixture").all()
    assert comparison["status"].eq("completed").all()
    assert (out / "FIXTURE_ONLY.txt").exists()
    assert not (out / "run_registry.csv").exists()
    with pytest.raises(SystemExit) as exc:
        main(["demo", "--out-dir", str(out)])
    assert exc.value.code == 2
