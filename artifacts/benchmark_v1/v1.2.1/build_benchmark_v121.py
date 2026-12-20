"""Build Benchmark v1.2.1 (frozen 2026-11-13 = rc2 rules; rc 2026-11-11 + Jihyeon 11/12 review: C1/C2/QT fixes, R6 malignant
exception, healthy-volunteer trials, 71 manual rows) = frozen v1.2 + label rules R1-R9 (recommended options) from the
11/10-11/11 label audit (261111/decision_agenda_v1.2.1_261111.md, data_integrity_summary_261111.md 4.6).

Graph, nodes, drug_targets, disease_genes, graph_masked_edges and the two snapshot files are copied unchanged from the
frozen v1.2 package (sha256-checked). Only pairs / drugs / diseases are recomputed.

Pair evidence = the same OT 26.09 clinical_indication -> clinical_report links the v1.2 build uses (261022 mapping, no
salt-parent mapping; R7 is NOT applied in this rc). Each CT.gov report is joined to a fresh CT.gov API v2 pull
(work/ctgov_*.jsonl.gz, fetched 2026-11-11).

Trial-level rules
  content_ok  : drug is really tested in the trial, i.e. NOT (C1) class-expanded text only, (C2) placebo/sham arm only,
                QT-study positive control, (R6) transplant conditioning drug, (R4) primary purpose SUPPORTIVE_CARE
  study type  : INTERVENTIONAL is label evidence; OBSERVATIONAL only shows the hypothesis was public (R5)
  status class: started   = start type ACTUAL (or no start but COMPLETED/TERMINATED)      date = min(registration, start)
                planned   = not started, NOT_YET_RECRUITING / RECRUITING(estimated) ...   date = registration
                abandoned = WITHDRAWN, or SUSPENDED/UNKNOWN/TERMINATED without actual start  date = registration
                not_evidence = expanded access / marketing status
Pair-level rules (first match wins)
  manual_overrides.csv (FDA label before cutoff, published trials, subtype enrolment, D2)       -> known / exclude
  known   : PrimeKG 2021 indication/off-label, OT 21.06 snapshot whose evidence is not only unstarted trials,
            PMDA year <= 2020 (v1.2 extra_known), or a started content-ok interventional trial dated <= t_train
  hold    : any content-ok trial (incl. observational / planned / abandoned) public <= t_train      (R1)
            OT 21.06 snapshot pair whose CT.gov references had not started by t_train              (R1, known side)
  future  : earliest started-or-planned content-ok interventional trial date -> val / test (R1 date)
            flag_planned_only when no such trial has started (kept as positive, R1)
  hold    : observational only (R5); exclude: abandoned only, class-expanded only, placebo only, QT control, conditioning
  hold    : undated non-CT.gov evidence only (v1.2 unknown rule)
Flags (positives kept, sensitivity only): flag_planned_only, flag_comparator_only (C5), flag_r4_candidate (R4: disease
text only in title/description or nowhere and no TREATMENT-purpose trial), flag_level3 = r4_candidate | comparator_only.

Usage: python build_benchmark_v121.py [--base 261105/Benchmark_v1.2] [--work work] [--out-dir .]
"""
from __future__ import annotations

import argparse, gzip, hashlib, json, re, shutil, sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
G = HERE.parents[1]
VERSION = "benchmark_v1.2.1"
T_TRAIN, T_VAL, T_TEST = pd.Timestamp("2021-06-30"), pd.Timestamp("2022-12-31"), pd.Timestamp("2026-09-30")
PH2_PLUS = {"PHASE_2", "PHASE_2_3", "PHASE_3", "PHASE_4", "APPROVAL", "PREAPPROVAL"}
COPY_UNCHANGED = ["nodes", "graph_train", "graph_masked_edges", "drug_targets", "disease_genes", "primekg_treat_pairs", "ot2106_pairs"]
NOT_TRIAL = {"AVAILABLE", "NO_LONGER_AVAILABLE", "APPROVED_FOR_MARKETING", "TEMPORARILY_NOT_AVAILABLE", "WITHHELD"}
COND_DRUGS = {"DB01008", "DB11853", "DB04572", "DB01073", "DB01042", "DB00531"}  # busulfan treosulfan thiotepa fludarabine melphalan cyclophosphamide
COND_RE = re.compile(r"condition|preparative|myeloablat|transplant|hsct|stem cell infusion", re.I)
QT_RE = re.compile(r"\bQTc?\b|thorough QT|QT/QTc", re.I)
PLACEBO_RE = re.compile(r"placebo|sham|saline|vehicle|dummy|inactive|sugar pill|normal salin", re.I)  # rc2: C2 needs a placebo word
HEALTHY_RE = re.compile(r"\bhealthy\s+(?:\w+\s+){0,2}(?:volunteers?|subjects?|participants?|adults?|men|women|males?|females?|individuals?)\b", re.I)
PATIENT_RE = re.compile(r"patient|subjects? with|participants? with|people with|individuals? with|\band\b.*(?:disease|disorder|syndrome|cancer)", re.I)
LYMPHO_RE = re.compile(r"lympho-?\s?deplet|\bCAR[- ]?T\b|chimeric antigen|\bTILs?\b|tumou?r[- ]infiltrating lymph|adoptive (?:cell|T)", re.I)
# rc2: healthy-volunteer trial = title says healthy volunteers and does not also enrol patients (PK/DDI/BE in patients stays evidence)
MALIGN_RE = re.compile(r"cancer|carcinoma|lymphoma|leuk(?:a)?emia|myeloma|sarcoma|blastoma|melanoma|malignan|neoplasm|tumou?r|"
                       r"myelodysplastic|myeloproliferative|macroglobulin|mesothelioma|glioma|seminoma|germ cell|plasmacytoma|"
                       r"histiocytosis|mastocytosis|thrombocythemia|polycythemia|myelofibrosis|lymphoproliferative|"
                       r"mycosis fungoides|sezary|poems syndrome", re.I)  # rc2: R6 malignant exception (K9)
STOP = {"the", "and", "with", "of", "in", "for", "or", "to", "a", "an", "patients", "disease", "disorder", "syndrome", "type",
        "stage", "adult", "adults", "chronic", "acute", "advanced", "primary"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def read_ct(paths) -> tuple[dict, list]:
    out, times = {}, []
    for p in paths:
        if not p.exists():
            continue
        with gzip.open(p, "rt") as f:
            for line in f:
                r = json.loads(line)
                times.append(r["fetched_at"])
                s = r["study"]
                out[r["nct"]] = s if s is None else {**s.get("protocolSection", {}), "_derived": s.get("derivedSection", {})}
    return out, times


def d(x):  # 'YYYY-MM' -> Timestamp (first of month)
    if not x:
        return pd.NaT
    return pd.Timestamp(x + "-01" if len(x) == 7 else x)


def norm(s):
    return re.sub(r"[^a-z0-9]+", " ", str(s).lower()).strip()


def norm2(s):
    s = re.sub(r"[^a-z0-9]+", " ", str(s).lower().replace("’", "'"))
    return " ".join(w[:-1] if len(w) > 4 and w.endswith("s") else w for w in s.split())


def found(term, text):
    nt, tx = norm2(term), " " + norm2(text) + " "
    if not nt:
        return False
    if " " + nt + " " in tx:
        return True
    tk = [w for w in nt.split() if w not in STOP and len(w) >= 3]
    return bool(tk) and all(" " + w in tx for w in tk)


def trial_class(s, ot_date):
    """(class, date, reg, start, start_type, status)"""
    if s is None:  # not returned by the API: fall back to the OT start date
        return ("started" if pd.notna(ot_date) and ot_date <= T_TEST else "missing"), ot_date, pd.NaT, ot_date, None, None
    st = s.get("statusModule", {})
    status = st.get("overallStatus")
    sd = st.get("startDateStruct", {}) or {}
    reg, start, typ = d(st.get("studyFirstSubmitDate")), d(sd.get("date")), sd.get("type")
    stype = (s.get("designModule", {}) or {}).get("studyType")
    if stype == "EXPANDED_ACCESS" or status in NOT_TRIAL:
        return "not_evidence", reg, reg, start, typ, status
    if status == "WITHDRAWN":
        return "abandoned", reg, reg, start, typ, status
    # legacy records (no start-date type element): a recorded start date counts as started unless not yet recruiting;
    # without a start date, only COMPLETED / TERMINATED count as started
    legacy_started = typ is None and ((pd.notna(start) and status != "NOT_YET_RECRUITING") or status in {"COMPLETED", "TERMINATED"})
    if typ == "ACTUAL" or legacy_started:
        return "started", min(x for x in (reg, start) if pd.notna(x)) if pd.notna(reg) or pd.notna(start) else pd.NaT, reg, start, typ, status
    if status in {"SUSPENDED", "UNKNOWN", "TERMINATED"}:
        return "abandoned", reg, reg, start, typ, status
    return "planned", reg, reg, start, typ, status


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", type=Path, default=G / "261105/Benchmark_v1.2")
    ap.add_argument("--work", type=Path, default=HERE / "work")
    ap.add_argument("--out-dir", type=Path, default=HERE)
    a = ap.parse_args(argv)
    base, work, out = a.base.resolve(), a.work.resolve(), a.out_dir.resolve()
    dd = out / "data"
    dd.mkdir(parents=True, exist_ok=True)
    checks: dict[str, dict] = {}

    # --- base package (frozen v1.2), sha-checked
    man = pd.read_csv(base / "manifest.csv")
    bad = [f for f, h in zip(man.file, man.sha256) if sha256(base / f) != h]
    checks["base_v12_manifest"] = {"status": "pass" if not bad else "fail", "mismatch": bad}
    B = {n: pd.read_parquet(base / "data" / f"{n}.parquet") for n in COPY_UNCHANGED + ["pairs", "drugs", "diseases"]}
    nodes, p12 = B["nodes"], B["pairs"].copy()
    c1d = pd.read_csv(HERE / "c1_text_decisions.csv")
    C1_OK = {norm(t) for t in c1d.loc[c1d.decision == "components_ok", "text"]}  # rc2: regimen / defined combination, not a class
    dname = nodes.set_index("node_id").node_name

    # --- evidence links (step1) + CT.gov pull
    L = pd.read_parquet(work / "evidence_links.parquet")
    ct, fetched = read_ct([work / "ctgov_status_arms_design.jsonl.gz", work / "ctgov_ot2106_extra.jsonl.gz"])
    rec, _ = read_ct([work / "ctgov_records_future.jsonl.gz"])
    L = L[L.source == "ClinicalTrials.gov"].copy()
    L["nct"] = L.report.str.upper()

    rows = []
    for r in L.itertuples(index=False):
        s = ct.get(r.nct)
        cls, date, reg, start, typ, status = trial_class(s, r.date if r.valid else pd.NaT)
        drugs = json.loads(r.drugs)
        per_text: dict = {}
        for x in drugs:
            per_text.setdefault(x.get("drugFromSource"), set()).add(x.get("drugId"))
        src = {x.get("drugFromSource") for x in drugs if x.get("drugId") == r.drugId_ot}
        class_exp = bool(src) and all(len(per_text.get(t, set())) >= 3 and norm(t) not in C1_OK for t in src)
        roles, txt, arm_txt, title = set(), "", "", r.title if isinstance(r.title, str) else ""
        if s is not None:
            am = s.get("armsInterventionsModule", {}) or {}
            ivs = am.get("interventions", []) or []
            terms = {t for t in ({norm(t) for t in src if t} | {norm(dname.get(r.drug, ""))}) if len(t) >= 4}
            hit = [iv for iv in ivs if any(t in norm(iv.get("name", "") + " " + " ".join(iv.get("otherNames", []) or [])) for t in terms)]
            names = {iv.get("type", "").title() + ": " + iv.get("name", "") for iv in hit} | {iv.get("name", "") for iv in hit}
            for g in am.get("armGroups", []) or []:
                gi = set(g.get("interventionNames", []) or [])
                if gi & names or any(any(t in norm(x) for t in terms) for x in gi):
                    roles.add(g.get("type", "?"))
                    arm_txt += " " + (g.get("label") or "") + " " + (g.get("description") or "")
            txt = " ".join((iv.get("description") or "") for iv in hit) + " " + " ".join((g.get("description") or "") for g in am.get("armGroups", []) or [])
            idm = s.get("identificationModule", {})
            title = " ".join([title, idm.get("briefTitle", "") or "", idm.get("officialTitle", "") or ""])
        stype = ((s or {}).get("designModule", {}) or {}).get("studyType") or r.trialStudyType
        purpose = ((((s or {}).get("designModule", {}) or {}).get("designInfo", {}) or {}).get("primaryPurpose")) or r.trialPrimaryPurpose
        arm_txt += " " + " ".join(iv.get("name", "") + " " + (iv.get("description") or "") for iv in hit) if s is not None else ""
        placebo = bool(roles) and roles <= {"PLACEBO_COMPARATOR", "SHAM_COMPARATOR"} and bool(PLACEBO_RE.search(arm_txt))
        qt = bool(QT_RE.search(title)) and bool(roles) and "EXPERIMENTAL" not in roles and stype != "OBSERVATIONAL"
        lymphodep = bool(LYMPHO_RE.search(txt + " " + title))  # lymphodepletion before CAR-T / TIL: never evidence (JH S10)
        cond = r.drug in COND_DRUGS and (lymphodep or (bool(COND_RE.search(txt)) and not MALIGN_RE.search(str(dname.get(r.disease, "")))))
        healthy = bool(HEALTHY_RE.search(title)) and not PATIENT_RE.search(title)
        dfs = [x.get("diseaseFromSource") for x in json.loads(r.diseases) if x.get("diseaseId") == r.diseaseId_ot]
        rows.append((r.drug, r.disease, r.nct, r.clinicalStage, cls, date, reg, start, typ, status, stype, purpose,
                     class_exp, placebo, qt, cond, healthy, "|".join(sorted(roles)), " || ".join(t for t in dfs if t)))
    T = pd.DataFrame(rows, columns=["drug", "disease", "nct", "stage", "cls", "date", "reg", "start", "start_type", "status",
                                    "study_type", "purpose", "class_expanded", "placebo_only", "qt_control", "conditioning", "healthy_volunteer",
                                    "roles", "disease_from_source"]).drop_duplicates(["drug", "disease", "nct"])
    T["supportive"] = T.purpose.fillna("").str.upper().eq("SUPPORTIVE_CARE")  # R4 (11/11): supportive-care trial is not treatment evidence
    T["content_ok"] = ~(T.class_expanded | T.placebo_only | T.qt_control | T.conditioning | T.supportive | T.healthy_volunteer)
    T["interventional"] = T.study_type.fillna("INTERVENTIONAL").eq("INTERVENTIONAL")
    T["ev"] = T.content_ok & T.interventional & T.cls.isin(["started", "planned"])
    T["pub"] = T.content_ok & ~T.cls.isin(["not_evidence", "missing"])

    # R4 text level for evidence trials (needs records; NaN if record missing)
    def level(r):
        s = rec.get(r.nct)
        if s is None or not r.disease_from_source:
            return np.nan
        cm, cb = s.get("conditionsModule", {}) or {}, s.get("_derived", {}).get("conditionBrowseModule", {}) or {}
        mesh = [m.get("term", "") for m in cb.get("meshes", []) or []] + [m.get("term", "") for m in cb.get("ancestors", []) or []]
        cond = " ; ".join((cm.get("conditions") or []) + (cm.get("keywords") or []) + mesh)
        elig = (s.get("eligibilityModule", {}) or {}).get("eligibilityCriteria", "") or ""
        idm, dm = s.get("identificationModule", {}), s.get("descriptionModule", {}) or {}
        text = " ; ".join([idm.get("briefTitle", "") or "", idm.get("officialTitle", "") or "", dm.get("briefSummary", "") or "", dm.get("detailedDescription", "") or ""])
        terms = r.disease_from_source.split(" || ")
        return 0 if any(found(t, cond) for t in terms) else 1 if any(found(t, elig) for t in terms) else 2 if any(found(t, text) for t in terms) else 3
    T["text_level"] = [level(r) if r.ev else np.nan for r in T.itertuples(index=False)]

    # --- pair aggregation
    k = ["drug", "disease"]
    ev, pub = T[T.ev], T[T.pub]
    agg = pd.DataFrame(index=pd.MultiIndex.from_frame(T[k].drop_duplicates()))
    agg["known_ct"] = ev[(ev.cls == "started") & (ev.date <= T_TRAIN)].groupby(k).size().reindex(agg.index).fillna(0) > 0
    agg["pre_public"] = pub[pub.date <= T_TRAIN].groupby(k).size().reindex(agg.index).fillna(0) > 0
    pp = pub[(pub.date <= T_TRAIN)]
    agg["pre_public_obs_only"] = (pp.groupby(k).interventional.apply(lambda s: (~s).all()).reindex(agg.index).fillna(False)).astype(bool)
    fut = ev[ev.date > T_TRAIN]
    agg["fut_date"] = fut.groupby(k).date.min()
    agg["fut_date_ph2p"] = fut[fut.stage.isin(PH2_PLUS)].groupby(k).date.min()
    agg["n_started_fut"] = fut[(fut.cls == "started") & (fut.date <= T_TEST)].groupby(k).size().reindex(agg.index).fillna(0)
    agg["comparator_only"] = fut.groupby(k).roles.apply(lambda s: (s == "ACTIVE_COMPARATOR").all()).reindex(agg.index).fillna(False)
    tl = fut.groupby(k).text_level.min()
    treat = fut.groupby(k).purpose.apply(lambda s: s.fillna("").str.upper().eq("TREATMENT").any())
    agg["supportive_only"] = fut.groupby(k).purpose.apply(lambda s: s.fillna("").str.upper().eq("SUPPORTIVE_CARE").all()).reindex(agg.index).fillna(False)
    agg["r4_any"] = (tl >= 2).reindex(agg.index).fillna(False)
    agg["r4_candidate"] = ((tl >= 2) & ~treat).reindex(agg.index).fillna(False)
    agg["r4_text_missing"] = fut.groupby(k).text_level.apply(lambda s: s.isna().all()).reindex(agg.index).fillna(False)
    g = T.groupby(k)
    def why_none(x):
        if x.class_expanded.all():
            return "exclude", "C1_class_expanded_only"
        if x.placebo_only.all():
            return "exclude", "C2_placebo_only"
        if (x.qt_control | ~x.content_ok).all() and x.qt_control.any():
            return "exclude", "QT_positive_control_only"
        if (x.conditioning | ~x.content_ok).all() and x.conditioning.any():
            return "exclude", "R6_conditioning_only"
        if (x.supportive | ~x.content_ok).all() and x.supportive.any():
            return "exclude", "R4_supportive_care_only"
        if (x.healthy_volunteer | ~x.content_ok).all() and x.healthy_volunteer.any():
            return "exclude", "healthy_volunteer_only"
        if (x.content_ok & ~x.interventional & ~x.cls.isin(["not_evidence", "missing"])).any():
            return "hold", "R5_observational_only"
        if (x.content_ok & x.cls.eq("abandoned")).any():
            return "exclude", "R1_withdrawn_or_stopped_only"
        if not x.content_ok.any():
            return "exclude", "content_excluded_mixed"
        return "exclude", "no_trial_evidence"
    agg[["none_kind", "none_reason"]] = pd.DataFrame(g.apply(why_none).tolist(), index=g.size().index).reindex(agg.index)
    agg = agg.reset_index()

    # --- snapshot (known side): OT 21.06 references
    refs = pd.read_parquet(work / "ot2106_refs.parquet")
    refs["nct"] = refs.ref_id.astype(str).str.upper()
    def started_pre(n):
        c, dt, *_ = trial_class(ct.get(n, None), pd.NaT) if n in ct else ("missing", pd.NaT)
        return c in ("started", "missing") and (c == "missing" or (pd.notna(dt) and dt <= T_TRAIN))
    refs["ok"] = np.where(refs.source != "ClinicalTrials", True, [started_pre(n) for n in refs.nct])
    ot_ok = refs.groupby(["drug", "disease"]).ok.any().rename("ot2106_ok").reset_index()

    # --- pair status
    P = p12.copy()
    P = P.merge(agg.rename(columns={"drug": "drug_id", "disease": "disease_id"}), on=["drug_id", "disease_id"], how="left")
    P = P.merge(ot_ok.rename(columns={"drug": "drug_id", "disease": "disease_id"}), on=["drug_id", "disease_id"], how="left")
    P["ot2106_ok"] = P.ot2106_ok.fillna(True)
    P["pre_public_obs_only"] = P.pre_public_obs_only.fillna(False).astype(bool)
    for c in ("known_ct", "pre_public", "comparator_only", "supportive_only", "r4_any", "r4_candidate", "r4_text_missing"):
        P[c] = P[c].fillna(False).astype(bool)
    pmda = P.extra_known & P.known_source.str.contains("pmda_year")
    status, reason, kind, date = [], [], [], []
    for r in P.itertuples(index=False):
        if r.primekg_treat:
            status.append("known"); reason.append("known_primekg_2021"); kind.append(""); date.append(pd.NaT); continue
        if r.ot2106 and r.ot2106_ok:
            status.append("known"); reason.append("known_ot2106"); kind.append(""); date.append(pd.NaT); continue
        if r.known_ct:
            status.append("known"); reason.append("known_trial_pre_cutoff"); kind.append(""); date.append(pd.NaT); continue
        if r.extra_known and "pmda_year" in r.known_source:
            status.append("known"); reason.append("known_pmda_year"); kind.append(""); date.append(pd.NaT); continue
        if r.pre_public:
            status.append("unknown"); reason.append("R1_observational_public_before_cutoff" if r.pre_public_obs_only else "R1_hypothesis_public_before_cutoff")
            kind.append("hold"); date.append(pd.NaT); continue
        if r.ot2106 and not r.ot2106_ok:
            status.append("unknown"); reason.append("R1_snapshot_trials_not_started"); kind.append("hold"); date.append(pd.NaT); continue
        if pd.notna(r.fut_date):
            status.append("future"); reason.append("future"); kind.append(""); date.append(r.fut_date); continue
        if isinstance(r.none_kind, str):
            status.append("unknown"); reason.append(r.none_reason); kind.append(r.none_kind); date.append(pd.NaT); continue
        status.append("unknown"); reason.append("undated_non_ctgov_only"); kind.append("hold"); date.append(pd.NaT)
    P["status"], P["v121_reason"], P["unknown_kind"], P["first_date_v121"] = status, reason, kind, date
    # manual overrides
    mo = pd.read_csv(HERE / "manual_overrides.csv")
    keyp = pd.MultiIndex.from_frame(P[["drug_index", "disease_index"]])
    for r in mo.itertuples(index=False):
        i = keyp.get_loc((r.drug_index, r.disease_index))
        if r.action == "known":
            P.loc[i, ["status", "v121_reason", "unknown_kind"]] = ["known", f"manual_{r.rule}", ""]
        else:
            P.loc[i, ["status", "v121_reason", "unknown_kind"]] = ["unknown", f"manual_{r.rule}", "exclude"]
        P.loc[i, "first_date_v121"] = pd.NaT
    fd = P.first_date_v121
    P["split"] = np.select([P.status == "known", P.status == "unknown", fd <= T_VAL, fd <= T_TEST], ["train", "unknown", "val", "test"], "unknown")
    late = (P.status == "future") & (fd > T_TEST)
    P.loc[late, ["status", "v121_reason", "unknown_kind"]] = ["unknown", "after_test_window", "hold"]
    fut_mask = P.split.isin(["val", "test"])
    P["flag_planned_only"] = fut_mask & P.n_started_fut.fillna(0).eq(0)
    P["flag_comparator_only"] = fut_mask & P.comparator_only
    P["flag_r4_candidate"] = fut_mask & P.r4_candidate
    P["flag_r4_text_only_any"] = fut_mask & P.r4_any
    P["flag_level3"] = P.flag_r4_candidate | P.flag_comparator_only
    P["split_ph2p_v121"] = np.select([P.split == "train", P.split == "unknown", P.fut_date_ph2p <= T_VAL, P.fut_date_ph2p <= T_TEST],
                                     ["train", "unknown", "val", "test"], "none")
    P["split_ph2p_v121"] = np.where(fut_mask & P.fut_date_ph2p.isna(), "none", P.split_ph2p_v121)
    pairs = P.rename(columns={"split": "split", "first_date": "first_date_v12"})
    pairs["split_v12"] = p12.split.values
    pairs["first_date"] = pairs.first_date_v121
    keep = ["drug_index", "disease_index", "drug_id", "disease_id", "split", "status", "unknown_kind", "v121_reason",
            "first_date", "split_v12", "split_v11", "first_date_v12", "undated", "primekg_treat", "ot2106", "extra_known",
            "known_source", "label_evidence", "flag_planned_only", "flag_comparator_only", "flag_r4_candidate",
            "flag_r4_text_only_any", "flag_level3", "split_ph2p_v121", "stages", "n_ot_pairs", "primekg_direct_relations",
            "n_trials_pre", "n_stopped_pre", "all_stopped_pre", "efficacy_stop_pre", "safety_stop_pre"]
    pairs = pairs[keep].sort_values(["disease_index", "drug_index"]).reset_index(drop=True)
    train, unknown, val, test = (pairs[pairs.split == s] for s in ("train", "unknown", "val", "test"))

    # --- trial-level evidence table (audit)
    T.rename(columns={"drug": "drug_id", "disease": "disease_id"}).to_parquet(dd / "trial_evidence.parquet", index=False)

    # --- drugs / diseases (same definitions as v1.2)
    drugs = B["drugs"][["drug_index", "drug_id", "drug_name"]].copy()
    deg = train.drug_index.value_counts()
    drugs["train_degree"] = drugs.drug_index.map(deg).fillna(0).astype("int64")
    drugs["train_degree_dated"] = drugs.drug_index.map(train[train.v121_reason == "known_trial_pre_cutoff"].drug_index.value_counts()).fillna(0).astype("int64")
    drugs["train_degree_incl_unknown"] = drugs.drug_index.map(pd.concat([train, unknown]).drug_index.value_counts()).fillna(0).astype("int64")
    drugs["in_C1"] = True
    drugs["in_C2"] = drugs.train_degree > 0
    drugs["in_C2_incl_unknown"] = drugs.train_degree_incl_unknown > 0
    diseases = B["diseases"][["disease_index", "disease_id", "disease_name"]].copy()
    for name, df in (("n_train_pos", train), ("n_unknown", unknown), ("n_val_new", val), ("n_test_new", test),
                     ("n_primekg_treat", B["primekg_treat_pairs"]), ("n_ot2106", B["ot2106_pairs"])):
        diseases[name] = diseases.disease_index.map(df.disease_index.value_counts()).fillna(0).astype("int64")
    diseases["val_query"], diseases["test_query"], diseases["warm"] = diseases.n_val_new > 0, diseases.n_test_new > 0, diseases.n_train_pos > 0

    # --- checks
    kd = int(pairs.duplicated(["drug_index", "disease_index"]).sum())
    checks["one_split_per_pair"] = {"status": "pass" if kd == 0 and pairs.split.notna().all() else "fail", "duplicated": kd}
    checks["train_known_at_t_train"] = {"status": "pass" if train.v121_reason.str.startswith(("known_", "manual_")).all() else "fail",
                                        "by_reason": train.v121_reason.value_counts().to_dict()}
    vt = pd.concat([val, test])
    pre = set(map(tuple, T.loc[T.pub & (T.date <= T_TRAIN), ["drug", "disease"]].drop_duplicates().to_numpy()))
    leak = sum((a, b) in pre for a, b in zip(vt.drug_id, vt.disease_id))
    checks["val_test_not_public_before_cutoff"] = {"status": "pass" if leak == 0 and not (vt.primekg_treat | vt.ot2106).any() else "fail",
                                                   "val_test_with_public_trial_le_t_train": leak}
    ok_win = bool((val.first_date > T_TRAIN).all() and (val.first_date <= T_VAL).all() and (test.first_date > T_VAL).all() and (test.first_date <= T_TEST).all())
    checks["val_test_first_evidence_in_window"] = {"status": "pass" if ok_win else "fail", "date": "min(CT.gov registration, actual start)"}
    checks["unknown_not_used_as_label"] = {"status": "pass" if not set(unknown.index) & set(train.index) else "fail",
                                           "unknown_pairs": len(unknown), "by_kind": unknown.unknown_kind.value_counts().to_dict()}
    deg_re = train.drug_index.value_counts()
    checks["features_train_only"] = {"status": "pass" if drugs.set_index("drug_index").train_degree.loc[deg_re.index].equals(deg_re.rename("train_degree")) else "fail"}
    checks["graph_unchanged_from_v12"] = {"status": "pass" if not bad else "fail", "files": COPY_UNCHANGED}
    miss = int(sum(n not in ct for n in T.nct.unique()))
    checks["ctgov_coverage"] = {"status": "pass" if miss == 0 else "warn", "trials": int(T.nct.nunique()), "missing_records": miss,
                                "fetched_min": min(fetched) if fetched else None, "fetched_max": max(fetched) if fetched else None}
    checks["r4_text_coverage"] = {"status": "pass" if not (fut_mask & P.r4_text_missing).any() else "warn",
                                  "future_pairs_without_text": int((fut_mask & P.r4_text_missing).sum())}
    checks["negative_sampling_no_future_positives"] = {"status": "skipped", "reason": "sampler outside package; loader pool excludes known+unknown+snapshot"}

    trans = pd.crosstab(pairs.split_v12, pairs.split)
    stats = {"version": VERSION, "built_at": datetime.now().astimezone().isoformat(timespec="seconds"), "base": "benchmark_v1.2 (2026-11-09)",
             "cutoffs": {"t_train": str(T_TRAIN.date()), "t_val": str(T_VAL.date()), "t_test": str(T_TEST.date())},
             "pairs_total": len(pairs), "pairs_by_split": pairs.split.value_counts().to_dict(),
             "transition_v12_to_v121": {a: {b: int(trans.loc[a, b]) for b in trans.columns if trans.loc[a, b]} for a in trans.index},
             "reasons": pairs.v121_reason.value_counts().to_dict(),
             "unknown_by_kind": unknown.unknown_kind.value_counts().to_dict(),
             "val_query_diseases": int(diseases.val_query.sum()), "test_query_diseases": int(diseases.test_query.sum()),
             "test_query_diseases_warm": int((diseases.test_query & diseases.warm).sum()),
             "drugs_C2": int(drugs.in_C2.sum()), "drugs_C2_incl_unknown": int(drugs.in_C2_incl_unknown.sum()),
             "val_pairs_drug_in_C2": int(val.drug_index.isin(drugs.drug_index[drugs.in_C2]).sum()),
             "test_pairs_drug_in_C2": int(test.drug_index.isin(drugs.drug_index[drugs.in_C2]).sum()),
             "flags": {f: {"val": int(val[f].sum()), "test": int(test[f].sum())} for f in
                       ("flag_planned_only", "flag_comparator_only", "flag_r4_candidate", "flag_level3", "label_evidence")},
             "trial_classes": T.cls.value_counts().to_dict(), "ctgov_fetched": [checks["ctgov_coverage"]["fetched_min"], checks["ctgov_coverage"]["fetched_max"]],
             "not_applied": ["R7 salt-parent mapping (pair universe unchanged)", "R4 beyond supportive-care purpose (flag only)", "R8 flag",
                             "background-therapy (R6) beyond conditioning", "R2 beyond the 2026-11-11 pull", "K2 B1 child-node rule (manual rows only)",
                             "K10 unlinked pre-cutoff trials / guidelines (manual rows only)"]}

    outputs = {"pairs": pairs, "drugs": drugs, "diseases": diseases}
    for n, df in outputs.items():
        df.to_parquet(dd / f"{n}.parquet", index=False)
    for n in COPY_UNCHANGED:
        shutil.copy2(base / "data" / f"{n}.parquet", dd / f"{n}.parquet")
    files = list(outputs) + COPY_UNCHANGED + ["trial_evidence"]
    manifest = pd.DataFrame([{"file": f"data/{n}.parquet", "rows": len(pd.read_parquet(dd / f"{n}.parquet", columns=[])) if False else
                              pq_rows(dd / f"{n}.parquet"), "sha256": sha256(dd / f"{n}.parquet")} for n in files])
    prev = out / "manifest.csv"
    if prev.exists():
        same = manifest.set_index("file").sha256.drop("data/trial_evidence.parquet", errors="ignore").equals(
            pd.read_csv(prev).set_index("file").sha256.drop("data/trial_evidence.parquet", errors="ignore").reindex(
                manifest.set_index("file").drop("data/trial_evidence.parquet", errors="ignore").index))
        checks["reproducible_rebuild"] = {"status": "pass" if same else "fail"}
    else:
        checks["reproducible_rebuild"] = {"status": "skipped", "reason": "first build"}
    manifest.to_csv(prev, index=False)
    (out / "stats.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False, default=str) + "\n")
    (out / "leakage_checks.json").write_text(json.dumps(checks, indent=2, ensure_ascii=False, default=str) + "\n")
    # NCT list for the R4 text pull (future-pair evidence trials)
    fut_keys = set(zip(vt.drug_id, vt.disease_id)) | set(zip(val.drug_id, val.disease_id)) | set(zip(test.drug_id, test.disease_id))
    need = sorted({n for a, b, n in zip(T.drug, T.disease, T.nct) if (a, b) in fut_keys} - set(rec))
    (work / "nct_list_future_records.txt").write_text("\n".join(need) + "\n")
    print(json.dumps(stats, indent=2, ensure_ascii=False, default=str))
    print({k: v["status"] for k, v in checks.items()})
    return 0 if all(c["status"] != "fail" for c in checks.values()) else 1


def pq_rows(p: Path) -> int:
    import pyarrow.parquet as pq
    return pq.ParquetFile(p).metadata.num_rows


if __name__ == "__main__":
    sys.exit(main())
