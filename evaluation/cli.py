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
from .benchmark import load_v11_package, normalize_v11_scores, prepare_v11
from .checks import check_inputs, render_check_report
from .ranking import evaluate
from .reporting import append_registry, comparison_tables, write_json
from .schema import PAIR, file_hash, read_table, splits_table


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
            "evaluator_source_sha256": source_hash(["ranking.py", "metrics.py", "schema.py"]),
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
    parser = argparse.ArgumentParser(description="Team 2 shared ranking evaluation (draft protocol)")
    sub = parser.add_subparsers(dest="action", required=True)
    prepare = sub.add_parser("prepare-benchmark", help="Adapt provider v1.1 tables to the shared evaluator")
    for name in ("benchmark-dir", "candidate-version", "out-dir"):
        prepare.add_argument(f"--{name}", required=True)
    prepare.add_argument("--universe", choices=["C1", "C2"], default="C2")
    prepare.add_argument("--data-kind", choices=["fixture", "benchmark"], required=True)
    prepare.add_argument("--scores", help="Optional score export to normalize and validate")
    prepare.add_argument("--score-id-space", choices=["index", "source-id"],
                         help="Required with --scores; never inferred from numeric-looking IDs")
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
    evaluation.add_argument("--protocol-profile", choices=["chanhyeok-draft", "v1.1-rc"], default="chanhyeok-draft")
    evaluation.add_argument("--data-kind", choices=["fixture", "benchmark"], required=True)
    evaluation.add_argument("--registry", help="Optional CSV registry; only real benchmark evaluations")

    summary = sub.add_parser("summarize", help="Compare compatible runs, including missing seed status")
    summary.add_argument("--summaries", nargs="+", required=True)
    summary.add_argument("--expected-seeds", type=nonnegative, nargs="+", default=[0, 1, 2])
    summary.add_argument("--out-dir", required=True)

    demo = sub.add_parser("demo", help="Synthetic end-to-end check; never a research result")
    demo.add_argument("--out-dir", default="runs/evaluation_demo")
    return parser


def run(args, argv: list[str]) -> None:
    if args.action == "prepare-benchmark":
        if bool(args.scores) != bool(args.score_id_space):
            raise ValueError("--scores and --score-id-space must be supplied together")
        root = Path(args.benchmark_dir)
        stats_path = root / "stats.json"
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        if stats.get("version") != "benchmark_v1.1":
            raise ValueError("prepare-benchmark supports stats.version='benchmark_v1.1' only")
        paths = {name: root / "data" / f"{name}.parquet" for name in ("pairs", "drugs", "diseases")}
        if args.data_kind == "benchmark":
            prepared = load_v11_package(root, universe=args.universe, candidate_version=args.candidate_version)
            paths.update({"manifest": root / "manifest.csv", "checksums": root / "SHA256SUMS"})
        else:
            prepared = prepare_v11(**{name: read_table(path) for name, path in paths.items()},
                                   universe=args.universe, candidate_version=args.candidate_version)
        scores = normalize_v11_scores(read_table(args.scores), prepared, id_space=args.score_id_space) if args.scores else None
        paths.update({"stats": stats_path, "scores": args.scores})
        loader = root / "load_benchmark.py"
        if loader.is_file():
            paths["common_loader"] = loader  # Record source identity; do not execute unknown package code.
        metadata = {**prepared.metadata, "data_kind": args.data_kind, "package_stats": stats,
                    "common_loader_present": loader.is_file(), "score_input_id_space": args.score_id_space,
                    **provenance(paths, argv)}
        out = fresh_directory(args.out_dir)
        prepared.candidates.to_parquet(out / "candidates.parquet", index=False)
        prepared.splits.to_parquet(out / "splits.parquet", index=False)
        prepared.splits.loc[prepared.splits["split"].eq("train")].to_parquet(out / "train_pairs.parquet", index=False)
        if scores is not None:
            scores.to_parquet(out / "scores.parquet", index=False)
        write_json(out / "preparation.json", metadata)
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
                          pairs=read_table(args.pairs) if args.pairs else None, protocol_profile=args.protocol_profile)
        result.summary.update({"run_id": args.run_id, "model": args.model, "condition": args.condition,
                               "seed": args.seed, "data_version": args.data_version, "data_kind": args.data_kind,
                               "status": "completed", **provenance({"scores": args.scores, "candidates": args.candidates,
                                                                     "splits": args.splits, "pairs": args.pairs}, argv)})
        out = fresh_directory(args.out_dir)
        result.per_disease.to_csv(out / "per_disease.csv", index=False)
        result.topk.to_parquet(out / "topk.parquet", index=False)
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


def run_demo(out_dir: str) -> None:
    """Small fixture exercises ties, filtering, warm/cold, and candidate coverage."""
    out = fresh_directory(out_dir)
    (out / "FIXTURE_ONLY.txt").write_text("Synthetic code validation only. Not a research result.\n", encoding="utf-8")
    candidates = pd.DataFrame([(d, r) for d in ("warm", "cold", "no_positive") for r in ("A", "B", "C", "D", "E")], columns=PAIR)
    candidates["candidate_version"] = "fixture-candidates-v1"
    splits = pd.DataFrame([("warm", "A", "train"), ("history", "B", "train"),
                           ("warm", "B", "validation"), ("cold", "E", "validation"),
                           ("warm", "C", "test"), ("warm", "D", "test"),
                           ("cold", "A", "test"), ("cold", "OUTSIDE", "test"),
                           ("outside_disease", "A", "test")], columns=PAIR + ["split"])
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
