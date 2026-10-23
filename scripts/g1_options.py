"""Numbers for the protocol decisions at the 10/25 meeting (docs/g0_audit_report.md section 6).

Unit = PrimeKG (drug node, disease node) pair. OT clinical_indication pairs that map to the
same PrimeKG pair (e.g. several MONDO ids inside one MONDO_grouped node) are merged; the
pair's first-evidence date is the earliest over the merged OT pairs.

Outputs: artifacts/benchmark_v1/g1_options.md / .json
Usage:   python scripts/g1_options.py [--data-dir PATH] [--out-dir PATH]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from id_mapping_coverage import DEFAULT_DATA_DIR, DEFAULT_OUT_DIR, load_ot, load_repodb  # noqa: E402
from temporal_coverage import PH2_PLUS, RELEASE_DATE, build_pairs, load_primekg_full  # noqa: E402

SCENARIOS = [("2020-12-31", "2022-12-31"), ("2021-12-31", "2023-12-31")]  # (t_train, t_val); test ends at release
STOPPED = {"TERMINATED", "WITHDRAWN", "SUSPENDED"}
EFFICACY_STOP = {"Negative"}
SAFETY_STOP = {"Safety_Sideeffects"}


def to_pk_pairs(ci: pd.DataFrame, lr: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Explode OT pairs to PrimeKG pairs; aggregate dates and stages."""
    rows = [(pid, d, n) for pid, ds, ns in zip(ci.index, ci.pk_drugs, ci.pk_nodes) for d in ds for n in ns]
    m = pd.DataFrame(rows, columns=["ot_pair", "drug", "disease"])
    m = m.join(ci[["first_any", "first_ph2p", "maxClinicalStage", "pk_direct"]], on="ot_pair")
    pk = m.groupby(["drug", "disease"]).agg(
        first_any=("first_any", "min"), first_ph2p=("first_ph2p", "min"),
        stages=("maxClinicalStage", lambda s: sorted(set(s))), n_ot_pairs=("ot_pair", "nunique"),
        pk_direct=("pk_direct", lambda s: sorted({r for l in s for r in l})),
    ).reset_index()
    pk_links = m[["ot_pair", "drug", "disease"]].merge(lr, left_on="ot_pair", right_on="pair")
    return pk, pk_links


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)
    data_dir = args.data_dir.resolve()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    ci, lr = build_pairs(data_dir)
    pk_drugs, mondo_to_node, direct = load_primekg_full(data_dir)
    _, _, umls_to_ot = load_ot(data_dir)
    pk, links = to_pk_pairs(ci, lr)
    key = list(zip(pk.drug, pk.disease))
    out: dict = {"ot_pairs": len(ci), "pk_pairs": len(pk), "pk_drugs_total": len(pk_drugs)}

    # --- Q3 undated pairs
    undated = pk.first_any.isna()
    top_stage = pk.stages.map(lambda s: "APPROVAL" if "APPROVAL" in s else s[-1] if s else "?")
    out["undated"] = {"pairs": int(undated.sum()), "by_top_stage": top_stage[undated].value_counts().head(6).to_dict()}

    # --- approval endpoint feasibility: do approval-stage reports carry dates?
    appr = links[links.clinicalStage == "APPROVAL"]
    out["approval_reports"] = {"linked": int(appr.report.nunique()),
                               "with_valid_date": int(appr.loc[appr.valid.fillna(False), "report"].nunique())}

    # --- Q6 PrimeKG direct drug-disease edges vs labels
    pos_any = dict(zip(key, pk.first_any))
    rel_counts: dict[str, dict[str, int]] = {}
    for (d, n), rels in direct.items():
        for rel in rels:
            c = rel_counts.setdefault(rel, {"edges": 0, "matches_ot_pair": 0})
            c["edges"] += 1
            c["matches_ot_pair"] += (d, n) in pos_any
    out["primekg_direct_edges"] = rel_counts

    # --- repoDB failures mapped to PrimeKG pairs
    repodb = load_repodb(data_dir)
    rp_rows = []
    for db, umls, status in zip(repodb.drugbank_id, repodb.ind_id, repodb.status):
        if db not in pk_drugs:
            continue
        nodes = {n for o in umls_to_ot.get(umls, ()) for n in mondo_to_node.get(o, ())}
        rp_rows += [(db, n, status) for n in nodes]
    rp = pd.DataFrame(rp_rows, columns=["drug", "disease", "status"]).drop_duplicates()
    rp_failed = set(zip(*[rp.loc[rp.status != "Approved", c] for c in ("drug", "disease")]))
    out["repodb_failed_pk_pairs"] = {"pairs": len(rp_failed), "also_ot_positive": sum(p in pos_any for p in rp_failed)}

    # --- per-scenario numbers
    out["scenarios"] = []
    for tr, va in SCENARIOS:
        tr_, va_ = pd.Timestamp(tr), pd.Timestamp(va)
        s: dict = {"t_train": tr, "t_val": va, "t_test": str(RELEASE_DATE.date())}
        for ep in ("first_any", "first_ph2p"):
            f = pk[ep]
            known = (f <= tr_) | (undated if ep == "first_any" else False)  # undated counted as known (option A)
            s[ep] = {"train_dated": int((f <= tr_).sum()), "val_new": int(((f > tr_) & (f <= va_)).sum()),
                     "test_new": int(((f > va_) & (f <= RELEASE_DATE)).sum()), "train_if_undated_included": int(known.sum())}
        f = pk.first_any
        train = pk[(f <= tr_) | undated]
        test = pk[(f > va_) & (f <= RELEASE_DATE)]
        # Q5 candidate sets
        drugs_with_prior = set(train.drug)
        s["candidates"] = {
            "all_primekg_drugs": len(pk_drugs),
            "drugs_with_prior_evidence": len(drugs_with_prior),
            "test_pairs_drug_has_prior": int(test.drug.isin(drugs_with_prior).sum()),
            "test_pairs": len(test),
        }
        # Q4 disease warm/cold
        warm_dis = set(train.disease)
        s["test_diseases"] = {"total": int(test.disease.nunique()),
                              "with_train_positive": int(test.loc[test.disease.isin(warm_dis), "disease"].nunique())}
        # popularity: drug train degree
        deg = train.drug.value_counts()
        top10 = set(deg.index[: max(1, len(deg) // 10)])
        s["popularity"] = {"top10pct_drugs": len(top10),
                           "test_pairs_with_top10pct_drug": int(test.drug.isin(top10).sum()),
                           "train_degree_median_test_drugs": float(test.drug.map(deg).fillna(0).median()),
                           "train_degree_median_all_train_drugs": float(deg.median())}
        # Q7 failure evidence observed before cutoff (CT.gov, stopped trials)
        pre = links[(links.source == "ClinicalTrials.gov") & links.valid.fillna(False) & (links.date <= tr_)]
        stopped = pre[pre.trialOverallStatus.isin(STOPPED)]
        cats = stopped.trialStopReasonCategories.map(lambda c: set(c) if c is not None else set())
        stopped = stopped.assign(eff=cats.map(lambda c: bool(c & EFFICACY_STOP)), saf=cats.map(lambda c: bool(c & SAFETY_STOP)))
        by_pair = pre.groupby(["drug", "disease"]).trialOverallStatus.apply(lambda x: x.isin(STOPPED).all())
        s["pre_cutoff_failures"] = {
            "pairs_with_stopped_trial": int(stopped[["drug", "disease"]].drop_duplicates().shape[0]),
            "pairs_with_efficacy_stop": int(stopped[stopped.eff][["drug", "disease"]].drop_duplicates().shape[0]),
            "pairs_with_safety_stop": int(stopped[stopped.saf][["drug", "disease"]].drop_duplicates().shape[0]),
            "pairs_all_trials_stopped": int(by_pair.sum()),
        }
        out["scenarios"].append(s)

    (args.out_dir / "g1_options.json").write_text(json.dumps(out, indent=2, ensure_ascii=False, default=str) + "\n")

    def sc(i: int, *path):
        v = out["scenarios"][i]
        for p in path:
            v = v[p]
        return v

    cols = " | ".join(f"{s['t_train'][:4]} / {s['t_val'][:7]}" for s in out["scenarios"])
    def row(label, *path, fmt="{:,}"):
        return f"| {label} | " + " | ".join(fmt.format(sc(i, *path)) for i in range(len(SCENARIOS))) + " |"

    u, ap_, rf = out["undated"], out["approval_reports"], out["repodb_failed_pk_pairs"]
    direct_rows = "\n".join(f"| {r} | {c['edges']:,} | {c['matches_ot_pair']:,} |" for r, c in out["primekg_direct_edges"].items())
    md = f"""# 실험 규칙 확정 회의 결정용 수치

- 생성: {datetime.now().astimezone().isoformat(timespec='seconds')} by `scripts/g1_options.py`
- 단위: PrimeKG (약물 노드, 질병 노드) 쌍. OT 매핑 쌍 {out['ot_pairs']:,}개 → PrimeKG 쌍 **{out['pk_pairs']:,}개** (MONDO_grouped 노드 등으로 병합)
- 날짜: CT.gov `trialStartDate` (사건일, 공개일 아님)

## Q1. 주 endpoint

| | {cols} |
| --- | --- | --- |
{row("모든 단계: train positive (날짜 있음)", "first_any", "train_dated")}
{row("모든 단계: val 신규", "first_any", "val_new")}
{row("모든 단계: test 신규", "first_any", "test_new")}
{row("Phase 2+: train positive (날짜 있음)", "first_ph2p", "train_dated")}
{row("Phase 2+: val 신규", "first_ph2p", "val_new")}
{row("Phase 2+: test 신규", "first_ph2p", "test_new")}

승인 endpoint: 쌍에 연결된 APPROVAL 단계 보고서 {ap_['linked']:,}건 중 유효 날짜가 있는 것은 {ap_['with_valid_date']:,}건 → **승인 시점 기반 endpoint는 현재 데이터로 불가.**

## Q3. 날짜 없는 쌍

- PrimeKG 쌍 {u['pairs']:,}개. 최고 단계: {', '.join(f'{k} {v:,}' for k, v in u['by_top_stage'].items())}
- 대부분 label 출처(DailyMed 등)의 승인 적응증 → cutoff 이전부터 알려졌을 가능성이 높지만 날짜로 확인 불가.
- 선택지 A (train known positive로 포함): 모든 단계 train positive {sc(0, 'first_any', 'train_dated'):,} → {sc(0, 'first_any', 'train_if_undated_included'):,} (2020 기준). 선택지 B: 주 실험에서 제외.
- 어느 쪽이든 test 신규 사건으로는 쓰지 않는다.

## Q4·Q5. 평가 범위와 후보 약물집합 (모든 단계 endpoint, 날짜 없는 쌍은 known으로 계산)

| | {cols} |
| --- | --- | --- |
{row("후보 C1: PrimeKG 약물 전체", "candidates", "all_primekg_drugs")}
{row("후보 C2: cutoff 이전 임상 근거가 있는 약물", "candidates", "drugs_with_prior_evidence")}
{row("test 신규 쌍", "candidates", "test_pairs")}
{row("└ C2로도 커버되는 test 쌍 (약물에 이전 근거 있음)", "candidates", "test_pairs_drug_has_prior")}
{row("test 질병 수", "test_diseases", "total")}
{row("└ train positive가 있는 질병 (warm)", "test_diseases", "with_train_positive")}

## 인기도 (Dongbeen 참고)

| | {cols} |
| --- | --- | --- |
{row("train degree 상위 10% 약물 수", "popularity", "top10pct_drugs")}
{row("test 신규 쌍 중 상위 10% 약물이 포함된 쌍", "popularity", "test_pairs_with_top10pct_drug")}
{row("test 약물의 train degree 중앙값", "popularity", "train_degree_median_test_drugs", fmt="{:.0f}")}
{row("train 약물 전체의 degree 중앙값", "popularity", "train_degree_median_all_train_drugs", fmt="{:.0f}")}

## Q6. PrimeKG 직접 약물-질병 관계 (방향 1개 기준)

| relation | edge 수 | OT 임상 쌍과 일치 |
| --- | ---: | ---: |
{direct_rows}

## Q7. 실패 근거 (cutoff 이전 CT.gov 중단 시험)

| | {cols} |
| --- | --- | --- |
{row("중단(terminated/withdrawn/suspended) 시험이 있는 쌍", "pre_cutoff_failures", "pairs_with_stopped_trial")}
{row("└ 효능 부족(Negative) 사유", "pre_cutoff_failures", "pairs_with_efficacy_stop")}
{row("└ 안전성 사유", "pre_cutoff_failures", "pairs_with_safety_stop")}
{row("cutoff 이전 시험이 모두 중단된 쌍", "pre_cutoff_failures", "pairs_all_trials_stopped")}

repoDB 실패(Terminated/Withdrawn/Suspended) 행 → PrimeKG 쌍 {rf['pairs']:,}개, 그중 OT 임상 쌍과 겹침 {rf['also_ot_positive']:,}개.

**개념 주의:** "임상 진입"을 endpoint로 하면 중단된 시험이 있는 쌍도 positive다. 실패 근거를 negative 쪽 정보로 쓰려면
(a) endpoint를 "진입"이 아닌 "단계 진척/성공"으로 바꾸거나, (b) 진입 endpoint는 유지하고 실패 근거를 ambiguity/weight 특성으로만 쓰는 방식 중 하나를 G1에서 정해야 한다.
"""
    (args.out_dir / "g1_options.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
