"""Disease-cluster bootstrap of mean-seed macro ranking, with paired contrasts.

Seeds are averaged within disease before resampling. CIs condition on the observed
seed set; training-seed variability is reported separately, never disguised as CI.
"""

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .reporting import write_json
from .schema import file_hash, identifiers, unique


def contract(summary):
    keys = ("data_kind", "data_version", "candidate_version", "split", "ks", "rules",
            "fingerprints", "evaluator_version", "evaluator_source_sha256")
    return {**{k: summary[k] for k in keys}, "split_mode": summary.get("split_mode", "temporal"),
            "endpoint": summary.get("endpoint", "any_phase")}


def contract_id(summary):
    return hashlib.sha256(json.dumps(contract(summary), sort_keys=True).encode()).hexdigest()[:16]


def read_result(path):
    path = Path(path).resolve()
    summary = json.loads(path.read_text())
    if summary["status"] != "completed":
        raise ValueError("Only completed summaries can enter statistical analysis")
    data = path.parent / "per_disease.csv"
    expected = summary.get("outputs", {}).get("per_disease.csv", {}).get("sha256")
    if expected and file_hash(data) != expected:
        raise ValueError("per_disease.csv checksum mismatch")
    frame = pd.read_csv(data, dtype={"disease_id": str}, keep_default_na=False)
    frame = identifiers(frame, ["disease_id"], "per_disease")
    unique(frame, ["disease_id"], "per_disease")
    eligible = (frame.n_positives_total.gt(0) if summary["rules"]["no_candidate_positive"] == "include as zero"
                else frame.status.eq("evaluated"))
    frame = frame.loc[eligible].set_index("disease_id").sort_index()
    metrics = [m for m in summary["macro"]["all"] if m != "n_diseases"]
    for metric in metrics:
        frame[metric] = pd.to_numeric(frame[metric], errors="raise")
        if not np.isfinite(frame[metric]).all() or not frame[metric].between(0, 1).all():
            raise ValueError("Per-disease metrics must be finite and in [0,1]")
    for cohort, aggregate in summary["macro"].items():
        part = frame if cohort == "all" else frame.loc[frame.cohort.eq(cohort)]
        if len(part) != aggregate["n_diseases"]:
            raise ValueError("Per-disease query count disagrees with summary")
        for metric in metrics:
            expected = aggregate[metric]
            if (len(part) and (expected is None or not np.isclose(part[metric].mean(), expected, atol=1e-12))) or (not len(part) and expected is not None):
                raise ValueError("Per-disease macro disagrees with summary")
    return summary, frame, {"summary": str(path), "summary_sha256": file_hash(path),
                            "per_disease_sha256": file_hash(data)}


def bootstrap_means(values, *, n_bootstrap=2000, seed=0):
    values = np.asarray(values, dtype=float)
    if values.ndim == 1:
        values = values[:, None]
    if len(values) == 0 or not np.isfinite(values).all():
        raise ValueError("Bootstrap needs nonempty finite disease values")
    if isinstance(n_bootstrap, bool) or not isinstance(n_bootstrap, int) or n_bootstrap < 100:
        raise ValueError("n_bootstrap must be an integer >=100")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("bootstrap seed must be a nonnegative integer")
    rng = np.random.default_rng(seed)
    result = np.empty((n_bootstrap, values.shape[1]))
    for start in range(0, n_bootstrap, 16):
        stop = min(start + 16, n_bootstrap)
        draws = rng.integers(len(values), size=(stop - start, len(values)))
        result[start:stop] = values[draws].mean(axis=1)
    return result


def analyze(paths, *, n_bootstrap=2000, seed=0, expected_seeds=(0, 1, 2), deterministic_models=("popularity",)):
    if not paths:
        raise ValueError("At least one result required")
    expected_seeds = set(expected_seeds)
    if not expected_seeds or any(isinstance(s, bool) or not isinstance(s, int) or s < 0 for s in expected_seeds):
        raise ValueError("expected_seeds must be nonnegative integers")
    loaded = [read_result(p) for p in paths]
    reference, base, _ = loaded[0]
    if base.empty:
        raise ValueError("No evaluable diseases; confidence intervals cannot be estimated")
    metrics = [m for m in reference["macro"]["all"] if m != "n_diseases"]
    groups, evidence, seen, run_ids = {}, [], set(), set()
    for summary, frame, record in loaded:
        if contract(summary) != contract(reference):
            raise ValueError("Statistical comparisons require identical data, filter, split and evaluator contracts")
        if not frame.index.equals(base.index) or not frame.cohort.equals(base.cohort):
            raise ValueError("Paired bootstrap requires identical disease IDs and cohorts")
        run_seed = summary["seed"]
        if isinstance(run_seed, bool) or not isinstance(run_seed, int) or run_seed not in expected_seeds:
            raise ValueError("Run seed is not in expected_seeds")
        key = (summary["model"], summary["condition"])
        if (*key, run_seed) in seen or summary["run_id"] in run_ids:
            raise ValueError("Duplicate model/condition/seed or run_id")
        seen.add((*key, run_seed)); run_ids.add(summary["run_id"])
        groups.setdefault(key, []).append((run_seed, frame[metrics].to_numpy(dtype=float)))
        evidence.append(record)
    means, arrays, info = {}, {}, {}
    for key, runs in groups.items():
        runs.sort(key=lambda x: x[0])
        seeds = {s for s, _ in runs}
        arrays[key] = np.stack([v for _, v in runs])
        means[key] = arrays[key].mean(axis=0)
        deterministic = key[0] in deterministic_models
        if deterministic and not all(np.array_equal(runs[0][1], v) for _, v in runs):
            raise ValueError("Declared deterministic model changes across seeds")
        info[key] = {"seeds": sorted(seeds), "n_seeds": len(seeds), "deterministic": deterministic,
                     "missing_seeds": [] if deterministic else sorted(expected_seeds - seeds),
                     "preliminary": not deterministic and (seeds != expected_seeds or len(seeds) < 3)}
    comparisons = []
    baselines = [k for k in groups if k[0] == "popularity" and k[1] == "baseline"]
    if len(baselines) == 1:
        for key in groups:
            if key != baselines[0]:
                comparisons.append((f"{key[0]}/{key[1]} - popularity", {key: 1, baselines[0]: -1}))
    for model in sorted({m for m, _ in groups}):
        for label, coefficients in (("N1-N0", {"N1": 1, "N0": -1}), ("N2-N0", {"N2": 1, "N0": -1}),
                                    ("N3-N1", {"N3": 1, "N1": -1}), ("N3-N2", {"N3": 1, "N2": -1}),
                                    ("interaction_N3-N2-N1+N0", {"N3": 1, "N2": -1, "N1": -1, "N0": 1})):
            terms = {(model, n): coefficient for n, coefficient in coefficients.items()}
            if all(k in groups for k in terms):
                comparisons.append((f"{model}/{label}", terms))
    rows, contrasts = [], []
    keys = sorted(groups)
    n_metrics = len(metrics)
    for cohort in ("all", "warm", "cold"):
        mask = np.ones(len(base), dtype=bool) if cohort == "all" else base.cohort.eq(cohort).to_numpy()
        if not mask.any():
            continue
        values = np.concatenate([means[k][mask] for k in keys], axis=1)
        sampled = bootstrap_means(values, n_bootstrap=n_bootstrap, seed=seed)
        for i, key in enumerate(keys):
            for j, metric in enumerate(metrics):
                col = i * n_metrics + j
                lower, upper = np.quantile(sampled[:, col], [.025, .975])
                per_seed = arrays[key][:, mask, j].mean(axis=1)
                rows.append({"model": key[0], "condition": key[1], "cohort": cohort, "metric": metric,
                             "n_diseases": int(mask.sum()), "mean": float(values[:, col].mean()),
                             "ci_low": float(lower), "ci_high": float(upper),
                             "seed_std": float(per_seed.std(ddof=1)) if len(per_seed) > 1 else None, **info[key]})
        for label, terms in comparisons:
            stochastic_sets = {tuple(info[k]["seeds"]) for k in terms if not info[k]["deterministic"]}
            if len(stochastic_sets) > 1:
                raise ValueError("Condition/model contrasts require matching training seed sets")
            for j, metric in enumerate(metrics):
                point = sum(c * means[k][mask, j].mean() for k, c in terms.items())
                draws = sum(c * sampled[:, keys.index(k) * n_metrics + j] for k, c in terms.items())
                low, high = np.quantile(draws, [.025, .975])
                contrasts.append({"contrast": label, "cohort": cohort, "metric": metric,
                                  "n_diseases": int(mask.sum()), "difference": float(point),
                                  "ci_low": float(low), "ci_high": float(high),
                                  "interpretation": "positive" if low > 0 else "negative" if high < 0 else "not_distinguished",
                                  "preliminary": any(info[k]["preliminary"] for k in terms)})
    metadata = {"contract": contract(reference), "n_bootstrap": n_bootstrap, "bootstrap_seed": seed,
                "analysis_source_sha256": file_hash(Path(__file__)),
                "environment": {"numpy": np.__version__, "pandas": pd.__version__},
                "method": "percentile disease-cluster bootstrap after within-disease seed averaging; paired shared resamples",
                "confidence_level": .95, "expected_seeds": sorted(expected_seeds), "inputs": evidence,
                "limitations": ["CI conditions on observed seeds; seed variability is reported separately.",
                                "Exploratory contrasts are not adjusted for multiple testing.",
                                "CI containing zero does not establish equivalence."]}
    return pd.DataFrame(rows), pd.DataFrame(contrasts), metadata


def generate_report(paths, out, **options):
    """Keep each contract in a separate table; never invent missing model results."""
    out = Path(out)
    grouped = {}
    for path in paths:
        summary = json.loads(Path(path).read_text())
        grouped.setdefault(contract_id(summary), []).append(path)
    all_rows, all_contrasts, manifests = [], [], []
    for key, files in sorted(grouped.items()):
        rows, contrasts, metadata = analyze(files, **options)
        folder = out / key
        folder.mkdir()
        rows.to_csv(folder / "metrics.csv", index=False)
        contrasts.to_csv(folder / "contrasts.csv", index=False)
        write_json(folder / "analysis.json", metadata)
        c = metadata["contract"]
        labels = {k: c[k] for k in ("data_kind", "data_version", "candidate_version", "split", "split_mode", "endpoint")}
        labels.update({"contract_id": key, "filter_mode": c["rules"].get("filter_mode", "historical")})
        all_rows.append(rows.assign(**labels)); all_contrasts.append(contrasts.assign(**labels))
        manifests.append({"contract_id": key, **metadata})
    combined = pd.concat(all_rows, ignore_index=True)
    pd.concat(all_contrasts, ignore_index=True).to_csv(out / "paired_contrasts.csv", index=False)
    combined.to_csv(out / "all_metrics.csv", index=False)
    combined.to_csv(out / "R3_models.csv", index=False)
    combined.loc[combined.condition.isin(["N0", "N1", "N2", "N3"])].to_csv(out / "R5_conditions.csv", index=False)
    combined.to_csv(out / "R4_split_comparison.csv", index=False)
    lines = ["# Ranking evaluation results", "", "Only supplied runs are included. Grouped by exact evaluation contract.",
             "Disease bootstrap CIs condition on the observed training seeds. Seed SD is separate.",
             "R4 contains separate split estimates; no cross-split significance claim is made.", ""]
    for m in manifests:
        c = m["contract"]
        lines += [f"## {m['contract_id']} — {c['data_kind']} / {c['data_version']} / {c['split_mode']} / {c['split']} / {c['rules'].get('filter_mode', 'historical')}", "",
                  "| Model | Condition | Metric | Mean [95% CI] | Seeds | Preliminary |",
                  "| --- | --- | --- | --- | --- | --- |"]
        view = combined.loc[combined.contract_id.eq(m["contract_id"]) & combined.cohort.eq("all")]
        for r in view.itertuples():
            lines.append(f"| {r.model} | {r.condition} | {r.metric} | {r.mean:.6f} [{r.ci_low:.6f}, {r.ci_high:.6f}] | {r.n_seeds} | {r.preliminary} |")
        lines.append("")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8")
    write_json(out / "analysis_manifest.json", {"groups": manifests})
    return combined
