"""Step 13: stratified random sample for deep (case-by-case) review. Strata = automatic verdict at sampling time
(ok / weak / error from s11). Seed fixed. The stratum each pair was drawn from is stored, so later changes of the
automatic verdict do not change the estimator.
Usage: python s13_sample.py test 60,40,25    (n for ok, weak, error)
Output: out/sample_<split>.csv (refuses to overwrite)
"""
import sys

import pandas as pd

from common import O

split = sys.argv[1]
n_ok, n_weak, n_err = (int(v) for v in sys.argv[2].split(","))
f = O / f"sample_{split}.csv"
if f.exists():
    sys.exit(f"{f} exists; not overwriting")
q = pd.read_csv(O / f"pair_auto_{split}.csv")
parts = []
for stratum, n in [("ok", n_ok), ("weak", n_weak), ("error", n_err)]:
    g = q[q.auto_test_label == stratum]
    s = g.sample(n=min(n, len(g)), random_state=20261204).copy()
    s["stratum"] = stratum
    s["N_stratum"] = len(g)
    parts.append(s)
S = pd.concat(parts)
S["sample_id"] = [f"{split[0].upper()}{i + 1:03d}" for i in range(len(S))]
S[["sample_id", "stratum", "N_stratum", "drug", "disease", "drug_id", "disease_id", "codes_any", "ev_ncts"]].to_csv(f, index=False)
print(S.groupby("stratum").size().to_dict(), "->", f)
