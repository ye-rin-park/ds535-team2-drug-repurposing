"""Normalize the published v1.1 tables without rebuilding labels or cutoffs.

This is a table-format adapter, not a replacement for load_benchmark.py.
Parity with that package's loader must be checked when the package is received.
The primary endpoint includes undated train positives as supplied by the provider.
"""

from __future__ import annotations

from dataclasses import dataclass
import importlib.util
from pathlib import Path

import pandas as pd

from .schema import (PAIR, candidates_table, identifiers, positive_only, require,
                     scored_candidates, splits_table, unique, file_hash)


@dataclass
class PreparedBenchmark:
    candidates: pd.DataFrame
    splits: pd.DataFrame
    drugs: pd.DataFrame
    diseases: pd.DataFrame
    metadata: dict


def _indices(frame: pd.DataFrame, columns: list[str], name: str) -> pd.DataFrame:
    frame = identifiers(frame, columns, name)
    for column in columns:
        if not frame[column].str.fullmatch(r"0|[1-9][0-9]*").all():
            raise ValueError(f"{name}.{column}: expected nonnegative canonical PrimeKG node indices")
    return frame


def _flag(frame: pd.DataFrame, column: str, name: str) -> pd.Series:
    require(frame, [column], name)
    values = frame[column]
    if values.isna().any() or not values.isin([True, False, 0, 1]).all():
        raise ValueError(f"{name}.{column}: expected boolean or 0/1 flags, without nulls")
    return values.astype(bool)


def prepare_v11(pairs: pd.DataFrame, drugs: pd.DataFrame, diseases: pd.DataFrame,
                *, universe: str, candidate_version: str) -> PreparedBenchmark:
    """Use provider flags and split values; output IDs are always global node indices.

    Candidates cover the union of val/test query diseases, matching the score export
    described in the handoff. Out-of-C2 positives remain in splits for coverage.
    """
    if universe not in {"C1", "C2"}:
        raise ValueError("universe must be C1 or C2")
    maps = {}
    for kind, table in (("drug", drugs), ("disease", diseases)):
        table = _indices(table, [f"{kind}_index"], f"{kind}s")
        table = identifiers(table, [f"{kind}_id"], f"{kind}s")
        unique(table, [f"{kind}_index"], f"{kind}s")
        maps[kind] = table
    drugs, diseases = maps["drug"], maps["disease"]

    require(pairs, ["split", "undated"], "pairs")
    positive_only(pairs, "pairs")
    pairs = _indices(pairs, ["disease_index", "drug_index"], "pairs")
    pairs = identifiers(pairs, PAIR, "pairs")
    undated = _flag(pairs, "undated", "pairs")
    if (undated & ~pairs["split"].eq("train")).any():
        raise ValueError("pairs: undated positives must remain in train for this primary endpoint")
    for kind, table in maps.items():
        expected = pairs[f"{kind}_index"].map(table.set_index(f"{kind}_index")[f"{kind}_id"])
        if expected.isna().any() or not expected.eq(pairs[f"{kind}_id"]).all():
            raise ValueError(f"pairs: {kind}_index / {kind}_id mapping disagrees with {kind}s table")

    normalized = pairs[["disease_index", "drug_index", "split"]].rename(
        columns={"disease_index": "disease_id", "drug_index": "drug_id"})
    splits = splits_table(normalized)
    if set(splits["split"]) != {"train", "validation", "test"}:
        raise ValueError("pairs: primary endpoint must contain train, val and test")

    query_flags = {}
    for name, split in (("val", "validation"), ("test", "test")):
        flag = _flag(diseases, f"{name}_query", "diseases")
        queries = set(diseases.loc[flag, "disease_index"])
        targets = set(splits.loc[splits["split"].eq(split), "disease_id"])
        if queries != targets:
            raise ValueError(f"diseases.{name}_query disagrees with pairs.split; "
                             f"missing_queries={len(targets - queries)}, extra_queries={len(queries - targets)}")
        query_flags[name] = flag
    warm = _flag(diseases, "warm", "diseases")
    train_diseases = set(splits.loc[splits["split"].eq("train"), "disease_id"])
    if not warm.eq(diseases["disease_index"].isin(train_diseases)).all():
        raise ValueError("diseases.warm disagrees with supplied train positives (including undated)")

    eligible_drugs = drugs.loc[_flag(drugs, f"in_{universe}", "drugs"), ["drug_index"]]
    query_diseases = diseases.loc[query_flags["val"] | query_flags["test"], ["disease_index"]]
    candidates = query_diseases.merge(eligible_drugs, how="cross").rename(
        columns={"disease_index": "disease_id", "drug_index": "drug_id"})
    candidates = candidates_table(candidates, candidate_version)
    metadata = {
        "adapter_version": "benchmark-v1.1-tables-v1", "universe": universe,
        "candidate_version": candidate_version, "canonical_id_space": "primekg_node_index",
        "endpoint": "primary_pairs.split", "include_undated_train": True,
        "n_undated_train": int(undated.sum()),
        "n_candidate_drugs": len(eligible_drugs), "n_query_diseases_union": len(query_diseases),
        "n_candidate_pairs": len(candidates),
        "split_pair_counts": {str(k): int(v) for k, v in splits["split"].value_counts().items()},
        "query_counts": {k: int(v.sum()) for k, v in query_flags.items()},
        "common_loader_parity": "not_verified",
        "provider_checksum_match": "not_verified",
        "limitations": ["Uses provider split/candidate/query flags; does not recreate temporal splits.",
                        "Package load_benchmark.py parity and provider checksum verification remain required.",
                        "Phase 2+ and exclude-undated sensitivity need separate provider exports."],
    }
    return PreparedBenchmark(candidates, splits, drugs, diseases, metadata)


def normalize_v11_scores(scores: pd.DataFrame, benchmark: PreparedBenchmark,
                         *, id_space: str) -> pd.DataFrame:
    """Require explicit index vs source-ID interpretation, even for numeric IDs."""
    if id_space not in {"index", "source-id"}:
        raise ValueError("score id_space must explicitly be index or source-id")
    index_columns = ["disease_index", "drug_index"]
    if set(index_columns) & set(scores.columns):
        if id_space != "index" or set(PAIR) & set(scores.columns):
            raise ValueError("scores: index columns require id_space=index and only one ID column pair")
        require(scores, index_columns, "scores")
        scores = scores.rename(columns=dict(zip(index_columns, PAIR)))
    scores = identifiers(scores, PAIR, "scores")
    for kind, table in (("drug", benchmark.drugs), ("disease", benchmark.diseases)):
        column, index = f"{kind}_id", f"{kind}_index"
        if id_space == "source-id":
            unique(table, [column], f"{kind}s source-ID mapping")
            mapped = scores[column].map(table.set_index(column)[index])
            if mapped.isna().any():
                raise ValueError(f"scores: unknown {kind} source IDs")
            scores[column] = mapped
        elif not scores[column].isin(table[index]).all():
            raise ValueError(f"scores: unknown {kind} node indices")
    # Reuse the same coverage/finite/version checks as the final evaluator.
    return scored_candidates(scores, benchmark.candidates, benchmark.metadata["candidate_version"])


def check_loader_parity(prepared: PreparedBenchmark, loader) -> dict:
    """Compare every query's target and filter sets with the provider's public API."""
    universe = prepared.metadata["universe"]
    if set(map(str, loader.candidates(universe))) != set(prepared.candidates.drug_id):
        raise ValueError("common loader candidates disagree with prepared candidates")
    train = loader.train_positives()
    actual = set(zip(train.disease_index.map(str), train.drug_index.map(str)))
    expected_train = prepared.splits.loc[prepared.splits.split.eq("train")]
    if actual != set(expected_train[PAIR].itertuples(index=False, name=None)):
        raise ValueError("common loader train positives disagree with prepared splits")
    counts = {}
    for name, split, past in (("val", "validation", ["train"]), ("test", "test", ["train", "validation"])):
        targets = {d: set(g.drug_id) for d, g in prepared.splits.loc[prepared.splits.split.eq(split)].groupby("disease_id")}
        known = {d: set(g.drug_id) for d, g in prepared.splits.loc[prepared.splits.split.isin(past)].groupby("disease_id")}
        actual = {str(d): (set(map(str, pos)), set(map(str, filt)))
                  for d, (pos, filt) in loader.eval_queries(name).items()}
        expected = {d: (pos, known.get(d, set())) for d, pos in targets.items()}
        if actual != expected:
            raise ValueError(f"common loader {name} query/positive/filter sets disagree with prepared splits")
        counts[name] = len(actual)
    return {"status": "pass", "query_counts": counts, "n_train_pairs": len(expected_train)}


def load_v11_package(root: str | Path, *, universe: str, candidate_version: str) -> PreparedBenchmark:
    """Import the inspected provider loader and verify package bytes and input parity.

    Only use a package whose load_benchmark.py source has been reviewed. The loader
    executes as Python code; its identity is included in CLI provenance.
    """
    root = Path(root).resolve()
    records = {}
    for line in (root / "SHA256SUMS").read_text().splitlines():
        if not line.strip():
            continue
        digest, relative = line.split(maxsplit=1)
        relative = relative.lstrip("*")
        path = (root / relative).resolve()
        if not path.is_relative_to(root) or file_hash(path) != digest:
            raise ValueError(f"Provider checksum mismatch or invalid path: {relative}")
        records[relative] = digest
    for name in ("pairs", "drugs", "diseases"):
        if f"data/{name}.parquet" not in records:
            raise ValueError(f"SHA256SUMS does not cover required table {name}")
    spec = importlib.util.spec_from_file_location("team_benchmark_v11", root / "load_benchmark.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not module.verify():
        raise ValueError("Provider manifest verification failed")
    prepared = prepare_v11(module.load("pairs"), module.load("drugs"), module.load("diseases"),
                           universe=universe, candidate_version=candidate_version)
    prepared.metadata.update({"common_loader_parity": check_loader_parity(prepared, module),
                              "provider_checksum_match": {"status": "pass", "n_files": len(records), "sha256": records}})
    prepared.metadata["limitations"] = ["Checksums and loader agreement do not establish temporal validity or protocol approval.",
                                        "Phase 2+ and exclude-undated sensitivity need separate provider exports."]
    return prepared
