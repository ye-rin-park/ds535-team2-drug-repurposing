"""Train-only strata using original full-candidate positive ranks (no re-ranking)."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .metrics import ranking_metrics
from .schema import PAIR, file_hash, identifiers, read_table, require, table_hash, train_table, unique
from .statistics import bootstrap_means, contract, read_result
from .reporting import write_json


def popularity_bins(train, ids, axis, n_bins):
    if isinstance(n_bins, bool) or not isinstance(n_bins, int) or n_bins < 1:
        raise ValueError("n_bins must be a positive integer")
    counts = train.groupby(axis).size()
    cuts = np.unique(np.quantile(counts.to_numpy(), np.arange(1, n_bins) / n_bins)) if len(counts) else np.array([])
    degrees = pd.Series(ids).map(counts).fillna(0).astype(int)
    labels = ["cold" if d == 0 else f"q{np.searchsorted(cuts, d, side='left') + 1}" for d in degrees]
    return labels, {"axis": axis, "cutpoints": cuts.tolist(), "n_requested_bins": n_bins,
                    "rule": "zero=cold; positive-degree train-node quantiles; equal degrees stay together"}


def stratified_diseases(summary_path, train, *, tags=None, n_bins=4):
    summary, _, _ = read_result(summary_path)
    train = train_table(train)
    if summary["fingerprints"].get("train_pairs_sha256") != table_hash(train, PAIR):
        raise ValueError("Strata train positives must exactly match the evaluated run; rerun old evaluators")
    path = Path(summary_path).parent / "positive_ranks.parquet"
    entry = summary.get("outputs", {}).get("positive_ranks.parquet")
    if not entry or file_hash(path) != entry["sha256"]:
        raise ValueError("Full positive-rank artifact missing or checksum mismatch; top-K alone is insufficient")
    pos = identifiers(read_table(path), PAIR, "positive_ranks")
    unique(pos, PAIR, "positive_ranks")
    if len(pos) != summary["coverage"]["n_target_positives"]:
        raise ValueError("Positive-rank artifact count disagrees with summary")
    rules = []
    for axis in PAIR:
        labels, rule = popularity_bins(train, pos[axis], axis, n_bins)
        pos[axis.replace("_id", "_bin")] = labels
        rules.append(rule)
    pos["genetic_evidence"] = "unannotated"
    if tags is not None:
        tags = identifiers(tags, PAIR, "genetic tags")
        require(tags, ["genetic_evidence"], "genetic tags")
        unique(tags, PAIR, "genetic tags")
        if not tags.genetic_evidence.isin(["present", "absent", "missing"]).all():
            raise ValueError("genetic_evidence must be present, absent or missing (not overlap-proxy scores)")
        pos = pos.drop(columns="genetic_evidence").merge(tags[PAIR + ["genetic_evidence"]], on=PAIR, how="left", validate="one_to_one")
        pos.genetic_evidence = pos.genetic_evidence.fillna("missing")
    rows = []
    # Always include the popularity-only matrix; genetic facets are additional.
    variants = [pos.assign(genetic_evidence="all")]
    if tags is not None:
        variants.append(pos)
    for frame in variants:
        for keys, group in frame.groupby(["disease_bin", "drug_bin", "genetic_evidence", "disease_id"], sort=True):
            ranks = group["rank"].dropna().astype(int).tolist()
            all_positive = summary["rules"]["no_candidate_positive"] == "include as zero"
            if not all_positive and not ranks:
                continue
            n_candidates = int(group.n_candidates.iloc[0])
            rows.append({**dict(zip(["disease_bin", "drug_bin", "genetic_evidence", "disease_id"], keys)),
                         "n_positives": len(group), "n_reachable": len(ranks),
                         **ranking_metrics(ranks, n_candidates, summary["ks"], n_positives=len(group) if all_positive else len(ranks))})
    columns = ["disease_bin", "drug_bin", "genetic_evidence", "disease_id", "n_positives", "n_reachable"]
    metrics = [m for m in summary["macro"]["all"] if m != "n_diseases"]
    return pd.DataFrame(rows, columns=columns + metrics), summary, rules


def write_strata(summary_path, train_path, out, *, tags_path=None, reference_path=None, n_bins=4,
                 min_diseases=10, n_bootstrap=2000, seed=0):
    if isinstance(min_diseases, bool) or not isinstance(min_diseases, int) or min_diseases < 1:
        raise ValueError("min_diseases must be a positive integer")
    train = read_table(train_path)
    tags = read_table(tags_path) if tags_path else None
    frame, summary, bin_rules = stratified_diseases(summary_path, train, tags=tags, n_bins=n_bins)
    reference = None
    if reference_path:
        reference, ref_summary, _ = stratified_diseases(reference_path, train, tags=tags, n_bins=n_bins)
        if contract(summary) != contract(ref_summary) or (summary["seed"] != ref_summary["seed"] and ref_summary["model"] != "popularity"):
            raise ValueError("Strata reference must share the evaluation contract and seed (except deterministic popularity)")
    axes = ["disease_bin", "drug_bin", "genetic_evidence"]
    metrics = [m for m in summary["macro"]["all"] if m != "n_diseases"]
    rows = []
    for keys, group in frame.groupby(axes, sort=True):
        group = group.sort_values("disease_id")
        suppress = len(group) < min_diseases
        values = group[metrics].to_numpy(float)
        sampled = None if suppress else bootstrap_means(values, n_bootstrap=n_bootstrap, seed=seed)
        ref_values, differences = None, None
        if reference is not None:
            ref = reference.loc[(reference[axes] == pd.Series(dict(zip(axes, keys)))).all(axis=1)].sort_values("disease_id")
            if not group.disease_id.tolist() == ref.disease_id.tolist():
                raise ValueError("Strata paired disease sets differ")
            ref_values = ref[metrics].to_numpy(float)
            if not suppress:
                differences = bootstrap_means(values - ref_values, n_bootstrap=n_bootstrap, seed=seed)
        for j, metric in enumerate(metrics):
            row = {**dict(zip(axes, keys)), "metric": metric, "n_diseases": len(group),
                   "n_positives": int(group.n_positives.sum()), "n_reachable": int(group.n_reachable.sum()),
                   "suppressed": suppress, "mean": None, "ci_low": None, "ci_high": None}
            if not suppress:
                row.update(mean=float(values[:, j].mean()), ci_low=float(np.quantile(sampled[:, j], .025)),
                           ci_high=float(np.quantile(sampled[:, j], .975)))
            if reference is not None:
                row.update(reference_mean=None, lift_difference=None, lift_ratio=None, difference_ci_low=None, difference_ci_high=None)
                if not suppress:
                    reference_mean = float(ref_values[:, j].mean())
                    row.update(reference_mean=reference_mean, lift_difference=float((values[:, j] - ref_values[:, j]).mean()),
                               lift_ratio=row["mean"] / reference_mean if reference_mean else None,
                               difference_ci_low=float(np.quantile(differences[:, j], .025)),
                               difference_ci_high=float(np.quantile(differences[:, j], .975)))
            rows.append(row)
    result = pd.DataFrame(rows)
    out = Path(out)
    frame.to_csv(out / "per_disease_strata.csv", index=False)
    result.to_csv(out / "strata.csv", index=False)
    write_json(out / "strata_manifest.json", {"contract": contract(summary), "run_id": summary["run_id"],
               "analysis_source_sha256": file_hash(Path(__file__)),
               "environment": {"numpy": np.__version__, "pandas": pd.__version__},
               "model": summary["model"], "condition": summary["condition"], "seed": summary["seed"],
               "bin_rules": bin_rules, "min_diseases": min_diseases, "n_bootstrap": n_bootstrap,
               "bootstrap_seed": seed, "tags_supplied": bool(tags_path),
               "inputs": {"summary": file_hash(summary_path), "train": file_hash(train_path),
                          "tags": file_hash(tags_path) if tags_path else None,
                          "reference": file_hash(reference_path) if reference_path else None},
               "limitations": ["Bins/minimum cell size are configurable analysis choices, not team-approved defaults.",
                               "All ranks stay in the original full candidate list; relevance is conditioned on the stratum.",
                               "Disease can appear in multiple cells; do not average cells to recover overall macro.",
                               "Cold means no train clinical-positive association, not an unseen graph node.",
                               "Single-run bootstrap conditions on this seed. No genetic tag is inferred from target overlap."]})
    if not result.empty:
        plot_heatmaps(result, out, summary)
    return result


def plot_heatmaps(table, out, summary):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    for (metric, evidence), part in table.groupby(["metric", "genetic_evidence"]):
        grid = part.pivot(index="disease_bin", columns="drug_bin", values="mean").astype(float)
        counts = part.pivot(index="disease_bin", columns="drug_bin", values="n_diseases").reindex_like(grid)
        fig, ax = plt.subplots(figsize=(6.5, 4.8))
        canvas = ax.imshow(grid.to_numpy(), vmin=0, vmax=1, cmap="viridis")
        ax.set_xticks(range(len(grid.columns)), grid.columns)
        ax.set_yticks(range(len(grid.index)), grid.index)
        ax.set_xlabel("Drug train-positive popularity")
        ax.set_ylabel("Disease train-positive popularity")
        ax.set_title(f"{summary['data_kind']} | {summary['model']} | {metric}\ngenetic evidence: {evidence}; seed {summary['seed']}", fontsize=10)
        for i in range(len(grid)):
            for j in range(len(grid.columns)):
                v, n = grid.iloc[i, j], counts.iloc[i, j]
                text = "suppressed" if pd.isna(v) and pd.notna(n) else "no targets" if pd.isna(n) else f"{v:.3f}\nn={int(n)}"
                ax.text(j, i, text, ha="center", va="center", fontsize=7, color="black" if pd.isna(v) or v > .5 else "white")
        fig.colorbar(canvas, ax=ax)
        fig.tight_layout()
        fig.savefig(out / f"heatmap_{metric.replace('@', '_')}_{evidence}.svg")
        fig.savefig(out / f"heatmap_{metric.replace('@', '_')}_{evidence}.png", dpi=180)
        plt.close(fig)
