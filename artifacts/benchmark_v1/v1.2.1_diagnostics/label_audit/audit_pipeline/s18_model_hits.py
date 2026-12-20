"""Step 18: what each model's correct answers (test positives in its top-20) are made of, by our labels.
Per model x seed x cohort (cold/warm): number of hits by final label (deep-review label if sampled, else automatic),
plus hits that are 'already known' candidates (X3 extra) and hits that stay after X2.
Output: out/model_hits_test.csv (per seed), out/model_hits_test_mean.csv (seed mean)
"""
import pandas as pd

from common import M, O, load

p, tv, dr, ds = load()
P = pd.read_csv(O / "pair_verdicts_test.csv")
x2 = set(map(tuple, pd.read_csv(O / "exclusion_test_X2.csv")[["disease_index", "drug_index"]].values))
x3 = set(map(tuple, pd.read_csv(O / "exclusion_test_X3.csv")[["disease_index", "drug_index"]].values))
train_d = set(p[p.split == "train"].disease_index)
R = M / "R10_v121_20261201"
F = {"LightGCN": [R / f"input/outputs/lightgcn_N0_seed{s}_v121_eval/known_unknown/test/topk.parquet" for s in range(3)],
     "R-GCN+KGC": [R / f"input_rgcn_kgc/R10_handoff/rgcn_kgcontrast0.1/seed{s}/known_unknown_test_topk.parquet" for s in range(3)],
     "TxGNN": [R / f"input/outputs/txgnn_N0_seed{s}_v121_eval/known_unknown/test/topk.parquet" for s in range(3)],
     "DRDM": [R / f"input/outputs/drdm_N0_seed{s}_v121_eval/known_unknown/test/topk.parquet" for s in range(3)],
     "Popularity": [R / "input/outputs/popularity_N0_seed0_v121_eval/known_unknown/test/topk.parquet"]}
lab = P.set_index(["disease_index", "drug_index"]).final_test_label.map(
    {"오류": "오류", "약함": "약함", "타당": "타당", "타당(자동)": "타당"}).to_dict()
rows = []
for m, fs in F.items():
    for s, f in enumerate(fs):
        t = pd.read_parquet(f)
        t = t[t["rank"] <= 20]
        hits = {(int(a), int(b)) for a, b in zip(t.disease_id, t.drug_id)} & set(lab)
        for coh in ["cold", "warm"]:
            h = [k for k in hits if (k[0] not in train_d) == (coh == "cold")]
            r = {"model": m, "seed": s, "cohort": coh, "hits": len(h)}
            for L in ["타당", "약함", "오류"]:
                r[L] = sum(lab[k] == L for k in h)
            r["planned_only_or_withdrawn(X2-X1)"] = sum(k in x2 and lab[k] != "오류" for k in h)
            r["known_candidate(X3-X2)"] = sum(k in x3 and k not in x2 for k in h)
            r["kept_after_X3"] = sum(k not in x3 for k in h)
            rows.append(r)
D = pd.DataFrame(rows)
D.to_csv(O / "model_hits_test.csv", index=False, encoding="utf-8")
Mn = D.groupby(["model", "cohort"]).mean(numeric_only=True).drop(columns="seed").round(1)
Mn.to_csv(O / "model_hits_test_mean.csv", encoding="utf-8")
Mn["오류%"] = (100 * Mn["오류"] / Mn.hits).round(0)
Mn["X3후 남는%"] = (100 * Mn.kept_after_X3 / Mn.hits).round(0)
print(Mn.to_string())
