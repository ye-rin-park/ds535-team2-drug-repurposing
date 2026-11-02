"""Full-candidate, filtered disease-level ranking evaluation."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .metrics import ranking_metrics, validate_ks
from .filters import resolve_filter
from .schema import PAIR, candidates_table, scored_candidates, splits_table, table_hash

EVALUATOR_VERSION = "ranking-v4-final"
DEFAULT_PROTOCOL_PROFILE = "all-positive-index"
PROTOCOL_PROFILES = (DEFAULT_PROTOCOL_PROFILE, "v1.1-rc", "chanhyeok-draft")


@dataclass
class EvaluationResult:
    per_disease: pd.DataFrame
    topk: pd.DataFrame
    summary: dict
    positive_ranks: pd.DataFrame


def evaluate(scores: pd.DataFrame, candidates: pd.DataFrame, splits: pd.DataFrame,
             *, split: str, candidate_version: str, ks=(10, 20, 50),
             pairs: pd.DataFrame | None = None, protocol_profile=DEFAULT_PROTOCOL_PROFILE,
             filter_mode="historical", known_pairs=None, unknown_pairs=None,
             split_mode="temporal") -> EvaluationResult:
    """Fail on incomplete scores; expose positives outside candidates as coverage loss."""
    ks = validate_ks(ks)
    if protocol_profile not in PROTOCOL_PROFILES:
        raise ValueError("Unknown protocol_profile")
    all_positives = protocol_profile != "chanhyeok-draft"
    if split_mode not in {"temporal", "random_matched"}:
        raise ValueError("split_mode must be temporal or random_matched")
    split = "validation" if split == "val" else split
    if split not in {"validation", "test"}:
        raise ValueError("Evaluation split must be validation or test")
    candidates = candidates_table(candidates, candidate_version)
    splits = splits_table(splits, pairs)
    scored = scored_candidates(scores, candidates, candidate_version)

    target = splits.loc[splits["split"].eq(split), PAIR]
    past = ["train"] if split == "validation" else ["train", "validation"]
    filters = resolve_filter(splits, split, mode=filter_mode, known_pairs=known_pairs, unknown_pairs=unknown_pairs)
    known = filters.assign(_known=True)
    scored = scored.merge(known, on=PAIR, how="left", validate="one_to_one")
    eligible = scored.loc[scored["_known"].isna()].drop(columns="_known")
    eligible = eligible.merge(target.assign(is_positive=True), on=PAIR, how="left", validate="one_to_one")
    eligible["is_positive"] = eligible["is_positive"].eq(True)
    if all_positives:
        if not candidates["drug_id"].str.fullmatch(r"0|[1-9][0-9]*").all():
            raise ValueError(f"{protocol_profile} requires canonical PrimeKG node indices for numeric drug_index ties; "
                             "normalize source IDs with prepare-benchmark or evaluate-run first")
        eligible["_tie_key"] = eligible["drug_id"].map(int)
        eligible = eligible.sort_values(["disease_id", "score", "_tie_key"], ascending=[True, False, True]).drop(columns="_tie_key")
    else:
        eligible = eligible.sort_values(["disease_id", "score", "drug_id"], ascending=[True, False, True])
    eligible["rank"] = eligible.groupby("disease_id").cumcount() + 1

    candidate_counts = candidates.groupby("disease_id").size()
    target_counts = target.groupby("disease_id").size()
    train_counts = splits.loc[splits["split"].eq("train")].groupby("disease_id").size()
    # Include queries with only out-of-candidate positives so exclusion is visible.
    diseases = sorted(set(candidate_counts.index) | set(target_counts.index))
    groups = {d: g for d, g in eligible.groupby("disease_id", sort=False)}
    empty = eligible.iloc[:0]
    rows = []
    for disease in diseases:
        group = groups.get(disease, empty)
        ranks = group.loc[group["is_positive"], "rank"].tolist()
        n_all = int(target_counts.get(disease, 0))
        n_before = int(candidate_counts.get(disease, 0))
        status = "evaluated" if ranks else ("zero_positive" if not n_all else "no_candidate_positive")
        row = {
            "disease_id": disease, "cohort": "warm" if train_counts.get(disease, 0) else "cold",
            "status": status, "n_train_positives": int(train_counts.get(disease, 0)),
            "n_candidates_before_filter": n_before, "n_candidates": len(group),
            "n_filtered": n_before - len(group), "n_positives_total": n_all,
            "n_positives": len(ranks), "n_positives_outside_candidates": n_all - len(ranks),
            "positive_coverage": len(ranks) / n_all if n_all else None,
            "n_tied_candidates": int(group["score"].duplicated(keep=False).sum()),
            **{f"effective_k@{k}": min(k, len(group)) for k in ks},
            **ranking_metrics(ranks, len(group), ks, n_positives=n_all if all_positives else len(ranks)),
        }
        rows.append(row)
    per_disease = pd.DataFrame(rows)
    metric_names = [f"{metric}@{k}" for k in ks for metric in ("recall", "ndcg")] + ["mrr"]
    evaluated = per_disease.loc[per_disease["n_positives_total"].gt(0) if all_positives
                               else per_disease["status"].eq("evaluated")]
    macro = {}
    for cohort in ("all", "warm", "cold"):
        subset = evaluated if cohort == "all" else evaluated.loc[evaluated["cohort"].eq(cohort)]
        macro[cohort] = {"n_diseases": len(subset), **{
            metric: float(subset[metric].mean()) if len(subset) else None for metric in metric_names
        }}
    eligible_eval = eligible.loc[eligible["disease_id"].isin(evaluated["disease_id"])]
    catalog_size = int(eligible_eval["drug_id"].nunique())
    catalog = {}
    for k in ks:
        recommended = int(eligible_eval.loc[eligible_eval["rank"].le(k), "drug_id"].nunique())
        catalog[str(k)] = {"recommended_drugs": recommended, "eligible_drugs": catalog_size,
                           "coverage": recommended / catalog_size if catalog_size else None}
    n_positive = int(per_disease["n_positives"].sum())
    n_target_diseases = int(target["disease_id"].nunique())
    summary = {
        "evaluator_version": EVALUATOR_VERSION, "split": split, "split_mode": split_mode, "ks": list(ks),
        "candidate_version": candidate_version,
        "rules": {"protocol_profile": protocol_profile,
                  "tie": ("score descending, numeric drug_index ascending" if all_positives
                          else "score descending, canonical drug_id lexicographic ascending"),
                  "zero_positive": "exclude from macro; report separately",
                  "no_candidate_positive": "include as zero" if all_positives else "exclude from macro",
                  "small_candidate_set": "effective K=min(K,n_candidates)",
                  "recall_denominator": ("all observed split positives, including outside candidates" if all_positives
                                         else "positives inside the fixed candidate set"),
                  "ndcg_ideal_positives": "all observed split positives" if all_positives else "in-candidate positives",
                  "relevance": "binary", "filter_mode": filter_mode,
                  "filter_splits": [] if filter_mode == "none" else past,
                  "mrr": "untruncated first-positive rank"},
        "fingerprints": {"candidates_sha256": table_hash(candidates, PAIR + ["candidate_version"]),
                         "splits_sha256": table_hash(splits, PAIR + ["split"]),
                         "train_pairs_sha256": table_hash(splits.loc[splits.split.eq("train"), PAIR], PAIR),
                         "filter_sha256": table_hash(filters, PAIR)},
        "coverage": {
            "n_candidate_pairs": len(candidates), "n_scored_pairs": len(scores), "score_coverage": 1.0,
            "n_candidate_diseases": int(candidates["disease_id"].nunique()),
            "n_diseases_reported": len(per_disease), "n_target_diseases": n_target_diseases,
            "n_evaluated_diseases": len(evaluated),
            "n_zero_positive_diseases": int(per_disease["status"].eq("zero_positive").sum()),
            "n_no_candidate_positive_diseases": int(per_disease["status"].eq("no_candidate_positive").sum()),
            "n_diseases_with_candidate_positive": int(per_disease["n_positives"].gt(0).sum()),
            "disease_coverage": int(per_disease["n_positives"].gt(0).sum()) / n_target_diseases if n_target_diseases else None,
            "n_target_positives": len(target), "n_candidate_positives": n_positive,
            "n_positives_outside_candidates": len(target) - n_positive,
            "positive_coverage": n_positive / len(target) if len(target) else None,
            "n_filtered_pairs": len(scored) - len(eligible), "n_ranking_pairs": len(eligible),
            "candidate_count_min": int(evaluated["n_candidates"].min()) if len(evaluated) else None,
            "candidate_count_max": int(evaluated["n_candidates"].max()) if len(evaluated) else None,
            "candidate_count_mean": float(evaluated["n_candidates"].mean()) if len(evaluated) else None,
            "catalog_at_k": catalog,
        },
        "macro": macro,
        "limitations": ["Metrics use incomplete observed clinical-entry labels, not clinical efficacy.",
                        "Temporal provenance of the supplied benchmark is not verified by this evaluator."],
    }
    topk = eligible.loc[eligible["rank"].le(max(ks)), PAIR + ["score", "rank", "is_positive", "candidate_version"]]
    positives = target.merge(eligible[PAIR + ["rank"]], on=PAIR, how="left", validate="one_to_one")
    positives["rank"] = positives["rank"].astype("Int64")
    positives = positives.merge(per_disease[["disease_id", "n_candidates", "cohort"]], on="disease_id", validate="many_to_one")
    return EvaluationResult(per_disease, topk.reset_index(drop=True), summary, positives)
