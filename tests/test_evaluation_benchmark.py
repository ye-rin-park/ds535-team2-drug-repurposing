"""The real handoff schema is tested with fixtures, never represented as received data."""

import json

import pandas as pd
import pytest

from evaluation.benchmark import check_loader_parity, load_v11_package, normalize_v11_scores, prepare_v11
from evaluation.cli import main
from evaluation.ranking import evaluate
from evaluation.schema import PAIR


@pytest.fixture
def native_tables():
    drugs = pd.DataFrame({"drug_index": [10, 20, 30, 40], "drug_id": ["A", "10", "C", "OUT"],
                          "in_C1": [True] * 4, "in_C2": [True, True, True, False]})
    diseases = pd.DataFrame({"disease_index": [100, 200, 300], "disease_id": ["X", "Y", "Z"],
                             "val_query": [True, False, False], "test_query": [True, True, False],
                             "warm": [True, False, True]})
    pairs = pd.DataFrame([(100, 10, "train", True), (300, 20, "train", False),
                          (100, 20, "val", False), (100, 30, "test", False),
                          (200, 30, "test", False), (200, 40, "test", False)],
                         columns=["disease_index", "drug_index", "split", "undated"])
    for kind, table in (("drug", drugs), ("disease", diseases)):
        pairs[f"{kind}_id"] = pairs[f"{kind}_index"].map(table.set_index(f"{kind}_index")[f"{kind}_id"])
    return {"pairs": pairs, "drugs": drugs, "diseases": diseases}


def prepare(tables, universe="C2"):
    return prepare_v11(**tables, universe=universe, candidate_version="fixture-v1.1")


def test_native_primary_endpoint_preserves_undated_and_outside_candidates(native_tables):
    bm = prepare(native_tables)
    assert len(bm.candidates) == 6  # 2 query diseases x 3 eligible drugs
    assert set(bm.candidates.disease_id) == {"100", "200"}
    assert bm.metadata["n_undated_train"] == 1
    assert bm.metadata["common_loader_parity"] == "not_verified"
    assert len(prepare(native_tables, "C1").candidates) == 8
    scores = bm.candidates.assign(score=lambda f: f.drug_id.map({"10": 3, "20": 2, "30": 1}))
    result = evaluate(scores, bm.candidates, bm.splits, split="test", candidate_version="fixture-v1.1", ks=[1, 3])
    assert result.summary["coverage"]["n_target_positives"] == 3
    assert result.summary["coverage"]["positive_coverage"] == 2 / 3
    assert result.summary["macro"]["warm"]["mrr"] == 1
    assert result.summary["macro"]["cold"]["mrr"] == 1 / 3
    assert result.summary["macro"]["all"]["recall@1"] == .5
    val = evaluate(scores, bm.candidates, bm.splits, split="val", candidate_version="fixture-v1.1", ks=[1])
    assert val.summary["macro"]["all"]["recall@1"] == 1
    assert val.summary["coverage"]["n_zero_positive_diseases"] == 1  # test-only disease in score union


def test_score_namespace_is_explicit_and_numeric_source_ids_are_mapped(native_tables):
    bm = prepare(native_tables)
    indexed = bm.candidates.assign(score=1)
    sourced = indexed.copy()
    for kind, table in (("drug", bm.drugs), ("disease", bm.diseases)):
        sourced[f"{kind}_id"] = sourced[f"{kind}_id"].map(table.set_index(f"{kind}_index")[f"{kind}_id"])
    pd.testing.assert_frame_equal(normalize_v11_scores(indexed, bm, id_space="index"),
                                  normalize_v11_scores(sourced, bm, id_space="source-id"))
    with pytest.raises(ValueError, match="unknown .* node indices"):
        normalize_v11_scores(sourced, bm, id_space="index")
    with pytest.raises(ValueError, match="unknown .* source IDs"):
        normalize_v11_scores(indexed, bm, id_space="source-id")
    with pytest.raises(ValueError, match="missing=1"):
        normalize_v11_scores(indexed.iloc[1:], bm, id_space="index")
    native_score = indexed.rename(columns={"disease_id": "disease_index", "drug_id": "drug_index"})
    pd.testing.assert_frame_equal(normalize_v11_scores(indexed, bm, id_space="index"),
                                  normalize_v11_scores(native_score, bm, id_space="index"))
    with pytest.raises(ValueError, match="index columns require"):
        normalize_v11_scores(native_score, bm, id_space="source-id")


@pytest.mark.parametrize("mutation,match", [
    ("pair_id_mismatch", "mapping disagrees"),
    ("missing_query", "test_query disagrees"),
    ("extra_query", "val_query disagrees"),
    ("bad_flag", "expected boolean"),
    ("null_flag", "without nulls"),
    ("bad_warm", "warm disagrees"),
    ("undated_test", "undated positives"),
    ("overlapping_pair", "duplicate/conflicting"),
    ("unknown_node", "mapping disagrees"),
    ("float_index", "IDs must be"),
    ("missing_split", "must contain"),
])
def test_bad_native_handoff_fails_instead_of_changing_benchmark(native_tables, mutation, match):
    pairs, drugs, diseases = (native_tables[k] for k in ("pairs", "drugs", "diseases"))
    if mutation == "pair_id_mismatch":
        pairs.loc[0, "drug_id"] = "C"
    elif mutation == "missing_query":
        diseases.loc[1, "test_query"] = False
    elif mutation == "extra_query":
        diseases.loc[2, "val_query"] = True
    elif mutation == "bad_flag":
        drugs["in_C2"] = "False"
    elif mutation == "null_flag":
        drugs["in_C2"] = None
    elif mutation == "bad_warm":
        diseases.loc[1, "warm"] = True
    elif mutation == "undated_test":
        pairs.loc[3, "undated"] = True
    elif mutation == "overlapping_pair":
        native_tables["pairs"] = pd.concat([pairs, pairs.iloc[[1]].assign(split="test")])
    elif mutation == "unknown_node":
        pairs.loc[0, "drug_index"] = 999
    elif mutation == "float_index":
        drugs["drug_index"] = drugs.drug_index.astype(float)
    else:
        native_tables["pairs"] = pairs.loc[~pairs.split.eq("val")]
    with pytest.raises(ValueError, match=match):
        prepare(native_tables)


def test_source_id_mapping_must_be_unambiguous(native_tables):
    native_tables["drugs"].loc[3, "drug_id"] = "C"
    native_tables["pairs"].loc[5, "drug_id"] = "C"
    bm = prepare(native_tables)
    with pytest.raises(ValueError, match="duplicate/conflicting"):
        normalize_v11_scores(bm.candidates.assign(score=1), bm, id_space="source-id")


def test_cli_prepares_native_files_then_evaluates_without_approving_package(native_tables, tmp_path):
    root = tmp_path / "Benchmark_v1.1"
    (root / "data").mkdir(parents=True)
    for name, table in native_tables.items():
        table.to_parquet(root / "data" / f"{name}.parquet", index=False)
    (root / "stats.json").write_text(json.dumps({"version": "benchmark_v1.1"}))
    scores_path = tmp_path / "raw_scores.parquet"
    prepare(native_tables).candidates.assign(score=1).to_parquet(scores_path, index=False)
    out = tmp_path / "prepared"
    command = ["prepare-benchmark", "--benchmark-dir", str(root), "--candidate-version", "fixture-v1.1",
               "--data-kind", "fixture", "--out-dir", str(out), "--scores", str(scores_path),
               "--score-id-space", "index"]
    assert main(command) == 0
    metadata = json.loads((out / "preparation.json").read_text())
    assert metadata["data_kind"] == "fixture"
    assert metadata["provider_checksum_match"] == "not_verified"
    assert not metadata["common_loader_present"]
    assert metadata["inputs"]["pairs"]["sha256"]
    assert set(pd.read_parquet(out / "train_pairs.parquet").split) == {"train"}
    evaluation = tmp_path / "evaluation"
    assert main(["evaluate", "--scores", str(out / "scores.parquet"), "--candidates", str(out / "candidates.parquet"),
                 "--splits", str(out / "splits.parquet"), "--candidate-version", "fixture-v1.1", "--data-version", "fixture",
                 "--run-id", "fixture", "--model", "fixture", "--condition", "fixture", "--seed", "0", "--split", "test",
                 "--data-kind", "fixture", "--out-dir", str(evaluation)]) == 0
    assert json.loads((evaluation / "summary.json").read_text())["coverage"]["positive_coverage"] == 2 / 3
    before = (out / "preparation.json").read_bytes()
    with pytest.raises(SystemExit):
        main(command)
    assert (out / "preparation.json").read_bytes() == before
    with pytest.raises(SystemExit):
        main(command[:-2])  # Cannot infer the score namespace.
    (root / "stats.json").write_text(json.dumps({"version": "benchmark_v1.2"}))
    with pytest.raises(SystemExit):
        main(command)


def test_provider_query_filter_parity_and_checksum_reject_corrupt_inputs(native_tables, tmp_path):
    from types import SimpleNamespace
    from evaluation.schema import file_hash

    bm = prepare(native_tables)
    provider = SimpleNamespace(candidates=lambda _: [10, 20, 30],
                               train_positives=lambda: native_tables["pairs"].iloc[:2],
                               eval_queries=lambda s: ({100: ({20}, {10})} if s == "val"
                                                       else {100: ({30}, {10, 20}), 200: ({30, 40}, set())}))
    assert check_loader_parity(bm, provider)["query_counts"] == {"val": 1, "test": 2}
    provider.eval_queries = lambda s: {100: ({20}, {10, 30})}  # Incorrect future-positive filtering
    with pytest.raises(ValueError, match="query/positive/filter sets disagree"):
        check_loader_parity(bm, provider)
    (tmp_path / "data").mkdir()
    path = tmp_path / "data" / "pairs.parquet"
    native_tables["pairs"].to_parquet(path)
    (tmp_path / "SHA256SUMS").write_text(f"{file_hash(path)}  data/pairs.parquet\n")
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="checksum mismatch"):
        load_v11_package(tmp_path, universe="C2", candidate_version="fixture")


@pytest.fixture
def export_command(native_tables, tmp_path):
    import yaml
    root = tmp_path / "package"
    (root / "data").mkdir(parents=True)
    for name, table in native_tables.items():
        table.to_parquet(root / "data" / f"{name}.parquet", index=False)
    (root / "stats.json").write_text(json.dumps({"version": "benchmark_v1.1"}))
    scores = prepare(native_tables).candidates.assign(score=1).rename(
        columns={"disease_id": "disease_index", "drug_id": "drug_index"})
    scores.to_parquet(tmp_path / "scores.parquet", index=False)
    config = {"run_id": "fixture_rgcn_N0_seed0", "encoder": "rgcn", "seed": 0, "condition": "N0",
              "data_version": "fixture", "candidate_version": "fixture-v1.1", "code_hash": "fixture-code"}
    (tmp_path / "config.yaml").write_text(yaml.safe_dump(config))
    return ["evaluate-run", "--benchmark-dir", str(root), "--scores", str(tmp_path / "scores.parquet"),
            "--run-config", str(tmp_path / "config.yaml"), "--condition", "N0", "--score-id-space", "index",
            "--protocol-profile", "v1.1-rc", "--data-kind", "fixture", "--out-dir", str(tmp_path / "result")]


def test_single_command_export_evaluates_both_splits_and_preserves_model_provenance(export_command, tmp_path):
    assert main(export_command) == 0
    root = tmp_path / "result"
    manifest = json.loads((root / "run_manifest.json").read_text())
    assert manifest["status"] == "completed"
    assert len(manifest["summaries"]) == 2
    assert manifest["model_run"]["training_code_hash"] == "fixture-code"
    for split in ("validation", "test"):
        summary = json.loads((root / split / "summary.json").read_text())
        assert summary["model"] == "rgcn"
        assert summary["data_kind"] == "fixture"
        assert summary["inputs"]["raw_scores"]["sha256"]
        assert summary["inputs"]["model_config"]["sha256"]
        assert summary["rules"]["protocol_profile"] == "v1.1-rc"
    with pytest.raises(SystemExit):
        main(export_command)  # Existing results are never overwritten.


@pytest.mark.parametrize("change", ["missing_model", "bool_seed", "wrong_condition", "temporary_N0", "random_split"])
def test_single_command_rejects_mislabeled_model_runs(export_command, tmp_path, change):
    import yaml
    p = tmp_path / "config.yaml"
    config = yaml.safe_load(p.read_text())
    if change == "missing_model":
        del config["encoder"]
    elif change == "bool_seed":
        config["seed"] = True
    elif change == "wrong_condition":
        config["condition"] = "N1"
    elif change == "temporary_N0":
        config["sampler"] = "N0_temporary (placeholder)"
    else:
        config["split_mode"] = "random_matched"
    p.write_text(yaml.safe_dump(config))
    with pytest.raises(SystemExit):
        main(export_command)
    assert not (tmp_path / "result").exists()


def test_single_command_logs_score_contract_failure(export_command, tmp_path):
    path = tmp_path / "scores.parquet"
    pd.read_parquet(path).iloc[1:].to_parquet(path, index=False)
    with pytest.raises(SystemExit):
        main(export_command)
    manifest = json.loads((tmp_path / "result/run_manifest.json").read_text())
    assert manifest["status"] == "failed"
    assert "missing=1" in manifest["failure_reason"]
    assert not (tmp_path / "result/test/summary.json").exists()
