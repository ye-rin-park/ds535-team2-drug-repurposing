"""Step 5: checks from the build's CT.gov snapshot (work/ctgov_status_arms_design.jsonl.gz, fetched 2026-11-11) for
every evidence trial of train/val/test pairs:
  (e) perioperative / anaesthesia / procedural-sedation trial (title keywords) and anaesthetic-type drug
  (f) drug role in arms: comparator-only, in every arm (add-on background), GvHD prophylaxis
  (g) OT drugFromSource text vs DrugBank/ChEMBL names
  (h) planned / estimated start (trial_evidence cls, start_type)
Output: out/trial_checks.parquet (pair x nct), out/pair_checks_offline.parquet (pair-level: flag only if ALL evidence
trials of the pair are flagged, plus 'any' counts).
"""
import gzip
import json
import re

import pandas as pd

from common import O, W, load
from drugsyn import build, core, mentions, norm

p, tv, dr, ds = load()
ev = pd.read_parquet(O / "ev_rows.parquet")
L = pd.read_parquet(O / "ev_links.parquet")
need = set(ev.nct)
snap = {}
with gzip.open(W / "ctgov_status_arms_design.jsonl.gz", "rt", encoding="utf-8") as f:
    for line in f:
        o = json.loads(line)
        if o["nct"] in need:
            ps = o["study"].get("protocolSection", {})
            idm = ps.get("identificationModule", {})
            snap[o["nct"]] = {"title": (idm.get("briefTitle") or "") + " || " + (idm.get("officialTitle") or ""),
                              "arms": ps.get("armsInterventionsModule", {}),
                              "purpose": ps.get("designModule", {}).get("designInfo", {}).get("primaryPurpose"),
                              "enroll": ps.get("designModule", {}).get("enrollmentInfo", {})}
print("snapshot records", len(snap), "of", len(need))
names = build(dr)

from kw import ANES, CMP, GVHD, PERIOP  # noqa: E402

def arm_role(arms, nm, dtexts):
    ivs = arms.get("interventions", []) or []
    groups = arms.get("armGroups", []) or []
    def iv_is_drug(i):
        s = [i.get("name") or ""] + list(i.get("otherNames") or [])
        if any(mentions(x, nm) for x in s):
            return True
        return any(t and norm(t) in [norm(x) for x in s] for t in dtexts)
    drug_ivs = [i for i in ivs if iv_is_drug(i)]
    labels = set()
    for i in drug_ivs:
        labels |= set(i.get("armGroupLabels") or [])
    key = {f"{i.get('type','').title()}: {i.get('name')}".lower() for i in drug_ivs}
    for g in groups:
        ivn = {x.lower() for x in g.get("interventionNames") or []}
        if ivn & key or mentions(g.get("description") or "", nm) or mentions(g.get("label") or "", nm):
            labels.add(g.get("label"))
    if not groups:
        return {"n_arms": 0, "drug_arms": "", "role": "no_arm_info" if drug_ivs else "unmatched", "other_vary": False}
    in_arms = [g for g in groups if g.get("label") in labels]
    types = {g.get("type") for g in in_arms}
    if not in_arms:
        role = "unmatched"
    elif len(groups) >= 2 and len(in_arms) == len(groups):
        role = "all_arms"
    elif types <= CMP and any(g.get("type") == "EXPERIMENTAL" for g in groups if g not in in_arms):
        role = "comparator_only"
    else:
        role = "tested"
    # does some other drug/biological differ between arms? (add-on design)
    other = [i for i in ivs if i not in drug_ivs and (i.get("type") in ("DRUG", "BIOLOGICAL", "COMBINATION_PRODUCT"))]
    vary = any(0 < len(set(i.get("armGroupLabels") or [])) < len(groups) for i in other)
    gv = any(GVHD.search((g.get("description") or "") + " " + (g.get("label") or "")) for g in in_arms) or any(
        GVHD.search(i.get("description") or "") for i in drug_ivs)
    return {"n_arms": len(groups), "drug_arms": " ; ".join(f"{g.get('type')}:{g.get('label')}" for g in in_arms)[:400],
            "role": role, "other_vary": vary, "gvhd_ctx": gv}


rows = []
Lg = L.groupby(["drug_id", "disease_id", "nct"])
lk = {k: g for k, g in Lg}
for r in ev.itertuples(index=False):
    s = snap.get(r.nct)
    g = lk.get((r.drug_id, r.disease_id, r.nct))
    dtexts = sorted({t for x in (g.drug_texts if g is not None else []) for t in (x or "").split("|") if t})
    nm = names.get(r.drug_id, {norm(r.drug_name)})
    d = {"drug_id": r.drug_id, "disease_id": r.disease_id, "nct": r.nct, "split": r.split, "drug_name": r.drug_name,
         "disease_name": r.disease_name, "cls": r.cls, "start_type": r.start_type, "status": r.status,
         "start": r.start, "reg": r.reg, "roles_bench": r.roles, "purpose": r.purpose, "ot_texts": " | ".join(sorted(set(g.text))) if g is not None else "",
         "drug_texts": " | ".join(dtexts)}
    # (g) drug text check
    d["drug_text_match"] = all(core(t) in nm or norm(t) in nm or mentions(t, nm) for t in dtexts) if dtexts else None
    if s:
        d["title"] = s["title"][:400]
        d["periop_title"] = bool(PERIOP.search(s["title"]))
        d.update(arm_role(s["arms"], nm, dtexts))
        d["enroll"] = s["enroll"].get("count")
        d["enroll_type"] = s["enroll"].get("type")
    d["anes_drug"] = norm(r.drug_name) in ANES or any(n in ANES for n in nm)
    d["planned"] = r.cls == "planned" or (r.start_type == "ESTIMATED")
    rows.append(d)
t = pd.DataFrame(rows)
t["gvhd_ctx"] = t.get("gvhd_ctx", False).fillna(False)
t["f_comparator"] = t.role.eq("comparator_only")
t["f_background"] = t.role.eq("all_arms") & t.other_vary.fillna(False)
t["f_gvhd"] = t.gvhd_ctx & ~t.disease_name.str.contains("graft", case=False, na=False)
t["f_periop"] = t.periop_title.fillna(False) & t.anes_drug
t["f_drugmap"] = t.drug_text_match.eq(False)
t.to_parquet(O / "trial_checks.parquet")
F = ["f_comparator", "f_background", "f_gvhd", "f_periop", "f_drugmap", "planned"]
agg = t.groupby(["drug_id", "disease_id", "split", "drug_name", "disease_name"]).agg(
    n_ev=("nct", "size"), **{c + "_all": (c, "all") for c in F}, **{c + "_any": (c, "any") for c in F}).reset_index()
agg.to_parquet(O / "pair_checks_offline.parquet")
print(t.role.value_counts(dropna=False).to_dict())
for s_ in ["test", "val", "train"]:
    a = agg[agg.split == s_]
    print(s_, len(a), {c: int(a[c + "_all"].sum()) for c in F})
