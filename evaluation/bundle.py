"""Versioned, integrity-checked exports for externally defined splits/endpoints."""

import json
from pathlib import Path

from .filters import pair_table, resolve_filter
from .schema import PAIR, candidates_table, file_hash, read_table, splits_table
from .reporting import write_json


def write_bundle(out, candidates, splits, *, metadata, known=None, unknown=None):
    out = Path(out)
    files = {"candidates": candidates, "splits": splits,
             "train_pairs": splits.loc[splits.split.eq("train")]}
    if known is not None:
        files["known_pairs"] = known
    if unknown is not None:
        files["unknown_pairs"] = unknown
    for name, table in files.items():
        table.to_parquet(out / f"{name}.parquet", index=False)
    metadata = {**metadata, "bundle_schema": 1,
                "artifacts": {name: {"file": f"{name}.parquet", "sha256": file_hash(out / f"{name}.parquet")}
                              for name in files}}
    write_json(out / "preparation.json", metadata)
    return metadata


def load_bundle(root):
    root = Path(root).resolve()
    metadata = json.loads((root / "preparation.json").read_text())
    if metadata.get("bundle_schema") != 1:
        raise ValueError("Prepared input bundle needs bundle_schema=1; regenerate with prepare-inputs/prepare-benchmark")
    tables = {}
    for name, entry in metadata["artifacts"].items():
        path = (root / entry["file"]).resolve()
        if not path.is_relative_to(root) or file_hash(path) != entry["sha256"]:
            raise ValueError(f"Prepared bundle checksum mismatch: {name}")
        tables[name] = read_table(path)
    candidates = candidates_table(tables["candidates"], metadata["candidate_version"])
    splits = splits_table(tables["splits"])
    expected = splits.loc[splits.split.eq("train"), PAIR]
    train = pair_table(tables["train_pairs"], "train_pairs")
    if set(map(tuple, train.to_numpy())) != set(map(tuple, expected.to_numpy())):
        raise ValueError("Prepared bundle train export disagrees with splits")
    for split in ("validation", "test"):
        resolve_filter(splits, split, mode=metadata["default_filter"],
                       known_pairs=tables.get("known_pairs"), unknown_pairs=tables.get("unknown_pairs"))
    return metadata, tables
