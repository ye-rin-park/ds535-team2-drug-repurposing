"""Step 16: stratified estimates from the deep-review sample (strata = automatic verdict at sampling time).
Method 1: stratified proportion with finite-population correction, normal 95% CI.
Method 2: stratified bootstrap (10,000 resamples within strata), percentile 95% CI.
Usage: python s16_estimate.py test
"""
import sys

import numpy as np
import pandas as pd

from common import O

split = sys.argv[1]
m = pd.read_csv(O / f"sample_{split}_verdicts.csv")
N = m.groupby("stratum").N_stratum.first()
Ntot = N.sum()
quant = {
    "오류": lambda d: d.test_label == "오류",
    "약함": lambda d: d.test_label == "약함",
    "타당": lambda d: d.test_label == "타당",
    "오류 또는 약함": lambda d: d.test_label != "타당",
    "cutoff 이전 근거 A 또는 B": lambda d: d.prior.isin(["A", "B"]),
    "타당 ∧ C (타당하고 새로움)": lambda d: (d.test_label == "타당") & (d.prior == "C"),
    "타당 ∧ (A 또는 B)": lambda d: (d.test_label == "타당") & d.prior.isin(["A", "B"]),
}
rng = np.random.default_rng(20261204)
rows = []
for name, f in quant.items():
    est, var, per = 0.0, 0.0, []
    for h, g in m.groupby("stratum"):
        x = f(g).astype(float).values
        n, Nh = len(x), N[h]
        p = x.mean()
        W = Nh / Ntot
        est += W * p
        var += W ** 2 * (p * (1 - p) / max(n - 1, 1)) * (1 - n / Nh)
        per.append(f"{h} {int(x.sum())}/{n}")
    se = var ** 0.5
    boots = []
    groups = {h: f(g).astype(float).values for h, g in m.groupby("stratum")}
    for _ in range(10000):
        boots.append(sum(N[h] / Ntot * rng.choice(x, size=len(x), replace=True).mean() for h, x in groups.items()))
    lo, hi = np.percentile(boots, [2.5, 97.5])
    rows.append({"quantity": name, "estimate": round(est, 3), "ci95_normal": f"{max(0, est - 1.96 * se):.3f}–{min(1, est + 1.96 * se):.3f}",
                 "ci95_bootstrap": f"{lo:.3f}–{hi:.3f}", "estimated_pairs": round(est * Ntot), "by_stratum": "; ".join(per)})
R = pd.DataFrame(rows)
R.to_csv(O / f"estimates_{split}.csv", index=False, encoding="utf-8")
print("N by stratum:", N.to_dict(), "total", Ntot)
print(R.to_string(index=False))
