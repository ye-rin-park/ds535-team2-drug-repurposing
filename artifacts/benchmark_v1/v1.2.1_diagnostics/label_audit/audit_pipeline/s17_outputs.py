"""Step 17: per-pair verdict CSV, type lists, model-independent exclusion lists, and their effect on Recall@k.
Usage: python s17_outputs.py test
Outputs: out/pair_verdicts_<split>.csv, out/type_counts_<split>.csv, out/type_pairs_<split>.csv,
         out/exclusion_<split>_{X1,X2,X3}.csv, out/impact_<split>.csv (test only; needs R10 top-k files)
Exclusion lists (model-independent; built only from labels/evidence, never from model outputs):
  X1 = automatic hard errors (every evidence trial has a hard problem code) + deep-review '오류' in the sample
  X2 = X1 + benchmark flag_planned_only (trial not started) + now-WITHDRAWN
  X3 = X2 + 'already known before cutoff' candidates: deep-review prior A/B, FDA label candidates judged A (manual),
       same-text/same-subtype train node of the same drug (b/k), CT.gov strong pre-cutoff hit (auto; ~59% precise)
"""
import sys

import numpy as np
import pandas as pd

from common import A, M, O, load

split = sys.argv[1]
p, tv, dr, ds = load()
q = pd.read_csv(O / f"pair_auto_{split}.csv")
base = p[p.split == split][["drug_id", "disease_id", "drug_index", "disease_index", "drug_name", "disease_name",
                             "first_date", "flag_planned_only", "flag_comparator_only", "flag_level3"]]
P = base.merge(q.drop(columns=["drug", "disease", "split"]), on=["drug_id", "disease_id"], how="left")
f = pd.read_parquet(O / "fda_pairs.parquet")
P = P.merge(f[["drug_id", "disease_id", "j_label_mention", "j_status", "j_term"]], on=["drug_id", "disease_id"], how="left")
fv = A / "manual" / f"fda_verdicts_{split}.csv"
if fv.exists():
    v = pd.read_csv(fv)
    P = P.merge(v[["drug", "disease", "j_verdict"]].rename(columns={"drug": "drug_name", "disease": "disease_name"}),
                on=["drug_name", "disease_name"], how="left")
else:
    P["j_verdict"] = None
sv = O / f"sample_{split}_verdicts.csv"
S = pd.read_csv(sv) if sv.exists() else pd.DataFrame(columns=["drug_id", "disease_id"])
if len(S):
    P = P.merge(S[["drug_id", "disease_id", "sample_id", "stratum", "test_label", "test_code", "prior", "prior_evidence",
                   "confidence", "note"]].rename(columns={"test_label": "deep_test_label", "test_code": "deep_test_code",
                                                         "prior": "deep_prior", "note": "deep_note"}),
                on=["drug_id", "disease_id"], how="left")
lab = {"error": "오류", "weak": "약함", "ok": "타당(자동)"}
P["auto_label_ko"] = P.auto_test_label.map(lab)
P["final_test_label"] = P.deep_test_label.fillna(P.auto_label_ko) if "deep_test_label" in P else P.auto_label_ko
P["level_flag"] = (P.b_same_text_train.fillna("") != "") | (P.k_ev_in_train_node.fillna("") != "")
P["k10_strong_flag"] = P.k10_strong.fillna("") != ""
P["live_withdrawn"] = P.live_status.fillna("").eq("WITHDRAWN")
P["first_date"] = P.first_date.astype(str).str[:10]
P.to_csv(O / f"pair_verdicts_{split}.csv", index=False, encoding="utf-8")

# type counts and lists (pair counted under every code that holds for ALL its evidence trials = codes_hard_all; and any-trial codes)
rows, lists = [], []
for c in ["A_ot", "A_trial", "A_comorbid", "C_mixed", "D_zero", "D_cross", "E_periop", "F_comp", "F_bg", "F_cond", "F_role",
          "G_drug", "H_withdrawn"]:
    allh = P.codes_hard_all.fillna("").str.split(";").apply(lambda s: c in s)
    anyc = P.codes_any.fillna("").str.split(";").apply(lambda s: c in s)
    rows.append({"code": c, "pairs_all_trials": int(allh.sum()), "pairs_any_trial": int(anyc.sum())})
    for r in P[allh].itertuples():
        lists.append({"code": c, "drug": r.drug_name, "disease": r.disease_name, "ev_ncts": r.ev_ncts})
for c in ["A_narrow", "A_weak", "D_multi", "E_weak", "G_weak", "H_planned"]:
    anyc = P.codes_any.fillna("").str.split(";").apply(lambda s: c in s)
    rows.append({"code": c, "pairs_all_trials": None, "pairs_any_trial": int(anyc.sum())})
rows += [{"code": "flag_planned_only (benchmark)", "pairs_all_trials": int(P.flag_planned_only.sum())},
         {"code": "b/k same text or subtype already train", "pairs_any_trial": int(P.level_flag.sum())},
         {"code": "i K10 CT.gov strong pre-cutoff hit (auto)", "pairs_any_trial": int(P.k10_strong_flag.sum())},
         {"code": "j FDA label candidate judged A (manual)", "pairs_any_trial": int(P.j_verdict.eq("A_fda").sum())}]
pd.DataFrame(rows).to_csv(O / f"type_counts_{split}.csv", index=False, encoding="utf-8")
pd.DataFrame(lists).to_csv(O / f"type_pairs_{split}.csv", index=False, encoding="utf-8")

deep_err = P.deep_test_label.eq("오류") if "deep_test_label" in P else False
X1 = P.auto_test_label.eq("error") | deep_err
X2 = X1 | P.flag_planned_only.astype(bool) | P.live_withdrawn
known = P.deep_prior.isin(["A", "B"]) if "deep_prior" in P else False
X3 = X2 | known | P.j_verdict.eq("A_fda") | P.level_flag | P.k10_strong_flag
cols = ["drug_index", "disease_index", "drug_id", "disease_id", "drug_name", "disease_name", "codes_any", "ev_ncts"]
for nm, mask in [("X1", X1), ("X2", X2), ("X3", X3)]:
    P[mask][cols].to_csv(O / f"exclusion_{split}_{nm}.csv", index=False, encoding="utf-8")
    print(nm, int(mask.sum()), "of", len(P))

if split != "test":
    sys.exit()
# impact on Recall@k (R10 top-50 files; excluded pairs removed from positives and from the ranking)
R = M / "R10_v121_20261201"
F = {"Popularity": [R / "input/outputs/popularity_N0_seed0_v121_eval/known_unknown/test/topk.parquet"],
     "LightGCN": [R / f"input/outputs/lightgcn_N0_seed{s}_v121_eval/known_unknown/test/topk.parquet" for s in range(3)],
     "TxGNN": [R / f"input/outputs/txgnn_N0_seed{s}_v121_eval/known_unknown/test/topk.parquet" for s in range(3)],
     "DRDM": [R / f"input/outputs/drdm_N0_seed{s}_v121_eval/known_unknown/test/topk.parquet" for s in range(3)],
     "R-GCN+KGC": [R / f"input_rgcn_kgc/R10_handoff/rgcn_kgcontrast0.1/seed{s}/known_unknown_test_topk.parquet" for s in range(3)]}
train_d = set(p[p.split == "train"].disease_index)
pos_all = P.groupby("disease_index").drug_index.apply(set).to_dict()


def recall(t, excl, k, cohort):
    t = t[~t.set_index(["di", "dr"]).index.isin(excl)].copy()
    t["r2"] = t.groupby("di")["rank"].rank(method="first")
    top = t[t.r2 <= k].groupby("di").dr.apply(set).to_dict()
    vals = []
    for d, pos in pos_all.items():
        pos = {x for x in pos if (d, x) not in excl}
        if not pos:
            continue
        cold = d not in train_d
        if cohort == "cold" and not cold or cohort == "warm" and cold:
            continue
        vals.append(len(pos & top.get(d, set())) / len(pos))
    return np.mean(vals), len(vals)


out = []
excls = {"none": set()}
for nm, mask in [("X1", X1), ("X2", X2), ("X3", X3)]:
    excls[nm] = set(zip(P[mask].disease_index, P[mask].drug_index))
for model, files in F.items():
    tabs = []
    for fl in files:
        t = pd.read_parquet(fl)
        t["di"] = t.disease_id.astype(int)
        t["dr"] = t.drug_id.astype(int)
        tabs.append(t)
    for nm, ex in excls.items():
        for coh in ["all", "cold", "warm"]:
            vals = [recall(t, ex, 20, coh) for t in tabs]
            out.append({"model": model, "exclusion": nm, "cohort": coh, "recall@20_mean": round(np.mean([v[0] for v in vals]), 4),
                        "n_diseases": vals[0][1], "seeds": len(tabs)})
I = pd.DataFrame(out)
I.to_csv(O / "impact_test.csv", index=False, encoding="utf-8")
print(I.pivot_table(index=["model", "cohort"], columns="exclusion", values="recall@20_mean").to_string())
