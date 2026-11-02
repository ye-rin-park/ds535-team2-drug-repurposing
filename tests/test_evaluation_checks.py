"""Receipt checks must log failures without claiming temporal benchmark approval."""

import json

import pandas as pd
import pytest

from evaluation.checks import check_inputs
from evaluation.cli import main
from evaluation.schema import PAIR, file_hash


@pytest.fixture
def inputs(tmp_path):
    candidates = pd.DataFrame([("d", "a"), ("d", "b"), ("d", "c")], columns=PAIR)
    splits = pd.DataFrame([("d", "a", "train"), ("d", "b", "validation"),
                           ("d", "c", "test"), ("d", "outside", "test")], columns=PAIR + ["split"])
    paths = {"candidates_path": tmp_path / "candidates.parquet", "splits_path": tmp_path / "splits.parquet"}
    candidates.to_parquet(paths["candidates_path"], index=False)
    splits.to_parquet(paths["splits_path"], index=False)
    return paths


def checks_by_name(report):
    return {c["name"]: c for c in report["checks"]}


def test_valid_input_contract_reports_coverage_but_does_not_certify_benchmark(inputs):
    report = check_inputs(**inputs, candidate_version="fixture")
    assert report["status"] == "input_contract_passed"
    assert report["stats"]["candidate_positive_coverage"]["test"] == {
        "total_positives": 2, "inside_candidates": 1, "outside_candidates": 1,
        "positive_coverage": .5, "target_diseases": 1, "evaluable_diseases": 1, "disease_coverage": 1.,
    }
    checks = checks_by_name(report)
    for name in ("score_contract", "provider_checksum_match", "temporal_provenance", "graph_masking", "training_controls", "protocol_freeze"):
        assert checks[name]["status"] == "skipped"
    assert "macro" not in report
    assert report["inputs"]["candidates"]["sha256"] == file_hash(inputs["candidates_path"])


def test_missing_files_are_individually_logged(tmp_path):
    report = check_inputs(candidates_path=tmp_path / "missing.csv", splits_path=tmp_path / "absent.csv", candidate_version="v")
    checks = checks_by_name(report)
    assert report["status"] == "failed"
    assert checks["load_candidates"]["status"] == "fail"
    assert checks["load_splits"]["status"] == "fail"
    assert "FileNotFoundError" in checks["load_candidates"]["reason"]
    assert checks["candidate_schema"]["status"] == "skipped"


@pytest.mark.parametrize("mutation", ["missing_test", "split_collision", "no_test_candidate", "version_mismatch", "corrupt_file"])
def test_bad_handoff_cannot_appear_ready(inputs, mutation):
    splits = pd.read_parquet(inputs["splits_path"])
    if mutation == "missing_test":
        splits = splits.loc[~splits["split"].eq("test")]
    elif mutation == "split_collision":
        splits = pd.concat([splits, splits.iloc[[0]].assign(split="test")])
    elif mutation == "no_test_candidate":
        splits.loc[splits["split"].eq("test") & splits["drug_id"].eq("c"), "drug_id"] = "missing"
    elif mutation == "version_mismatch":
        candidates = pd.read_parquet(inputs["candidates_path"]).assign(candidate_version="wrong")
        candidates.to_parquet(inputs["candidates_path"], index=False)
    else:
        inputs["candidates_path"].write_bytes(b"corrupt parquet")
    splits.to_parquet(inputs["splits_path"], index=False)
    report = check_inputs(**inputs, candidate_version="v")
    assert report["status"] == "failed"
    assert any(c["status"] == "fail" for c in report["checks"])


def test_score_check_uses_full_evaluator_contract(inputs, tmp_path):
    scores = pd.read_parquet(inputs["candidates_path"]).assign(score=0)
    path = tmp_path / "scores.parquet"
    scores.to_parquet(path, index=False)
    report = check_inputs(**inputs, candidate_version="v", scores_path=path)
    assert checks_by_name(report)["score_contract"]["status"] == "pass"
    # Even a subsequently filtered train positive must have a score.
    scores.iloc[1:].to_parquet(path, index=False)
    failed = check_inputs(**inputs, candidate_version="v", scores_path=path)
    assert failed["status"] == "failed"
    assert "missing=1" in checks_by_name(failed)["score_contract"]["reason"]


def test_pair_id_handoff(inputs, tmp_path):
    splits = pd.read_parquet(inputs["splits_path"]).assign(pair_id=["p0", "p1", "p2", "p3"])
    pairs_path = tmp_path / "pairs.parquet"
    splits.drop(columns="split").to_parquet(pairs_path, index=False)
    splits[["pair_id", "split"]].to_parquet(inputs["splits_path"], index=False)
    report = check_inputs(**inputs, candidate_version="v", pairs_path=pairs_path)
    assert report["status"] == "input_contract_passed"


def test_cli_saves_failure_report_and_preserves_input_metadata(inputs, tmp_path):
    out = tmp_path / "valid"
    args = ["check-inputs", "--candidates", str(inputs["candidates_path"]),
            "--splits", str(inputs["splits_path"]), "--candidate-version", "fixture",
            "--data-kind", "fixture", "--out-dir", str(out)]
    assert main(args) == 0
    report = json.loads((out / "input_checks.json").read_text())
    assert report["inputs"]["splits"]["sha256"] == file_hash(inputs["splits_path"])
    assert report["command"] == args
    assert report["data_kind"] == "fixture"
    assert "provider_checksum_match" in (out / "input_checks.md").read_text()
    original = (out / "input_checks.json").read_bytes()
    with pytest.raises(SystemExit):
        main(args)
    assert (out / "input_checks.json").read_bytes() == original
    inputs["splits_path"].unlink()
    failed = tmp_path / "failed"
    args[-1] = str(failed)
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2
    failure_report = json.loads((failed / "input_checks.json").read_text())
    assert failure_report["status"] == "failed"
    assert "FileNotFoundError" in (failed / "input_checks.md").read_text()
