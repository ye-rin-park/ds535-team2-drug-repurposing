"""Step 10: checks from the live CT.gov full record (cache/ctgov_full, fetched 2026-12-04) for val/test evidence trials.
  a2  node disease (member MONDO names/exact synonyms, incl. descendants) appears in CT.gov conditions/keywords/titles?
  d   results posted: participants STARTED in groups that mention the drug; multi-disease multi-arm design
  e   perioperative / procedural context (titles, conditions, keywords)
  f   drug arm role (live arms, with descriptions)
  g   intervention text of the drug looks like a different substance (extract, amide, conjugate, isotope, class name)
  h   live status / start type today
Output: out/trial_full_checks.parquet
"""
import json
import re

import pandas as pd
import pyarrow.parquet as pq

from common import C, O, OTD, load
from drugsyn import build, mentions, norm
from kw import ANES, CMP, GVHD, PERIOP  # noqa: F401  (same keyword sets as s05)

p, tv, dr, ds = load()
ev = pd.read_parquet(O / "ev_rows.parquet")
ev = ev[ev.split.isin(["test", "val"])]
L = pd.read_parquet(O / "ev_links.parquet")
names = build(dr)


from s10_terms import GENERIC, grams, nn, node_terms  # noqa: E402,F401


EXTRA = re.compile(r"extract|cannabis|hemp|amide|conjugate|analog|analogue|derivative|labell?ed|\b\d{2,3}\s?(lu|y|i|ga|f|tc|ra|ac)\b|"
                   r"lutetium|yttrium|iodine[- ]?1\d\d|radio|nanopartic|cells?\b|vaccine|inhibitors?\b|blockers?\b|antagonists?\b", re.I)
rows = []
lk = {k: g for k, g in L.groupby(["drug_id", "disease_id", "nct"])}
for r in ev.itertuples(index=False):
    f = C / "ctgov_full" / f"{r.nct}.json"
    d = {"drug_id": r.drug_id, "disease_id": r.disease_id, "nct": r.nct, "split": r.split}
    if not f.exists():
        d["live"] = False
        rows.append(d); continue
    j = json.loads(f.read_text(encoding="utf-8"))
    pr = j["protocolSection"]
    idm, st, cm = pr["identificationModule"], pr.get("statusModule", {}), pr.get("conditionsModule", {})
    de, am = pr.get("designModule", {}), pr.get("armsInterventionsModule", {})
    title = (idm.get("briefTitle") or "") + " | " + (idm.get("officialTitle") or "")
    conds = cm.get("conditions", []) or []
    kw = cm.get("keywords", []) or []
    nm = names.get(r.drug_id, {norm(r.drug_name)})
    d.update({"live": True, "title": title[:300], "conditions": " ; ".join(conds)[:300], "keywords": " ; ".join(kw)[:200],
              "live_status": st.get("overallStatus"), "live_start": st.get("startDateStruct", {}).get("date"),
              "live_start_type": st.get("startDateStruct", {}).get("type"), "submitted": st.get("studyFirstSubmitDate"),
              "why_stopped": st.get("whyStopped"), "study_type": de.get("studyType"),
              "purpose": de.get("designInfo", {}).get("primaryPurpose"), "phases": ",".join(de.get("phases", []) or []),
              "enroll": de.get("enrollmentInfo", {}).get("count"), "enroll_type": de.get("enrollmentInfo", {}).get("type"),
              "n_conditions": len(conds)})
    # a2
    gs = grams(" ; ".join(conds + kw) + " ; " + title)
    hit = node_terms(r.disease_id) & gs
    d["a2_node_in_trial"] = bool(hit)
    d["a2_hit"] = ";".join(sorted(hit, key=len, reverse=True)[:3])
    # second level: inclusion criteria (text before 'Exclusion') + brief summary
    elig = (pr.get("eligibilityModule", {}).get("eligibilityCriteria") or "")
    incl = re.split(r"exclusion criteria", elig, flags=re.I)[0]
    summ = pr.get("descriptionModule", {}).get("briefSummary") or ""
    hit2 = node_terms(r.disease_id) & grams(incl + " ; " + summ)
    d["a2_node_in_incl_or_summary"] = bool(hit2)
    d["a2_hit2"] = ";".join(sorted(hit2, key=len, reverse=True)[:3])
    # e
    ctx = title + " " + " ".join(conds) + " " + " ".join(kw)
    d["e_periop_ctx"] = bool(PERIOP.search(ctx))
    # f / g
    groups = am.get("armGroups", []) or []
    ivs = am.get("interventions", []) or []
    g_ = lk.get((r.drug_id, r.disease_id, r.nct))
    dtexts = sorted({t for x in (g_.drug_texts if g_ is not None else []) for t in (x or "").split("|") if t})
    PLC = re.compile(r"placebo|vehicle|sham|matching|dummy|inactive", re.I)
    drug_ivs = [i for i in ivs if not PLC.search(i.get("name") or "") and (
        any(mentions(x, nm) for x in [i.get("name") or ""] + list(i.get("otherNames") or []))
        or any(norm(t) == norm(i.get("name")) for t in dtexts))]
    d["drug_iv_names"] = " ; ".join((i.get("type") or "") + ":" + (i.get("name") or "") for i in drug_ivs)[:300]
    d["g_suspect_iv"] = any(EXTRA.search(i.get("name") or "") for i in drug_ivs)
    labels = set()
    for i in drug_ivs:
        labels |= set(i.get("armGroupLabels") or [])
    for g in groups:
        ivn = [v for v in g.get("interventionNames") or [] if not PLC.search(v)]
        if any(mentions(v, nm) for v in ivn):
            labels.add(g.get("label"))
        elif not (g.get("interventionNames") or []) and not PLC.search((g.get("label") or "") + " " + (g.get("type") or "")) and (
                mentions(g.get("description") or "", nm) or mentions(g.get("label") or "", nm)):
            labels.add(g.get("label"))  # arm without listed interventions: fall back to its text
    in_arms = [g for g in groups if g.get("label") in labels]
    d["n_arms"] = len(groups)
    d["drug_arms"] = " ; ".join(f"{g.get('type')}:{g.get('label')}" for g in in_arms)[:400]
    types = {g.get("type") for g in in_arms}
    other = [i for i in ivs if i not in drug_ivs and i.get("type") in ("DRUG", "BIOLOGICAL", "COMBINATION_PRODUCT")]
    vary = any(0 < len(set(i.get("armGroupLabels") or [])) < len(groups) for i in other)
    if not groups:
        role = "no_arm_info"
    elif not in_arms:
        role = "unmatched"
    elif len(groups) >= 2 and len(in_arms) == len(groups):
        role = "all_arms_addon" if vary else "all_arms"
    elif types <= CMP and any(g.get("type") == "EXPERIMENTAL" for g in groups if g not in in_arms):
        role = "comparator_only"
    else:
        role = "tested"
    d["f_role"] = role
    d["f_gvhd"] = any(GVHD.search((g.get("description") or "") + " " + (g.get("label") or "")) for g in in_arms) or any(
        GVHD.search(i.get("description") or "") for i in drug_ivs)
    # d: results
    rs = j.get("resultsSection")
    d["has_results"] = bool(rs)
    if rs:
        pf = rs.get("participantFlowModule", {})
        gm = {g["id"]: (g.get("title") or "") + " " + (g.get("description") or "") for g in pf.get("groups", [])}
        started = {}  # max STARTED over all periods (a group may enter only in a later period, e.g. maintenance)
        for per in pf.get("periods", []):
            for m in per.get("milestones", []):
                if m.get("type") == "STARTED":
                    for a in m.get("achievements", []):
                        try:
                            v = int(a.get("numSubjects") or 0)
                        except ValueError:
                            v = 0
                        started[a.get("groupId")] = max(started.get(a.get("groupId"), 0), v)
        dg = [g for g in gm if mentions(gm[g], nm)]
        d["res_groups"] = len(gm)
        d["res_started_total"] = sum(v or 0 for v in started.values()) if started else None
        d["res_drug_groups"] = len(dg)
        d["res_started_drug"] = sum(started.get(g) or 0 for g in dg) if dg else None
        d["res_groups_txt"] = " ; ".join(f"{gm[g][:60]}={started.get(g)}" for g in gm)[:500]
    # multi-disease multi-arm design: drug only in some arms and arm text names a disease
    d["d_multi"] = (len(conds) >= 3 and len(groups) >= 3 and 0 < len(in_arms) < len(groups)) or bool(
        re.search(r"basket|platform|umbrella|master protocol|multi-?cohort|multiple tumou?r types", title, re.I))
    rows.append(d)
t = pd.DataFrame(rows)
t.to_parquet(O / "trial_full_checks.parquet")
print(len(t), "live", t.live.sum())
for s in ["test", "val"]:
    x = t[t.split == s]
    print(s, "a2 node not in cond/title:", (x.a2_node_in_trial == False).sum(), "nor in inclusion/summary:", ((x.a2_node_in_trial == False) & (x.a2_node_in_incl_or_summary == False)).sum(), "| roles", x.f_role.value_counts().to_dict(),
          "| d_multi", x.d_multi.sum(), "| results & drug started 0:", (x.res_started_drug == 0).sum(),
          "| g suspect iv", x.g_suspect_iv.sum(), "| live status", x.live_status.value_counts().to_dict())
