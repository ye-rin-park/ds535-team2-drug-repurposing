"""Keep fixture results and incompatible evaluation contracts out of comparisons."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import statistics

import pandas as pd


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def comparison_tables(summaries: list[dict], expected_seeds=(0, 1, 2)) -> tuple[pd.DataFrame, pd.DataFrame]:
    expected = set(expected_seeds)
    if not expected or any(isinstance(s, bool) or not isinstance(s, int) or s < 0 for s in expected):
        raise ValueError("expected_seeds must be nonnegative integers")
    if not summaries:
        raise ValueError("At least one completed summary is required")
    # Code/data/label/candidate hashes, not version names alone, define comparability.
    contract_keys = ["data_kind", "data_version", "candidate_version", "split", "ks",
                     "evaluator_version", "fingerprints", "rules", "evaluator_source_sha256"]
    reference = {key: summaries[0][key] for key in contract_keys}
    reference["split_mode"] = summaries[0].get("split_mode", "temporal")
    reference["endpoint"] = summaries[0].get("endpoint", "any_phase")
    metric_schema = {cohort: set(metrics) for cohort, metrics in summaries[0]["macro"].items()}
    seen = set()
    run_ids = set()
    rows = []
    for summary in summaries:
        if summary.get("split_mode", "temporal") != reference["split_mode"]:
            raise ValueError("Cannot compare runs with different split_mode")
        if summary.get("endpoint", "any_phase") != reference["endpoint"]:
            raise ValueError("Cannot compare runs with different endpoint")
        for key in contract_keys:
            if summary[key] != reference[key]:
                raise ValueError(f"Cannot compare runs with different {key}")
        if summary["status"] != "completed":
            raise ValueError("Only completed evaluation summaries can supply metrics")
        if {cohort: set(metrics) for cohort, metrics in summary["macro"].items()} != metric_schema:
            raise ValueError("Cannot compare runs with different cohort/metric schema")
        key = (summary["model"], summary["condition"], summary["seed"])
        if key in seen or summary["run_id"] in run_ids:
            raise ValueError(f"Duplicate run or model/condition/seed: {key}")
        seen.add(key)
        run_ids.add(summary["run_id"])
        if summary["seed"] not in expected:
            raise ValueError(f"Seed {summary['seed']} is not in expected_seeds")
        for cohort, metrics in summary["macro"].items():
            for metric, value in metrics.items():
                if metric == "n_diseases":
                    continue
                if value is not None and not math.isfinite(value):
                    raise ValueError("Metrics must be finite or null")
                rows.append({"run_id": summary["run_id"], "model": summary["model"],
                             "condition": summary["condition"], "seed": summary["seed"],
                             "cohort": cohort, "metric": metric, "value": value,
                             "n_diseases": metrics["n_diseases"], "data_kind": summary["data_kind"],
                             "data_version": summary["data_version"], "split": summary["split"],
                             "candidate_version": summary["candidate_version"],
                             "positive_coverage": summary["coverage"]["positive_coverage"],
                             "disease_coverage": summary["coverage"]["disease_coverage"],
                             "status": "completed"})
    per_seed = pd.DataFrame(rows)
    aggregate = []
    for keys, group in per_seed.groupby(["model", "condition", "cohort", "metric"], sort=True):
        if group["n_diseases"].nunique() != 1:
            raise ValueError(f"Inconsistent disease denominators for {keys}")
        values = group["value"].dropna().astype(float).tolist()
        present = set(group["seed"])
        missing = sorted(expected - present)
        status = "no_evaluable_diseases" if not values else ("incomplete" if missing else "completed")
        aggregate.append({**dict(zip(["model", "condition", "cohort", "metric"], keys)),
                          "data_kind": reference["data_kind"], "data_version": reference["data_version"],
                          "candidate_version": reference["candidate_version"], "split": reference["split"],
                          "n_diseases": int(group["n_diseases"].iloc[0]),
                          "n_seeds": len(present), "n_valid_values": len(values),
                          "expected_seeds": ",".join(map(str, sorted(expected))),
                          "missing_seeds": ",".join(map(str, missing)),
                          "mean": statistics.mean(values) if values else None,
                          "std": statistics.stdev(values) if len(values) > 1 else None,
                          "status": status, "preliminary": bool(missing or len(values) < 2),
                          "run_ids": ";".join(sorted(group["run_id"]))})
    return per_seed, pd.DataFrame(aggregate)


REGISTRY_COLUMNS = ["run_id", "model", "condition", "seed", "status", "failure_reason",
                    "data_version", "candidate_version", "split", "data_hash", "candidate_hash",
                    "code_hash", "config", "metric", "summary_path"]


def append_registry(path: Path, summary: dict, summary_path: Path) -> None:
    """Opt-in real-run registration. Never register synthetic fixtures as research runs."""
    if summary["data_kind"] != "benchmark":
        raise ValueError("Fixture runs cannot be added to the research run registry")
    if path.exists():
        with path.open(newline="", encoding="utf-8") as handle:
            reader = csv.DictReader(handle)
            if reader.fieldnames != REGISTRY_COLUMNS:
                raise ValueError("Existing registry schema differs; use a separate registry and reconcile explicitly")
            if any(row["run_id"] == summary["run_id"] and row["split"] == summary["split"] for row in reader):
                raise ValueError("Registry already contains this run_id and split")
    row = {"run_id": summary["run_id"], "model": summary["model"], "condition": summary["condition"],
           "seed": summary["seed"], "status": summary["status"], "failure_reason": "",
           "data_version": summary["data_version"], "candidate_version": summary["candidate_version"],
           "split": summary["split"], "data_hash": summary["fingerprints"]["splits_sha256"],
           "candidate_hash": summary["fingerprints"]["candidates_sha256"],
           "code_hash": summary["source_sha256"], "config": json.dumps(summary["command"], ensure_ascii=False),
           "metric": json.dumps(summary["macro"]["all"], allow_nan=False), "summary_path": str(summary_path.resolve())}
    path.parent.mkdir(parents=True, exist_ok=True)
    exists = path.exists()
    with path.open("a", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=REGISTRY_COLUMNS)
        if not exists:
            writer.writeheader()
        writer.writerow(row)
