"""Explicit, positive-only input contract for the shared evaluator."""

from __future__ import annotations

import hashlib
import math
from numbers import Integral
from pathlib import Path

import pandas as pd

PAIR = ["disease_id", "drug_id"]


def read_table(path: str | Path) -> pd.DataFrame:
    path = Path(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    if path.suffix in {".csv", ".tsv"}:
        # Preserve identifiers such as '001' and 'NA' exactly.
        return pd.read_csv(path, sep="\t" if path.suffix == ".tsv" else ",",
                           dtype=str, keep_default_na=False)
    raise ValueError(f"Unsupported table format: {path}; use parquet, csv, or tsv")


def require(frame: pd.DataFrame, columns: list[str], name: str) -> None:
    missing = sorted(set(columns) - set(frame.columns))
    if missing:
        raise ValueError(f"{name}: missing columns {missing}")


def identifiers(frame: pd.DataFrame, columns: list[str], name: str) -> pd.DataFrame:
    require(frame, columns, name)
    frame = frame.copy()
    for column in columns:
        def convert(value):
            if isinstance(value, str) and value and value == value.strip():
                return value
            if isinstance(value, Integral) and not isinstance(value, bool):
                return str(value)
            raise ValueError(f"{name}.{column}: IDs must be nonempty strings or integers; got {value!r}")
        frame[column] = frame[column].map(convert).astype(str)
    return frame


def unique(frame: pd.DataFrame, keys: list[str], name: str) -> None:
    duplicate = frame.duplicated(keys, keep=False)
    if duplicate.any():
        example = frame.loc[duplicate, keys].head(3).to_dict("records")
        raise ValueError(f"{name}: duplicate/conflicting keys {example}")


def positive_only(frame: pd.DataFrame, name: str) -> None:
    if "label_state" in frame and not frame["label_state"].eq("positive").fillna(False).all():
        raise ValueError(f"{name}: only label_state='positive' is accepted")
    if "label" in frame:
        label = pd.to_numeric(frame["label"], errors="coerce")
        if not label.eq(1).fillna(False).all():
            raise ValueError(f"{name}: only label=1 is accepted")


def candidates_table(frame: pd.DataFrame, version: str) -> pd.DataFrame:
    if not isinstance(version, str) or not version.strip() or version != version.strip():
        raise ValueError("candidate_version must be a nonempty, trimmed string")
    frame = identifiers(frame, PAIR, "candidates")
    if frame.empty:
        raise ValueError("candidates must contain at least one pair")
    unique(frame, PAIR, "candidates")
    check_version(frame, version, "candidates")
    frame["candidate_version"] = version
    return frame[PAIR + ["candidate_version"]]


def check_version(frame: pd.DataFrame, version: str, name: str) -> None:
    if "candidate_version" in frame and not frame["candidate_version"].eq(version).fillna(False).all():
        raise ValueError(f"{name}: candidate_version does not match {version!r}")


def scored_candidates(scores: pd.DataFrame, candidates: pd.DataFrame, version: str) -> pd.DataFrame:
    """Validate scores against a normalized candidate table; shared by audit and evaluation."""
    scores = identifiers(scores, PAIR, "scores")
    require(scores, ["score"], "scores")
    unique(scores, PAIR, "scores")
    check_version(scores, version, "scores")
    scores["score"] = pd.to_numeric(scores["score"], errors="coerce")
    if scores["score"].isna().any() or not scores["score"].map(math.isfinite).all():
        raise ValueError("scores: all score values must be finite numbers")
    scored = candidates.merge(scores[PAIR + ["score"]], on=PAIR, how="outer",
                              validate="one_to_one", indicator=True)
    counts = scored["_merge"].value_counts()
    if counts.get("left_only", 0) or counts.get("right_only", 0):
        raise ValueError(f"scores must exactly cover candidates: missing={counts.get('left_only', 0)}, "
                         f"extra={counts.get('right_only', 0)} (including filtered pairs)")
    return scored.drop(columns="_merge")


def splits_table(frame: pd.DataFrame, pairs: pd.DataFrame | None = None) -> pd.DataFrame:
    """Accept resolved IDs or resolve pair_id through an explicit pairs table."""
    require(frame, ["split"], "splits")
    positive_only(frame, "splits")
    frame = frame.copy()
    if not set(PAIR).issubset(frame.columns):
        if set(PAIR) & set(frame.columns):
            raise ValueError("splits: provide both disease_id and drug_id, or neither")
        if pairs is None:
            raise ValueError("splits with pair_id require --pairs / pairs= to resolve IDs")
        frame = identifiers(frame, ["pair_id"], "splits")
        pairs = identifiers(pairs, ["pair_id"] + PAIR, "pairs")
        unique(pairs, ["pair_id"], "pairs")
        # Validate the referenced labels even when splits also has label columns.
        # Unreferenced unlabeled pairs may legitimately exist in the pair catalog.
        positive_only(pairs.loc[pairs["pair_id"].isin(frame["pair_id"])], "referenced pairs")
        extra = [c for c in ("label_state", "label") if c in pairs and c not in frame]
        frame = frame.merge(pairs[["pair_id"] + PAIR + extra], on="pair_id",
                            how="left", validate="many_to_one", indicator=True)
        if not frame["_merge"].eq("both").all():
            raise ValueError("splits: pair_id missing from pairs table")
        frame = frame.drop(columns="_merge")
        positive_only(frame, "resolved splits")
    frame = identifiers(frame, PAIR, "splits")
    frame["split"] = frame["split"].replace({"val": "validation"})
    if not frame["split"].isin(["train", "validation", "test"]).all():
        raise ValueError("splits: allowed split values are train, validation (or val), test")
    # A first-evidence pair may occur only once, including across time windows.
    unique(frame, PAIR, "splits")
    return frame[PAIR + ["split"]]


def train_table(frame: pd.DataFrame) -> pd.DataFrame:
    positive_only(frame, "train_pairs")
    if "split" in frame and not frame["split"].eq("train").fillna(False).all():
        raise ValueError("train_pairs contains held-out rows; export a train-only file first")
    frame = identifiers(frame, PAIR, "train_pairs")
    unique(frame, PAIR, "train_pairs")
    return frame[PAIR]


def table_hash(frame: pd.DataFrame, columns: list[str]) -> str:
    """Row-order-independent SHA-256 of the normalized evaluation contract."""
    canonical = frame[columns].sort_values(columns).to_csv(index=False, lineterminator="\n")
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def file_hash(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()
