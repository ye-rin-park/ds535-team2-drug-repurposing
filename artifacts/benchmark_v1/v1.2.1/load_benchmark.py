"""Benchmark v1.2.1 loader (frozen 2026-11-13) — same API as v1.2, plus flag-based sensitivity filters (exclude_flags).

    import load_benchmark as bm
    bm.verify()                                   # sha256 vs manifest.csv
    pairs = bm.load("pairs")
    pos = bm.train_positives()                    # training labels (status == known)
    pool = bm.unlabeled_pool(disease_index)       # candidate drugs that may be sampled as negatives
    q = bm.eval_queries("val")                    # {disease: (new positives, filtered known positives)}
    q = bm.eval_queries("test", filter="known")   # sensitivity filters: "known", "none"
    q = bm.eval_queries("test", exclude_flags=("flag_planned_only",))  # R1 sensitivity: started trials only
    q = bm.eval_queries("test", exclude_flags=("flag_level3",))        # Level 3 sensitivity (R4 candidates + comparator only)
    g = bm.graph("primary")                       # or "keep_contraindication" (sensitivity)

v1.2.1-rc changes (label rules R1-R9, see README): pair date = min(CT.gov registration, actual start);
pairs whose hypothesis was public before t_train but not started, observational-only, withdrawn-only, class-expanded,
placebo-only, QT-control and conditioning-only pairs are `unknown` (column unknown_kind = hold / exclude, reason in
v121_reason). Positives kept with flags: flag_planned_only, flag_comparator_only, flag_r4_candidate, flag_level3.

Rules (Protocol v1.2, pair-level status at t_train):
  known   = OT pair dated <= t_train, or 2021-06 PrimeKG indication / off-label use,
            or in the Open Targets 21.06 indication snapshot                          -> train positive
  unknown = undated OT evidence only, in neither snapshot                              -> held out
  The pool and the evaluation filter remove known + unknown + every snapshot pair
  (PrimeKG treatment, OT 21.06; also those absent from the OT 26.09 labels). `include_unknown=True` / universe "C2_incl_unknown" give the
  v1.1-style sensitivity setting.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
_cache: dict[str, pd.DataFrame] = {}


def load(name: str) -> pd.DataFrame:
    """One of: nodes, pairs, drugs, diseases, graph_train, graph_masked_edges, drug_targets, disease_genes,
    primekg_treat_pairs, ot2106_pairs, trial_evidence (v1.2.1: one row per pair x CT.gov trial, audit only)."""
    if name not in _cache:
        _cache[name] = pd.read_parquet(DATA / f"{name}.parquet")
    return _cache[name]


def verify() -> bool:
    ok = True
    for f, digest in pd.read_csv(ROOT / "manifest.csv")[["file", "sha256"]].itertuples(index=False):
        h = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
        if h != digest:
            print(f"MISMATCH {f}")
            ok = False
    print("manifest OK" if ok else "manifest FAILED")
    return ok


def candidates(universe: str = "C2") -> np.ndarray:
    """Candidate drug_index array. C2 = primary (decision 6), C1 = all PrimeKG drugs,
    C2_incl_unknown = C2 built with unknown pairs counted (sensitivity)."""
    d = load("drugs")
    return np.sort(d.loc[d[f"in_{universe}"], "drug_index"].to_numpy())


def train_positives(include_unknown: bool = False, include_undated: bool | None = None) -> pd.DataFrame:
    """Training labels. include_unknown=True is the v1.1-style sensitivity setting (labels only).

    include_undated: deprecated v1.1 name, kept so v1.1 call sites still run. It maps to include_unknown
    (v1.2 unknown = undated pairs not confirmed by a 2021-06 snapshot, so the two are close but not identical).
    """
    if include_undated is not None:
        import warnings
        warnings.warn("include_undated is deprecated in v1.2; use include_unknown", DeprecationWarning, stacklevel=2)
        include_unknown = include_undated
    p = load("pairs")
    return p[p.split.isin(("train", "unknown") if include_unknown else ("train",))].reset_index(drop=True)


def _by_disease(df: pd.DataFrame) -> dict[int, set[int]]:
    return {d: set(g) for d, g in df.groupby("disease_index").drug_index}


def _known(include_val: bool = False, include_unknown: bool = True) -> dict[int, set[int]]:
    """known OT pairs + all 2021-06 snapshot pairs (+ unknown) (+ val positives for the test filter)."""
    p = load("pairs")
    splits = ("train",) + (("unknown",) if include_unknown else ()) + (("val",) if include_val else ())
    both = pd.concat([p.loc[p.split.isin(splits), ["disease_index", "drug_index"]],
                      load("primekg_treat_pairs")[["disease_index", "drug_index"]],
                      load("ot2106_pairs")[["disease_index", "drug_index"]]])
    return _by_disease(both)


def unlabeled_pool(disease_index: int, universe: str = "C2") -> np.ndarray:
    """Drugs that may be sampled as negatives for this disease: candidates − (known ∪ unknown ∪ snapshot pairs).
    Uses training-time information only; val/test labels are never read."""
    known = _known().get(disease_index, set())
    c = candidates(universe)
    return c[~np.isin(c, list(known))]


FILTERS = ("known+unknown", "known", "none")


FLAGS = ("flag_planned_only", "flag_comparator_only", "flag_r4_candidate", "flag_r4_text_only_any", "flag_level3", "label_evidence")


def eval_queries(split: str, filter: str = "known+unknown", exclude_flags: tuple[str, ...] = ()) -> dict[int, tuple[set[int], set[int]]]:
    """{disease_index: (positives new in `split`, pairs to remove from the ranking)}. Only diseases with >=1 new positive.
    filter = "known+unknown" (primary): known + unknown + snapshot pairs; test also removes val positives.
             "known" (sensitivity): same without unknown, so unknown pairs are scored as misses.
             "none" (supplementary): raw ranking, nothing removed.
    exclude_flags: positives with any of these flag columns set are moved from the positives to the filtered set
             (sensitivity analyses; diseases left with no positive are dropped)."""
    if filter not in FILTERS:
        raise ValueError(filter)
    bad = set(exclude_flags) - set(FLAGS)
    if bad:
        raise ValueError(f"unknown flags {bad}")
    p = load("pairs")
    sp = p[p.split == split]
    drop = sp[sp[list(exclude_flags)].any(axis=1)] if exclude_flags else sp.iloc[:0]
    new = _by_disease(sp.drop(drop.index))
    dropped = _by_disease(drop)
    known = {} if filter == "none" else _known(include_val=split == "test", include_unknown=filter == "known+unknown")
    return {d: (pos, known.get(d, set()) | dropped.get(d, set())) for d, pos in new.items()}


def graph(variant: str = "primary") -> pd.DataFrame:
    """primary = all direct drug-disease relations removed; keep_contraindication = sensitivity graph."""
    g = load("graph_train")
    if variant == "primary":
        return g
    if variant == "keep_contraindication":
        m = load("graph_masked_edges")
        return pd.concat([g, m[m.relation == "contraindication"]], ignore_index=True)
    raise ValueError(variant)


if __name__ == "__main__":
    verify()
    for s in ("val", "test"):
        q = eval_queries(s)
        print(s, "queries", len(q), "new positives", sum(len(p) for p, _ in q.values()))
    q = eval_queries("test", exclude_flags=("flag_planned_only",))
    print("test (started only) queries", len(q), "positives", sum(len(p) for p, _ in q.values()))
    print("C2", len(candidates()), "C1", len(candidates("C1")), "train labels", len(train_positives()),
          "unknown", int((load("pairs").split == "unknown").sum()))
