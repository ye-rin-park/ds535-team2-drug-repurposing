"""Explicit pair-level filters. Unknown pairs are never training positives."""

import pandas as pd

from .schema import PAIR, identifiers, unique

FILTER_MODES = ("historical", "known+unknown", "known", "none")


def pair_table(frame, name):
    if frame is None:
        return pd.DataFrame(columns=PAIR, dtype=str)
    frame = identifiers(frame, PAIR, name)
    unique(frame, PAIR, name)
    return frame[PAIR]


def resolve_filter(splits, split, *, mode="historical", known_pairs=None, unknown_pairs=None):
    if mode not in FILTER_MODES:
        raise ValueError(f"filter mode must be one of {FILTER_MODES}")
    if mode in {"known", "known+unknown"} and known_pairs is None:
        raise ValueError("Explicit known_pairs required for known filters (empty table is allowed)")
    if mode == "known+unknown" and unknown_pairs is None:
        raise ValueError("Explicit unknown_pairs required for primary filter (empty table is allowed)")
    known = pair_table(known_pairs, "known_pairs")
    unknown = pair_table(unknown_pairs, "unknown_pairs")
    if len(unknown.merge(splits[PAIR], on=PAIR)):
        raise ValueError("Unknown pairs overlap train/validation/test positives")
    # known/unknown overlap is tolerated, not an error: a pair can be in a static
    # legacy "known" snapshot (e.g. an older OT snapshot) while the package's own,
    # more careful per-pair review separately marks it unknown (benchmark_v1.2+:
    # evaluation.benchmark.prepare_v12). Either way it is filtered from the ranking
    # once below (drop_duplicates), so this never changes the resulting filter set.
    past = ["train"] if split == "validation" else ["train", "validation"]
    historical = splits.loc[splits.split.isin(past), PAIR]
    if mode == "historical":
        if known_pairs is not None or unknown_pairs is not None:
            raise ValueError("historical filter cannot silently ignore supplied Known/Unknown tables")
        filtered = historical
    elif mode == "none":
        filtered = pd.DataFrame(columns=PAIR, dtype=str)
    else:
        frames = [historical, known] + ([unknown] if mode == "known+unknown" else [])
        filtered = pd.concat(frames, ignore_index=True).drop_duplicates(PAIR)
    target = splits.loc[splits.split.eq(split), PAIR]
    if len(filtered.merge(target, on=PAIR)):
        raise ValueError("Evaluation filter overlaps target positives; fix the supplied labels/filter")
    return filtered.reset_index(drop=True)
