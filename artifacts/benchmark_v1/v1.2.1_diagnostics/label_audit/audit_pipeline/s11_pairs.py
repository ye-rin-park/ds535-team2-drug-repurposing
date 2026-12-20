"""Step 11: pair-level automatic verdict for val/test (model-independent), combining all checks.
Trial-level problem codes (one evidence trial of one pair):
  hard (the trial is not evidence for this drug x node):
    A_ot      OT id is a different disease than the source text (manual/text_id_verdicts 'wrong')
    A_trial   trial's own disease is not the node disease (manual/a2_trial_node_verdicts 'wrong')
    C_mixed   evidence member of a grouped node is a different disease than the node name (manual/grouped_member_verdicts 'wrong')
    D_zero    results posted and 0 participants started in the drug's arm(s)
    E_periop  perioperative/procedural anaesthesia trial (manual/e_periop_verdicts 'wrong')
    F_comp    drug only in comparator arms (live record)
    G_drug    drug mapping wrong (manual/drug_map_verdicts 'wrong')
  soft (evidence weak):
    A_narrow  label narrower than the trial (text_id 'narrower' / a2 'narrower')    -- rule 2 X but same disease family
    A_weak    weak disease match (text_id/a2/grouped 'weak')
    D_multi   basket/platform/multi-cohort design, arm-level enrolment not confirmed
    E_weak    periop-like context judged weak
    F_bg      drug in every arm of an add-on design (common background) or GvHD prophylaxis context
    G_weak    drug mapping weak (class/mixture)
    H_planned trial not started (bench cls planned / ESTIMATED start)
Pair verdict (auto): error if every evidence trial has >=1 hard code; weak if every trial has >=1 code; else ok.
Output: out/pair_auto_{split}.csv and out/trial_codes.parquet
"""
import pandas as pd

from common import A, O, load

p, tv, dr, ds = load()
ev = pd.read_parquet(O / "ev_rows.parquet")
ev = ev[ev.split.isin(["test", "val"])]
L = pd.read_parquet(O / "link_member_rel.parquet")
L = L[L.split.isin(["test", "val"])]
t5 = pd.read_parquet(O / "trial_checks.parquet")
tf = pd.read_parquet(O / "trial_full_checks.parquet")
MAN = A / "manual"
tid = pd.read_csv(MAN / "text_id_verdicts.csv")
tid_map = {(a.lower(), b.lower()): v for a, b, v in zip(tid.text, tid.id_name, tid.verdict)}
gm = pd.read_csv(MAN / "grouped_member_verdicts.csv")
gm_map = {(a.lower(), b.lower()): v for a, b, v in zip(gm.node, gm.member_name, gm.verdict)}
a2 = pd.read_csv(MAN / "a2_trial_node_verdicts.csv")
a2_map = {(a, b.lower()): (v, c) for a, b, v, c in zip(a2.nct, a2.node, a2.verdict, a2.code.fillna(""))}
ep = pd.read_csv(MAN / "e_periop_verdicts.csv")
ep_map = {(a, b.lower(), c.lower()): v for a, b, c, v in zip(ep.nct, ep.drug, ep.node, ep.verdict)}
dm = pd.read_csv(MAN / "drug_map_verdicts.csv")
dmv = pd.read_csv(MAN / "d_multi_verdicts.csv")
frv = pd.read_csv(MAN / "f_role_verdicts.csv")
fr_map = {(a, b.lower()): (v, c) for a, b, v, c in zip(frv.nct, frv.drug, frv.verdict, frv.code.fillna(""))}


def d_lookup(nct, drug, node):
    """most specific matching row of manual/d_multi_verdicts (exact drug/node beats '*')."""
    c = dmv[(dmv.nct == nct) & dmv.drug.isin([drug, "*"]) & dmv.node.isin([node, "*"])]
    if not len(c):
        return None
    c = c.assign(spec=(c.drug != "*").astype(int) + (c.node != "*").astype(int)).sort_values("spec", ascending=False)
    return c.iloc[0]
dname = ds.set_index("disease_id").disease_name
drname = dr.set_index("drug_id").drug_name

key = ["drug_id", "disease_id", "nct"]
x = ev[key + ["split", "cls", "start_type"]].merge(
    t5[key + ["drug_texts", "f_comparator", "f_background", "f_gvhd", "role"]], on=key, how="left").merge(
    tf[key + ["live", "f_role", "f_gvhd", "res_started_drug", "res_drug_groups", "has_results", "d_multi", "drug_iv_names",
              "live_status", "live_start_type"]].rename(columns={"f_gvhd": "f_gvhd_live"}), on=key, how="left")
Lg = {k: g for k, g in L.groupby(key)}
rows = []
for r in x.itertuples(index=False):
    node = dname.get(r.disease_id, "")
    drug = drname.get(r.drug_id, "")
    hard, soft = [], []
    g = Lg.get((r.drug_id, r.disease_id, r.nct))
    # A_ot / A_narrow / A_weak from text->id, C from grouped member: trial is bad if ALL its in-node links are bad
    if g is not None and len(g):
        link_codes = []
        for t, mname, mrel in zip(g.text, g.member_name.fillna(""), g.member_rel):
            v = tid_map.get(((t or "").lower(), mname.lower()))
            c = None
            if v == "wrong":
                c = "A_ot"
            elif mrel in ("unrelated", "no_root") and gm_map.get((node.lower(), mname.lower())) == "wrong":
                c = "C_mixed"
            elif v in ("narrower",):
                c = "A_narrow"
            elif v in ("weak", "check") or (mrel in ("unrelated", "no_root") and gm_map.get((node.lower(), mname.lower())) == "weak"):
                c = "A_weak"
            link_codes.append(c)
        if all(link_codes):
            for c in sorted(set(link_codes)):
                (hard if c in ("A_ot", "C_mixed") else soft).append(c)
    v = a2_map.get((r.nct, node.lower()))
    if v:
        if v[0] == "wrong":
            hard.append(v[1] or "A_trial")
        elif v[0] in ("narrower",):
            soft.append("A_narrow")
        elif v[0] in ("weak", "check"):
            soft.append({"D_basket": "D_multi", "G_drug": "G_weak"}.get(v[1], "A_weak"))
    v = ep_map.get((r.nct, drug.lower(), node.lower()))
    if v == "wrong":
        hard.append("E_periop")
    elif v == "weak":
        soft.append("E_weak")
    if r.has_results is True and r.res_drug_groups and r.res_started_drug == 0:
        hard.append("D_zero")
    elif r.d_multi is True:
        soft.append("D_multi")
    role = r.f_role if isinstance(r.f_role, str) else r.role
    if role == "comparator_only":
        hard.append("F_comp")
    elif role in ("all_arms_addon",) or (role is None and r.f_background is True) or r.f_gvhd_live is True:
        soft.append("F_bg")
    dt = [s.strip().lower() for s in (r.drug_texts or "").split("|") if s.strip()]
    ivn = (r.drug_iv_names or "").lower()
    for d in dm[dm.drug == drug].itertuples():
        hit = (d.match_on == "ot_text" and d.source_text.lower() in dt) or (d.match_on == "iv" and d.source_text.lower() in ivn)
        if hit and d.verdict == "wrong":
            hard.append("G_drug")
        elif hit:
            soft.append("G_weak")
    if r.cls == "planned" or r.start_type == "ESTIMATED":
        soft.append("H_planned")
    if r.live_status == "WITHDRAWN":
        hard.append("H_withdrawn")
    fv = fr_map.get((r.nct, drug.lower()))
    if fv:
        hard = [c for c in hard if c != "F_comp"]
        soft = [c for c in soft if c != "F_bg"]
        if fv[0] == "wrong":
            hard.append(fv[1])
        elif fv[0] == "weak":
            soft.append(fv[1])
    dv = d_lookup(r.nct, drug, node)
    if dv is not None:
        if dv.verdict == "ok":
            soft = [c for c in soft if c not in ("D_multi", "F_bg")]
        elif dv.verdict == "wrong":
            hard.append(dv.code)
            soft = [c for c in soft if c != "D_multi"]
        else:
            soft = [c for c in soft if c != "D_multi"] + [dv.code]
    rows.append({**{k: getattr(r, k) for k in key}, "split": r.split, "hard": ";".join(sorted(set(hard))),
                 "soft": ";".join(sorted(set(soft))), "live_status": r.live_status, "live_start_type": r.live_start_type})
T = pd.DataFrame(rows)
T.to_parquet(O / "trial_codes.parquet")

lv = pd.read_parquet(O / "level_checks.parquet")
out = []
for (d, s, sp), g in T.groupby(["drug_id", "disease_id", "split"]):
    allhard = (g.hard != "").all()
    allany = ((g.hard != "") | (g.soft != "")).all()
    verdict = "error" if allhard else "weak" if allany else "ok"
    codes = sorted({c for v in g.hard for c in v.split(";") if c} | {c for v in g.soft for c in v.split(";") if c})
    out.append({"drug_id": d, "disease_id": s, "split": sp, "drug": drname.get(d), "disease": dname.get(s),
                "n_ev_trials": len(g), "auto_test_label": verdict, "codes_any": ";".join(codes),
                "codes_hard_all": ";".join(sorted(set.intersection(*[set(v.split(";")) - {""} for v in g.hard]))) if allhard else "",
                "ev_ncts": ";".join(g.nct), "planned_all": g.soft.str.contains("H_planned").all(),
                "live_status": ";".join(sorted(set(g.live_status.dropna())))})
P = pd.DataFrame(out).merge(lv, on=["drug_id", "disease_id", "split"], how="left")
try:
    k10 = pd.read_parquet(O / "k10_pairs.parquet")
    P = P.merge(k10[["drug_id", "disease_id", "searched", "k10_strong", "k10_weak"]], on=["drug_id", "disease_id"], how="left")
except FileNotFoundError:
    pass
for s in ["test", "val"]:
    q = P[P.split == s]
    q.to_csv(O / f"pair_auto_{s}.csv", index=False)
    print(s, len(q), q.auto_test_label.value_counts().to_dict())
    hc = pd.Series([c for v in q.codes_hard_all for c in v.split(";") if c]).value_counts().to_dict()
    print("  hard codes (pairs where every trial hard; a pair can have >1):", hc)
