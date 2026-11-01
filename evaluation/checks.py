"""Handoff input checks. No training, ranking metrics, or temporal approval."""

from __future__ import annotations

from pathlib import Path

from .schema import PAIR, candidates_table, file_hash, read_table, scored_candidates, splits_table, table_hash


def check_inputs(*, candidates_path, splits_path, candidate_version: str,
                 pairs_path=None, scores_path=None) -> dict:
    report = {"candidate_version": candidate_version, "inputs": {}, "checks": [], "stats": {},
              "fingerprints": {}, "scope": "input contract only; not benchmark approval or model evaluation"}

    def record(name, status, reason):
        report["checks"].append({"name": name, "status": status, "reason": reason})

    def attempt(name, operation, success_reason="Validated with the shared evaluator input contract"):
        try:
            result = operation()
        except (ValueError, OSError, KeyError, TypeError) as exc:
            record(name, "fail", f"{type(exc).__name__}: {exc}")
            return None
        record(name, "pass", success_reason)
        return result

    def load(name, path):
        report["inputs"][name] = {"path": str(Path(path).resolve())}

        def read():
            frame = read_table(path)
            report["inputs"][name].update({"sha256": file_hash(path), "rows": len(frame),
                                          "columns": list(frame.columns)})
            return frame

        return attempt(f"load_{name}", read, "Table loaded and SHA-256 recorded; provider checksum comparison is separate")

    raw_candidates = load("candidates", candidates_path)
    raw_splits = load("splits", splits_path)
    pairs = load("pairs", pairs_path) if pairs_path else None
    scores = load("scores", scores_path) if scores_path else None
    candidates = None
    splits = None
    if raw_candidates is not None:
        candidates = attempt("candidate_schema", lambda: candidates_table(raw_candidates, candidate_version))
    else:
        record("candidate_schema", "skipped", "Candidates could not be loaded")
    if raw_splits is not None and not (pairs_path and pairs is None):
        splits = attempt("split_schema_and_disjointness", lambda: splits_table(raw_splits, pairs))
    else:
        record("split_schema_and_disjointness", "skipped", "Splits or supplied pair map could not be loaded")
    if scores is not None and candidates is not None:
        attempt("score_contract", lambda: scored_candidates(scores, candidates, candidate_version))
    else:
        record("score_contract", "skipped", "Scores were not supplied or prerequisite inputs failed")

    if candidates is not None:
        report["stats"]["candidates"] = {"pairs": len(candidates),
                                          "diseases": int(candidates.disease_id.nunique()),
                                          "drugs": int(candidates.drug_id.nunique())}
        report["fingerprints"]["candidates_sha256"] = table_hash(candidates, PAIR + ["candidate_version"])
    if splits is not None:
        report["fingerprints"]["splits_sha256"] = table_hash(splits, PAIR + ["split"])
        report["stats"]["splits"] = {s: int(splits["split"].eq(s).sum()) for s in ("train", "validation", "test")}
        absent = [s for s, count in report["stats"]["splits"].items() if count == 0]
        if absent:
            record("required_split_presence", "fail", f"No positive rows for: {', '.join(absent)}")
        else:
            record("required_split_presence", "pass", "Train, validation, and test each contain positives")
    else:
        record("required_split_presence", "skipped", "Split contract could not be validated")
    if candidates is not None and splits is not None:
        membership = splits.merge(candidates[PAIR].assign(in_candidates=True), on=PAIR, how="left", validate="one_to_one")
        report["stats"]["candidate_positive_coverage"] = {}
        for split in ("validation", "test"):
            target = membership.loc[membership["split"].eq(split)]
            covered = target.loc[target["in_candidates"].eq(True)]
            n_diseases = int(target.disease_id.nunique())
            n_covered = int(covered.disease_id.nunique())
            report["stats"]["candidate_positive_coverage"][split] = {
                "total_positives": len(target), "inside_candidates": len(covered),
                "outside_candidates": len(target) - len(covered),
                "positive_coverage": len(covered) / len(target) if len(target) else None,
                "target_diseases": n_diseases, "evaluable_diseases": n_covered,
                "disease_coverage": n_covered / n_diseases if n_diseases else None,
            }
            record(f"{split}_evaluable", "pass" if n_covered else "fail",
                   f"{n_covered} diseases with at least one in-candidate positive; "
                   f"{len(target) - len(covered)} out-of-candidate positives reported, not discarded")
    else:
        record("candidate_positive_coverage", "skipped", "Candidate or split contract could not be validated")

    for name, reason in {
        "provider_checksum_match": "SHA-256 values are recorded, but must be compared with the provider's handoff",
        "temporal_provenance": "Cutoff/unknown-time eligibility requires the data owner's dated evidence and audit",
        "graph_masking": "Graph was not supplied; drug-disease edge masking is not checked",
        "training_controls": "Encoder, sampling budgets, and seeds require model configs and logs",
        "protocol_freeze": "Team decisions and protocol freeze must be confirmed separately",
    }.items():
        record(name, "skipped", reason)
    report["status"] = "failed" if any(c["status"] == "fail" for c in report["checks"]) else "input_contract_passed"
    return report


def render_check_report(report: dict) -> str:
    lines = ["# Evaluation input receipt check", "", f"Status: **{report['status']}**",
             f"Data kind: `{report['data_kind']}`", f"Candidate version: `{report['candidate_version']}`",
             "", report["scope"], "", "## Checks", ""]
    for check in report["checks"]:
        lines.append(f"- **{check['status']}** `{check['name']}`: {check['reason']}")
    lines += ["", "## Inputs", ""]
    for name, info in report["inputs"].items():
        lines.append(f"- `{name}`: `{info['path']}`; SHA-256: `{info.get('sha256', 'unavailable')}`")
    lines += ["", "Counts, candidate coverage, environment, and reproducible command are in input_checks.json.", ""]
    return "\n".join(lines)
