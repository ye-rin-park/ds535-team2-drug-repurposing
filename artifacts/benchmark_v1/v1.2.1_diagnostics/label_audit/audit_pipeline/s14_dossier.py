"""Step 14: compact evidence dossier per sampled (or listed) pair, same sources as R10 dossier.py:
benchmark records, live CT.gov full record (+posted results), CT.gov search start<=2021-06-30 (cached s04),
PubMed pub<=2021-06-30 (cached here), openFDA label indications (cached s09).
Usage: python s14_dossier.py out/sample_test.csv   -> cases/dossiers/<sample_id>.txt and cases/dossiers_<file>.txt
"""
import json
import re
import sys
import time
import urllib.parse
from pathlib import Path

import pandas as pd

from common import A, C, O, JCache, get, load
from drugsyn import build, mentions, norm
from s10_terms import grams, node_terms

src = Path(sys.argv[1])
S = pd.read_csv(src)
p, tv, dr, ds = load()
names = build(dr)
L = pd.read_parquet(O / "ev_links.parquet")
codes = pd.read_parquet(O / "trial_codes.parquet")
lv = pd.read_parquet(O / "level_checks.parquet")
k10 = pd.read_csv(O / "k10_hits.csv") if (O / "k10_hits.csv").exists() else pd.DataFrame()
pm = JCache("pubmed")
fda = JCache("fda_label")
outd = A / "cases" / "dossiers"
outd.mkdir(parents=True, exist_ok=True)


def pubmed(drug, terms):
    term = f'"{drug}"[tiab] AND (' + " OR ".join(f'"{t}"[tiab]' for t in terms) + ")"
    if term in pm:
        return pm[term]
    q = urllib.parse.urlencode({"db": "pubmed", "term": term, "datetype": "pdat", "mindate": "1900/01/01",
                                "maxdate": "2021/06/30", "retmax": "8", "retmode": "json", "sort": "relevance"})
    raw = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + q)
    time.sleep(0.4)
    try:
        er = json.loads(raw)["esearchresult"]
    except Exception:  # noqa: BLE001
        return None
    v = {"count": int(er["count"]), "items": []}
    if er["idlist"]:
        raw = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?" + urllib.parse.urlencode(
            {"db": "pubmed", "id": ",".join(er["idlist"]), "retmode": "json"}))
        time.sleep(0.4)
        try:
            res = json.loads(raw)["result"]
            for u in res["uids"]:
                x = res[u]
                v["items"].append({"pmid": u, "date": x.get("pubdate"), "src": x.get("source"), "title": x.get("title", "")[:170],
                                   "type": ",".join(x.get("pubtype", []))[:60]})
        except Exception:  # noqa: BLE001
            pass
    # clinical-trial-type count
    q2 = urllib.parse.urlencode({"db": "pubmed", "term": term + " AND (clinical trial[pt] OR randomized controlled trial[pt])",
                                 "datetype": "pdat", "mindate": "1900/01/01", "maxdate": "2021/06/30", "retmax": "5", "retmode": "json"})
    raw = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?" + q2)
    time.sleep(0.4)
    try:
        e2 = json.loads(raw)["esearchresult"]
        v["ct_count"], v["ct_ids"] = int(e2["count"]), e2["idlist"]
    except Exception:  # noqa: BLE001
        v["ct_count"], v["ct_ids"] = None, []
    pm.put(term, v)
    return v


def trial_block(nct, drug_id, w):
    f = C / "ctgov_full" / f"{nct}.json"
    if not f.exists():
        w(f"   [live record missing]"); return
    j = json.loads(f.read_text(encoding="utf-8"))
    pr = j["protocolSection"]
    i, s, c = pr["identificationModule"], pr.get("statusModule", {}), pr.get("conditionsModule", {})
    de, am, el = pr.get("designModule", {}), pr.get("armsInterventionsModule", {}), pr.get("eligibilityModule", {})
    nm = names.get(drug_id, set())
    w(f"   title: {(i.get('officialTitle') or i.get('briefTitle'))[:230]}")
    w(f"   {de.get('studyType')} purpose={de.get('designInfo', {}).get('primaryPurpose')} phase={de.get('phases')} "
      f"n={de.get('enrollmentInfo', {}).get('count')}({de.get('enrollmentInfo', {}).get('type')}) | submitted={s.get('studyFirstSubmitDate')} "
      f"start={s.get('startDateStruct', {}).get('date')}({s.get('startDateStruct', {}).get('type')}) status={s.get('overallStatus')} why={s.get('whyStopped')}")
    w(f"   conditions: {'; '.join(c.get('conditions', []))[:200]}")
    for g in am.get("armGroups", [])[:8]:
        mark = "*" if (mentions(g.get("description") or "", nm) or any(mentions(v, nm) for v in g.get("interventionNames") or [])
                       or mentions(g.get("label") or "", nm)) else " "
        w(f"   {mark}arm {g.get('type')}: {g.get('label', '')[:70]} | {'; '.join(g.get('interventionNames') or [])[:110]} | {(g.get('description') or '')[:150]}".replace("\n", " "))
    incl = re.split(r"exclusion criteria", el.get("eligibilityCriteria") or "", flags=re.I)[0]
    incl = re.sub(r"\s+", " ", incl)
    w(f"   inclusion: {incl[:350]}")
    rs = j.get("resultsSection")
    if rs:
        pf = rs.get("participantFlowModule", {})
        gm = {g["id"]: g.get("title") for g in pf.get("groups", [])}
        for per in pf.get("periods", [])[:1]:
            for m in per.get("milestones", []):
                if m.get("type") == "STARTED":
                    w(f"   RESULTS started: {[(gm.get(x.get('groupId')), x.get('numSubjects')) for x in m.get('achievements', [])]}"[:400])
    else:
        w("   results: none posted")


allout = []
for r in S.itertuples(index=False):
    out = []
    w = lambda *a: out.append(" ".join(str(x) for x in a))  # noqa: E731
    pr = p[(p.drug_id == r.drug_id) & (p.disease_id == str(r.disease_id))].iloc[0]
    sid = getattr(r, "sample_id", f"{r.drug}__{r.disease}")
    w(f"######## {sid} | {pr.drug_name} – {pr.disease_name} | stratum={getattr(r, 'stratum', '')}")
    w(f"[bench] split={pr.split} first_date={str(pr.first_date)[:10]} planned={pr.flag_planned_only} comparator={pr.flag_comparator_only} "
      f"lv3={pr.flag_level3} r4={pr.flag_r4_candidate} stages={pr.stages} label_evidence={pr.label_evidence}")
    t = tv[(tv.drug_id == pr.drug_id) & (tv.disease_id == pr.disease_id)].sort_values("date")
    for x in t.itertuples():
        txt = "; ".join(sorted(set(L[(L.drug_id == pr.drug_id) & (L.disease_id == pr.disease_id) & (L.nct == x.nct)].text)))
        cd = codes[(codes.drug_id == pr.drug_id) & (codes.disease_id == pr.disease_id) & (codes.nct == x.nct)]
        cc = (cd.hard.iloc[0] + " | " + cd.soft.iloc[0]) if len(cd) else ""
        w(f"[bench trial] {x.nct} cls={x.cls} ev={x.ev} reg={str(x.reg)[:10]} start={str(x.start)[:10]}({x.start_type}) {x.status} {x.stage} roles={x.roles} OT text='{txt or x.disease_from_source}' auto=[{cc}]")
        if x.ev:
            trial_block(x.nct, pr.drug_id, w)
    l = lv[(lv.drug_id == pr.drug_id) & (lv.disease_id == pr.disease_id)]
    if len(l):
        l = l.iloc[0]
        w(f"[level] same-text train nodes: {l.b_same_text_train or '-'} | train subtype nodes: {l.k_train_below or '-'} | evidence in train node: {l.k_ev_in_train_node or '-'} | train parent nodes: {l.k_train_above[:150] or '-'}")
    if len(k10):
        h = k10[(k10.drug_id == pr.drug_id) & (k10.disease_id == pr.disease_id) & (k10.cls != "no")]
        w(f"[ctgov search start<=2021-06-30] strong={(h.cls == 'strong').sum()} weak={(h.cls == 'weak').sum()}")
        for x in h.sort_values(["cls", "start"]).head(8).itertuples():
            w(f"   {x.cls} {x.nct} start={x.start}({x.start_type}) submitted={x.submitted} {x.status} {x.phases} role={x.role} | {x.title[:110]} | cond={str(x.conditions)[:90]}")
    terms = [re.sub(r"\s*\(disease\)", "", pr.disease_name)] + [s for s in L[(L.drug_id == pr.drug_id) & (L.disease_id == pr.disease_id)].text.str.lower().value_counts().index[:2]]
    terms = list(dict.fromkeys(terms))
    v = pubmed(pr.drug_name, terms)
    if v:
        w(f"[pubmed pub<=2021-06-30] {pr.drug_name} AND ({' OR '.join(terms)}): count={v['count']} clinical-trial-type={v.get('ct_count')} {v.get('ct_ids')}")
        for it in v["items"][:6]:
            w(f"   PMID {it['pmid']} {it['date']} | {it['src']} | {it['title']} | {it['type']}")
    if pr.drug_name in fda:
        labs = fda[pr.drug_name]
        nt = node_terms(pr.disease_id) | {t.lower() for t in terms}
        hits = [lb for lb in labs if nt & grams(lb.get("ind", ""))]
        w(f"[openFDA label] labels={len(labs)} mentioning node terms={len(hits)}")
        for lb in hits[:2]:
            m = sorted(nt & grams(lb['ind']), key=len, reverse=True)[0]
            k = lb["ind"].lower().find(m.split()[0])
            w(f"   {lb.get('brand')} appl={lb.get('appl')} eff={lb.get('effective_time')} | ...{lb['ind'][max(0, k - 120):k + 160]}...")
    txt = "\n".join(out)
    (outd / f"{sid}.txt").write_text(txt, encoding="utf-8")
    allout.append(txt)
(A / "cases" / f"dossiers_{src.stem}.txt").write_text("\n\n".join(allout), encoding="utf-8")
print("dossiers", len(allout))
