"""Run with python -m evaluation; no source data is modified."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

import pandas as pd
import yaml

from .baselines import popularity_scores, random_scores
from .benchmark import load_v11_package, normalize_v11_scores, prepare_v11, prepare_v12
from .bundle import write_bundle, load_bundle
from .filters import FILTER_MODES, pair_table, resolve_filter
from .checks import check_inputs, render_check_report
from .ranking import DEFAULT_PROTOCOL_PROFILE, PROTOCOL_PROFILES, evaluate
from .reporting import append_registry, comparison_tables, write_json
from .schema import PAIR, candidates_table, file_hash, identifiers, read_table, scored_candidates, splits_table


def source_hash(names=None) -> str:
    root = Path(__file__).parent
    paths = sorted(root.glob("*.py")) if names is None else [root / name for name in sorted(names)]
    digest = hashlib.sha256()
    for path in paths:
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def provenance(paths: dict, command: list[str]) -> dict:
    return {"created_at_utc": datetime.now(timezone.utc).isoformat(),
            "source_sha256": source_hash(),
            "evaluator_source_sha256": source_hash(["ranking.py", "metrics.py", "schema.py", "filters.py"]),
            "environment": {"python": platform.python_version(),
                            **{name: version(name) for name in ("pandas", "pyarrow", "pyyaml")}},
            "inputs": {name: {"path": str(Path(path).resolve()), "sha256": file_hash(path)}
                       for name, path in paths.items() if path},
            "command": command}


def fresh_directory(path: str | Path) -> Path:
    path = Path(path)
    path.mkdir(parents=True, exist_ok=False)
    return path


def nonnegative(value: str) -> int:
    value = int(value)
    if value < 0:
        raise argparse.ArgumentTypeError("must be nonnegative")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Team 2 shared ranking evaluation (evaluation rules finalized 2026-11-01)")
    sub = parser.add_subparsers(dest="action", required=True)
    export = sub.add_parser("evaluate-run", help="Check a model export and evaluate validation/test in one command")
    source = export.add_mutually_exclusive_group(required=True)
    source.add_argument("--benchmark-dir")
    source.add_argument("--prepared-dir", help="Verified export of the actual random/temporal split")
    for name in ("scores", "run-config", "condition", "out-dir"):
        export.add_argument(f"--{name}", required=True)
    export.add_argument("--score-id-space", choices=["index", "source-id"], required=True)
    export.add_argument("--protocol-profile", choices=PROTOCOL_PROFILES, default=DEFAULT_PROTOCOL_PROFILE,
                        help="Default: all-positive-index (finalized); other profiles reproduce earlier runs")
    export.add_argument("--universe", choices=["C1", "C2", "C2_incl_unknown"], default="C2")
    export.add_argument("--filters", choices=FILTER_MODES, nargs="+")
    export.add_argument("--data-kind", choices=["fixture", "benchmark"], default="benchmark")
    export.add_argument("--splits", choices=["validation", "test"], nargs="+", default=["validation", "test"])
    prepare = sub.add_parser("prepare-benchmark", help="Adapt provider v1.1 tables to the shared evaluator")
    for name in ("benchmark-dir", "candidate-version", "out-dir"):
        prepare.add_argument(f"--{name}", required=True)
    prepare.add_argument("--universe", choices=["C1", "C2", "C2_incl_unknown"], default="C2")
    prepare.add_argument("--data-kind", choices=["fixture", "benchmark"], required=True)
    prepare.add_argument("--scores", help="Optional score export to normalize and validate")
    prepare.add_argument("--score-id-space", choices=["index", "source-id"],
                         help="Required with --scores; never inferred from numeric-looking IDs")
    custom = sub.add_parser("prepare-inputs", help="Package an existing split; does not create or reshuffle labels")
    for name in ("candidates", "splits", "candidate-version", "data-version", "out-dir"):
        custom.add_argument(f"--{name}", required=True)
    custom.add_argument("--split-mode", choices=["temporal", "random_matched"], required=True)
    custom.add_argument("--endpoint", required=True, help="Explicit endpoint, e.g. any_phase or phase2_plus")
    custom.add_argument("--data-kind", choices=["fixture", "benchmark"], required=True)
    custom.add_argument("--known-pairs")
    custom.add_argument("--unknown-pairs")
    custom.add_argument("--filter-mode", choices=FILTER_MODES, default="historical")
    check = sub.add_parser("check-inputs", help="Save handoff load/schema/coverage checks, including failures")
    for name in ("candidates", "splits", "candidate-version", "out-dir"):
        check.add_argument(f"--{name}", required=True)
    check.add_argument("--pairs", help="Resolve splits keyed by pair_id")
    check.add_argument("--scores", help="Optional full-candidate model scores to validate")
    check.add_argument("--data-kind", choices=["fixture", "benchmark"], required=True)
    train = sub.add_parser("prepare-train", help="Explicitly export positives for baseline training")
    train.add_argument("--splits", required=True)
    train.add_argument("--pairs", help="Resolve splits keyed by pair_id")
    train.add_argument("--out", required=True, help="New train-only .parquet file")

    baseline = sub.add_parser("baseline", help="Score all candidates without reading held-out labels")
    baseline.add_argument("--method", choices=["popularity", "random"], required=True)
    baseline.add_argument("--train-pairs", help="Required for popularity; must contain train only")
    baseline.add_argument("--candidates", required=True)
    baseline.add_argument("--candidate-version", required=True)
    baseline.add_argument("--seed", type=nonnegative, default=0)
    baseline.add_argument("--out-dir", required=True)

    evaluation = sub.add_parser("evaluate", help="Validate complete scores, filter known positives, evaluate")
    for name in ("scores", "candidates", "splits", "candidate-version", "data-version", "run-id", "model", "condition", "out-dir"):
        evaluation.add_argument(f"--{name}", required=True)
    evaluation.add_argument("--pairs")
    evaluation.add_argument("--seed", type=nonnegative, required=True)
    evaluation.add_argument("--split", choices=["validation", "val", "test"], required=True)
    evaluation.add_argument("--ks", type=int, nargs="+", default=[10, 20, 50])
    evaluation.add_argument("--protocol-profile", choices=PROTOCOL_PROFILES, default=DEFAULT_PROTOCOL_PROFILE,
                            help="Default: all-positive-index (finalized); other profiles reproduce earlier runs")
    evaluation.add_argument("--split-mode", choices=["temporal", "random_matched"], default="temporal")
    evaluation.add_argument("--endpoint", default="any_phase")
    evaluation.add_argument("--filter-mode", choices=FILTER_MODES, default="historical")
    evaluation.add_argument("--known-pairs")
    evaluation.add_argument("--unknown-pairs")
    evaluation.add_argument("--data-kind", choices=["fixture", "benchmark"], required=True)
    evaluation.add_argument("--registry", help="Optional CSV registry; only real benchmark evaluations")

    summary = sub.add_parser("summarize", help="Compare compatible runs, including missing seed status")
    summary.add_argument("--summaries", nargs="+", required=True)
    summary.add_argument("--expected-seeds", type=nonnegative, nargs="+", default=[0, 1, 2])
    summary.add_argument("--out-dir", required=True)

    analysis = sub.add_parser("analyze", help="Disease bootstrap, paired contrasts, R3/R4/R5 tables")
    analysis.add_argument("--summaries", nargs="+", required=True)
    analysis.add_argument("--expected-seeds", type=nonnegative, nargs="+", default=[0, 1, 2])
    analysis.add_argument("--deterministic-models", nargs="*", default=["popularity"])
    analysis.add_argument("--n-bootstrap", type=int, default=2000)
    analysis.add_argument("--bootstrap-seed", type=nonnegative, default=0)
    analysis.add_argument("--out-dir", required=True)
    strata = sub.add_parser("stratify", help="Train-only popularity/cold-start/genetic-evidence heatmaps")
    for name in ("summary", "train-pairs", "out-dir"):
        strata.add_argument(f"--{name}", required=True)
    strata.add_argument("--genetic-tags")
    strata.add_argument("--reference-summary", help="Same contract/seed, or deterministic popularity")
    strata.add_argument("--n-bins", type=int, default=4)
    strata.add_argument("--min-diseases", type=int, default=10)
    strata.add_argument("--n-bootstrap", type=int, default=2000)
    strata.add_argument("--bootstrap-seed", type=nonnegative, default=0)
    batch = sub.add_parser("evaluate-batch", help="Evaluate run commands listed in a YAML manifest; collect failures")
    batch.add_argument("--manifest", required=True)
    batch.add_argument("--out-dir", required=True)

    demo = sub.add_parser("demo", help="Synthetic end-to-end check; never a research result")
    demo.add_argument("--out-dir", default="runs/evaluation_demo")
    return parser


def run(args, argv: list[str]) -> None:
    if args.action == "evaluate-run":
        run_export(args, argv)
    elif args.action == "analyze":
        from .statistics import generate_report
        out = fresh_directory(args.out_dir)
        generate_report(args.summaries, out, n_bootstrap=args.n_bootstrap, seed=args.bootstrap_seed,
                        expected_seeds=args.expected_seeds, deterministic_models=args.deterministic_models)
        print(f"Disease-bootstrap tables: {out / 'report.md'}")
    elif args.action == "stratify":
        from .strata import write_strata
        out = fresh_directory(args.out_dir)
        write_strata(args.summary, args.train_pairs, out, tags_path=args.genetic_tags,
                     reference_path=args.reference_summary, n_bins=args.n_bins, min_diseases=args.min_diseases,
                     n_bootstrap=args.n_bootstrap, seed=args.bootstrap_seed)
        print(f"Full-ranking stratified results: {out / 'strata.csv'}")
    elif args.action == "evaluate-batch":
        entries = yaml.safe_load(Path(args.manifest).read_text())
        if not isinstance(entries, list) or not entries:
            raise ValueError("Batch manifest must be a nonempty list of evaluate-run argument lists")
        # Parse before execution; every output directory is explicit and never overwritten.
        parsed = []
        for command in entries:
            if not isinstance(command, list) or not all(isinstance(v, str) for v in command):
                raise ValueError("Each manifest item must be a list of CLI strings")
            parsed.append((build_parser().parse_args(["evaluate-run", *command]), command))
        out = fresh_directory(args.out_dir)
        results, summaries = [], []
        for config, command in parsed:
            try:
                run_export(config, ["evaluate-run", *command])
                item = json.loads((Path(config.out_dir) / "run_manifest.json").read_text())
                summaries.extend(item["summaries"])
                results.append({"out_dir": config.out_dir, "status": "completed"})
            except (ValueError, OSError, KeyError) as exc:
                results.append({"out_dir": config.out_dir, "status": "failed", "reason": str(exc)})
        write_json(out / "batch_manifest.json", {"runs": results, "summaries": summaries,
                   **provenance({"manifest": args.manifest}, argv)})
        (out / "summaries.txt").write_text("\n".join(summaries) + "\n")
        if any(r["status"] == "failed" for r in results):
            raise ValueError(f"Some runs failed; all failures saved to {out / 'batch_manifest.json'}")
        print(f"Completed {len(results)} runs; summary paths: {out / 'summaries.txt'}")
    elif args.action == "prepare-inputs":
        candidates = candidates_table(read_table(args.candidates), args.candidate_version)
        splits = splits_table(read_table(args.splits))
        known = pair_table(read_table(args.known_pairs), "known_pairs") if args.known_pairs else None
        unknown = pair_table(read_table(args.unknown_pairs), "unknown_pairs") if args.unknown_pairs else None
        for split in ("validation", "test"):
            resolve_filter(splits, split, mode=args.filter_mode, known_pairs=known, unknown_pairs=unknown)
        metadata = {"candidate_version": args.candidate_version, "data_version": args.data_version,
                    "data_kind": args.data_kind, "split_mode": args.split_mode, "endpoint": args.endpoint,
                    "default_filter": args.filter_mode, "provider_checksum_match": "external_export_not_verified",
                    **provenance({"candidates": args.candidates, "splits": args.splits,
                                  "known": args.known_pairs, "unknown": args.unknown_pairs}, argv)}
        out = fresh_directory(args.out_dir)
        write_bundle(out, candidates, splits, metadata=metadata, known=known, unknown=unknown)
        print(f"Prepared supplied {args.split_mode} split: {out}; source temporal/matching validity is not certified")
    elif args.action == "prepare-benchmark":
        if bool(args.scores) != bool(args.score_id_space):
            raise ValueError("--scores and --score-id-space must be supplied together")
        root = Path(args.benchmark_dir)
        stats_path = root / "stats.json"
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        package_version = stats.get("version")
        # benchmark_v1.2.1은 README 기준 v1.2와 같은 API/스키마(pairs/drugs/diseases
        # 재계산 + trial_evidence 추가뿐) — v1.2 어댑터를 그대로 쓰고
        # check_loader_parity가 실제 호환 여부를 검증한다.
        v12_family = {"benchmark_v1.2", "benchmark_v1.2.1"}
        if package_version not in ({"benchmark_v1.1"} | v12_family):
            raise ValueError("prepare-benchmark supports benchmark_v1.1 or benchmark_v1.2(.1)")
        paths = {name: root / "data" / f"{name}.parquet" for name in ("pairs", "drugs", "diseases")}
        if package_version in v12_family:
            paths.update({name: root / "data" / f"{name}.parquet" for name in ("primekg_treat_pairs", "ot2106_pairs")})
        if args.data_kind == "benchmark":
            prepared = load_v11_package(root, universe=args.universe, candidate_version=args.candidate_version, package_version=package_version)
            paths.update({"manifest": root / "manifest.csv", "checksums": root / "SHA256SUMS"})
        else:
            adapter = prepare_v12 if package_version in v12_family else prepare_v11
            prepared = adapter(**{name: read_table(path) for name, path in paths.items()},
                                   universe=args.universe, candidate_version=args.candidate_version)
        scores = normalize_v11_scores(read_table(args.scores), prepared, id_space=args.score_id_space) if args.scores else None
        paths.update({"stats": stats_path, "scores": args.scores})
        loader = root / "load_benchmark.py"
        if loader.is_file():
            paths["common_loader"] = loader  # Record source identity; do not execute unknown package code.
        metadata = {**prepared.metadata, "data_kind": args.data_kind, "package_stats": stats,
                    "data_version": package_version, "split_mode": "temporal", "endpoint": "any_phase",
                    "default_filter": prepared.metadata.get("default_filter", "historical"),
                    "common_loader_present": loader.is_file(), "score_input_id_space": args.score_id_space,
                    **provenance(paths, argv)}
        out = fresh_directory(args.out_dir)
        write_bundle(out, prepared.candidates, prepared.splits, metadata=metadata, known=prepared.known, unknown=prepared.unknown)
        if scores is not None:
            scores.to_parquet(out / "scores.parquet", index=False)
        print(f"{args.data_kind}: prepared {len(prepared.candidates)} candidate pairs; {out / 'preparation.json'} "
              "(see metadata for checksum and loader parity status; not protocol approval)")
    elif args.action == "check-inputs":
        out = fresh_directory(args.out_dir)
        report = check_inputs(candidates_path=args.candidates, splits_path=args.splits,
                              candidate_version=args.candidate_version, pairs_path=args.pairs, scores_path=args.scores)
        metadata = provenance({}, argv)
        metadata.pop("inputs")  # Preserve successful and failed load records collected by the checker.
        report.update({"data_kind": args.data_kind, **metadata})
        write_json(out / "input_checks.json", report)
        (out / "input_checks.md").write_text(render_check_report(report), encoding="utf-8")
        print(f"{report['status']}: {out / 'input_checks.json'} (input contract only)")
        if report["status"] == "failed":
            raise ValueError(f"Input checks failed; see {out / 'input_checks.md'}")
    elif args.action == "prepare-train":
        out = Path(args.out)
        if out.suffix != ".parquet":
            raise ValueError("--out must be a .parquet file")
        if out.exists():
            raise FileExistsError(out)
        splits = splits_table(read_table(args.splits), read_table(args.pairs) if args.pairs else None)
        train = splits.loc[splits["split"].eq("train")]
        out.parent.mkdir(parents=True, exist_ok=True)
        train.to_parquet(out, index=False)
        write_json(out.with_suffix(".provenance.json"), {"n_train_pairs": len(train),
                   **provenance({"splits": args.splits, "pairs": args.pairs}, argv)})
        print(f"Exported {len(train)} train positives to {out}")
    elif args.action == "baseline":
        candidates = read_table(args.candidates)
        if args.method == "popularity":
            if not args.train_pairs:
                raise ValueError("popularity requires --train-pairs (prepare-train first)")
            scores = popularity_scores(read_table(args.train_pairs), candidates, args.candidate_version)
        else:
            if args.train_pairs:
                raise ValueError("random does not use --train-pairs")
            scores = random_scores(candidates, args.seed, args.candidate_version)
        config = {"model": args.method, "condition": "baseline", "seed": args.seed,
                  "candidate_version": args.candidate_version, "n_scores": len(scores),
                  "uses_train_only": args.method == "popularity", "deterministic": args.method == "popularity",
                  **provenance({"candidates": args.candidates, "train_pairs": args.train_pairs}, argv)}
        out = fresh_directory(args.out_dir)
        scores.to_parquet(out / "scores.parquet", index=False)
        (out / "config.yaml").write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True), encoding="utf-8")
        print(f"Scored {len(scores)} candidate pairs: {out / 'scores.parquet'}")
    elif args.action == "evaluate":
        if args.registry and args.data_kind != "benchmark":
            raise ValueError("Fixture runs cannot be added to the research run registry")
        result = evaluate(read_table(args.scores), read_table(args.candidates), read_table(args.splits),
                          split=args.split, candidate_version=args.candidate_version, ks=args.ks,
                          pairs=read_table(args.pairs) if args.pairs else None, protocol_profile=args.protocol_profile,
                          filter_mode=args.filter_mode, split_mode=args.split_mode,
                          known_pairs=read_table(args.known_pairs) if args.known_pairs else None,
                          unknown_pairs=read_table(args.unknown_pairs) if args.unknown_pairs else None)
        result.summary.update({"run_id": args.run_id, "model": args.model, "condition": args.condition,
                               "seed": args.seed, "data_version": args.data_version, "data_kind": args.data_kind,
                               "endpoint": args.endpoint,
                               "status": "completed", **provenance({"scores": args.scores, "candidates": args.candidates,
                                                                     "splits": args.splits, "pairs": args.pairs,
                                                                     "known": args.known_pairs, "unknown": args.unknown_pairs}, argv)})
        out = fresh_directory(args.out_dir)
        result.per_disease.to_csv(out / "per_disease.csv", index=False)
        result.topk.to_parquet(out / "topk.parquet", index=False)
        result.positive_ranks.to_parquet(out / "positive_ranks.parquet", index=False)
        result.summary["outputs"] = {name: {"file": name, "sha256": file_hash(out / name)}
                                     for name in ("per_disease.csv", "topk.parquet", "positive_ranks.parquet")}
        write_json(out / "summary.json", result.summary)
        if args.registry:
            append_registry(Path(args.registry), result.summary, out / "summary.json")
        print(f"{args.data_kind}: evaluated {result.summary['coverage']['n_evaluated_diseases']} diseases; {out / 'summary.json'}")
    elif args.action == "summarize":
        summaries = [json.loads(Path(path).read_text(encoding="utf-8")) for path in args.summaries]
        per_seed, comparison = comparison_tables(summaries, args.expected_seeds)
        out = fresh_directory(args.out_dir)
        per_seed.to_csv(out / "per_seed.csv", index=False)
        comparison.to_csv(out / "comparison.csv", index=False)
        write_json(out / "provenance.json", provenance({str(i): p for i, p in enumerate(args.summaries)}, argv))
        print(f"Compared {len(summaries)} {summaries[0]['data_kind']} runs: {out / 'comparison.csv'}")
    else:
        run_demo(args.out_dir)


def run_export(args, argv: list[str]) -> None:
    """Compose the existing adapter and evaluator; never train or alter a model."""
    config = yaml.safe_load(Path(args.run_config).read_text(encoding="utf-8"))
    if not isinstance(config, dict):
        raise ValueError("run config must be a YAML mapping")
    metadata = {key: config.get(key) for key in ("run_id", "data_version", "candidate_version", "code_hash")}
    metadata["model"] = config.get("encoder", config.get("model"))
    for name, value in metadata.items():
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise ValueError(f"run config requires a nonempty string for {name} (model or encoder)")
    if "encoder" in config and "model" in config and config["encoder"] != config["model"]:
        raise ValueError("run config encoder and model disagree")
    seed = config.get("seed")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("run config seed must be a nonnegative integer")
    split_mode = config.get("split_mode", "temporal")
    if split_mode not in {"temporal", "random_matched"}:
        raise ValueError("run config split_mode must be temporal or random_matched")
    if args.benchmark_dir and split_mode != "temporal":
        raise ValueError("random_matched requires --prepared-dir with the actual split, not the temporal package")
    if args.benchmark_dir and args.data_kind == "benchmark":
        package_version = json.loads((Path(args.benchmark_dir) / "stats.json").read_text())["version"]
        allowed_versions = {package_version}
        if package_version == "benchmark_v1.1":
            allowed_versions.add("benchmark_v1.1_20261027")
        if metadata["data_version"] not in allowed_versions:
            raise ValueError("run config data_version disagrees with package version")
    if "condition" in config and config["condition"] != args.condition:
        raise ValueError("--condition disagrees with run config")
    if "N0_temporary" in str(config.get("sampler", "")) and args.condition != "N0_temporary":
        raise ValueError("Temporary sampler scores require --condition N0_temporary, separate from official N0")
    metadata.update({"seed": seed, "condition": args.condition, "sampler": config.get("sampler"), "split_mode": split_mode})
    metadata["training_code_hash"] = metadata.pop("code_hash")
    evidence = provenance({"model_config": args.run_config, "raw_scores": args.scores}, argv)
    out = fresh_directory(args.out_dir)
    (out / "model_config.yaml").write_bytes(Path(args.run_config).read_bytes())
    manifest = {"status": "started", "data_kind": args.data_kind, "model_run": metadata,
                "protocol_profile": args.protocol_profile, **evidence}
    write_json(out / "run_manifest.json", manifest)
    parser = build_parser()
    def execute(command):
        command = list(map(str, command))
        run(parser.parse_args(command), command)
    try:
        if args.prepared_dir:
            inputs = Path(args.prepared_dir)
            prepared, tables = load_bundle(inputs)
            for key, value in {"candidate_version": metadata["candidate_version"], "data_version": metadata["data_version"],
                               "data_kind": args.data_kind, "split_mode": split_mode}.items():
                if prepared.get(key) != value:
                    raise ValueError(f"Prepared split and run disagree on {key}")
            if args.score_id_space != "index":
                raise ValueError("--prepared-dir requires canonical index scores; use package adapter for source-ID mapping")
            raw = read_table(args.scores)
            if set(["disease_index", "drug_index"]) & set(raw.columns):
                if set(PAIR) & set(raw.columns):
                    raise ValueError("Ambiguous score ID columns")
                raw = raw.rename(columns={"disease_index": "disease_id", "drug_index": "drug_id"})
            raw = identifiers(raw, PAIR, "scores")
            for column in PAIR:
                if not raw[column].str.fullmatch(r"0|[1-9][0-9]*").all():
                    raise ValueError("index scores require canonical PrimeKG indices")
            scores = scored_candidates(raw, tables["candidates"], metadata["candidate_version"])
            scores_path = out / "scores.parquet"
            scores.to_parquet(scores_path, index=False)
        else:
            inputs = out / "inputs"
            execute(["prepare-benchmark", "--benchmark-dir", args.benchmark_dir,
                     "--candidate-version", metadata["candidate_version"], "--universe", args.universe,
                     "--data-kind", args.data_kind, "--scores", args.scores, "--score-id-space", args.score_id_space,
                     "--out-dir", inputs])
            prepared, tables = load_bundle(inputs)
            scores_path = inputs / "scores.parquet"
        if "endpoint" in config and config["endpoint"] != prepared["endpoint"]:
            raise ValueError("run config endpoint disagrees with prepared endpoint")
        modes = list(dict.fromkeys(args.filters or prepared.get("supported_filters", [prepared["default_filter"]])))
        summaries = []
        for mode in modes:
            for split in dict.fromkeys(args.splits):
                destination = out / split if modes == ["historical"] else out / mode.replace("+", "_") / split
                command = ["evaluate", "--scores", scores_path, "--candidates", inputs / "candidates.parquet",
                           "--splits", inputs / "splits.parquet", "--candidate-version", metadata["candidate_version"],
                           "--data-version", metadata["data_version"], "--run-id", metadata["run_id"], "--model", metadata["model"],
                           "--condition", args.condition, "--seed", seed, "--split", split, "--data-kind", args.data_kind,
                           "--split-mode", split_mode, "--endpoint", prepared["endpoint"], "--filter-mode", mode,
                           "--protocol-profile", args.protocol_profile, "--out-dir", destination]
                for name in ("known_pairs", "unknown_pairs"):
                    if name in tables:
                        command += ["--" + name.replace("_", "-"), inputs / f"{name}.parquet"]
                execute(command)
                path = destination / "summary.json"
                summary = json.loads(path.read_text())
                summary["model_run"] = metadata
                summary["inputs"].update(evidence["inputs"])
                summary["inputs"]["preparation"] = {"path": str((inputs / "preparation.json").resolve()),
                                                       "sha256": file_hash(inputs / "preparation.json")}
                summary["provider_checks"] = {k: prepared.get(k) for k in ("provider_checksum_match", "common_loader_parity")}
                write_json(path, summary)
                summaries.append(str(path.resolve()))
        manifest.update({"status": "completed", "summaries": summaries})
    except (ValueError, OSError, KeyError) as exc:
        manifest.update({"status": "failed", "failure_reason": str(exc)})
        write_json(out / "run_manifest.json", manifest)
        raise
    write_json(out / "run_manifest.json", manifest)
    print(f"{args.data_kind}: model export evaluated; {out / 'run_manifest.json'}")


def run_demo(out_dir: str) -> None:
    """Small fixture exercises ties, filtering, warm/cold, and candidate coverage."""
    out = fresh_directory(out_dir)
    (out / "FIXTURE_ONLY.txt").write_text("Synthetic code validation only. Not a research result.\n", encoding="utf-8")
    candidates = pd.DataFrame([(d, r) for d in ("warm", "cold", "no_positive") for r in ("1", "2", "3", "4", "5")], columns=PAIR)
    candidates["candidate_version"] = "fixture-candidates-v1"
    splits = pd.DataFrame([("warm", "1", "train"), ("history", "2", "train"),
                           ("warm", "2", "validation"), ("cold", "5", "validation"),
                           ("warm", "3", "test"), ("warm", "4", "test"),
                           ("cold", "1", "test"), ("cold", "99", "test"),
                           ("outside_disease", "1", "test")], columns=PAIR + ["split"])
    candidates.to_parquet(out / "candidates.parquet", index=False)
    splits.to_parquet(out / "splits.parquet", index=False)
    commands = [["prepare-train", "--splits", str(out / "splits.parquet"), "--out", str(out / "train_pairs.parquet")]]
    summaries = []
    for method in ("popularity", "random"):
        for seed in (0, 1, 2):
            run_id = f"fixture_{method}_s{seed}"
            run_dir = out / run_id
            command = ["baseline", "--method", method, "--candidates", str(out / "candidates.parquet"),
                       "--candidate-version", "fixture-candidates-v1", "--seed", str(seed), "--out-dir", str(run_dir)]
            if method == "popularity":
                command += ["--train-pairs", str(out / "train_pairs.parquet")]
            commands.append(command)
            commands.append(["evaluate", "--scores", str(run_dir / "scores.parquet"),
                             "--candidates", str(out / "candidates.parquet"), "--splits", str(out / "splits.parquet"),
                             "--split", "test", "--candidate-version", "fixture-candidates-v1", "--data-version", "fixture-v1",
                             "--run-id", run_id, "--model", method, "--condition", "baseline", "--seed", str(seed),
                             "--data-kind", "fixture", "--ks", "1", "2", "10", "20", "50", "--out-dir", str(run_dir / "evaluation")])
            summaries.append(str(run_dir / "evaluation" / "summary.json"))
    commands.append(["summarize", "--summaries", *summaries, "--out-dir", str(out / "comparison")])
    parser = build_parser()
    for command in commands:
        run(parser.parse_args(command), command)
    print("FIXTURE ONLY: repeated popularity seeds are identical; they are not independent evidence.")


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        run(args, argv)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(2, f"evaluation: {exc}\n")
    return 0
