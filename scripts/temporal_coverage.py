"""Temporal coverage of drug-disease clinical evidence (OT 26.09) mapped to PrimeKG.

For every OT clinical_indication pair whose drug and disease both map to PrimeKG
(same exact-ID bridges as id_mapping_coverage.py), take its linked clinical reports
and compute the first evidence date:
  first_any   : earliest valid ClinicalTrials.gov trialStartDate over all linked reports
  first_ph2p  : same, restricted to stage >= Phase 2 (alternative endpoint)
Dates outside [MIN_DATE, RELEASE_DATE] are flagged invalid. Pairs supported only by
undated sources (DailyMed, TTD, ATC, ...) are counted as `undated`.

Then, for candidate cutoffs, count pairs per window and the overlap of "new" pairs with
PrimeKG's direct drug-disease edges (label leakage through the fixed graph).

NOTE: trialStartDate is the trial start (event) date, not the first public posting date.

Outputs: artifacts/benchmark_v1/temporal_coverage.md / .json
Usage:   python scripts/temporal_coverage.py [--data-dir PATH] [--out-dir PATH]
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from id_mapping_coverage import DEFAULT_DATA_DIR, DEFAULT_OUT_DIR, load_ot  # noqa: E402

MIN_DATE = pd.Timestamp("1990-01-01")
RELEASE_DATE = pd.Timestamp("2026-09-30")  # OT 26.09; later start dates are planned, not observed
PH2_PLUS = {"PHASE_2", "PHASE_2_3", "PHASE_3", "PHASE_4", "PREAPPROVAL", "APPROVAL"}
DIRECT_RELATIONS = {"indication", "off-label use", "contraindication"}
# (t_train, t_val, t_test): train evidence <= t_train < val <= t_val < test <= t_test
CUTOFF_SCENARIOS = [
    ("2018-12-31", "2020-12-31", "2026-09-30"),
    ("2019-12-31", "2021-12-31", "2026-09-30"),
    ("2020-12-31", "2022-12-31", "2026-09-30"),
    ("2021-12-31", "2023-12-31", "2026-09-30"),
    ("2022-12-31", "2024-06-30", "2026-09-30"),
]


def load_primekg_full(data_dir: Path):
    kg = pd.read_csv(data_dir / "primekg/kg.csv", usecols=["relation", "x_id", "x_type", "y_id", "y_type"], dtype=str)
    drugs = set(kg.loc[kg.x_type == "drug", "x_id"])
    mondo_to_node: dict[str, set[str]] = {}
    for node_id in kg.loc[kg.x_type == "disease", "x_id"].unique():
        for member in node_id.split("_"):
            mondo_to_node.setdefault(f"MONDO_{int(member):07d}", set()).add(node_id)
    dd = kg[(kg.x_type == "drug") & (kg.y_type == "disease") & kg.relation.isin(DIRECT_RELATIONS)]
    direct: dict[tuple[str, str], set[str]] = {}  # a pair can carry several relations
    for d, n, r in zip(dd.x_id, dd.y_id, dd.relation):
        direct.setdefault((d, n), set()).add(r)
    return drugs, mondo_to_node, direct


def build_pairs(data_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Mapped OT clinical_indication pairs (index = OT pair id) with first-evidence dates,
    plus the pair -> clinical_report link table (one row per linked report)."""
    pk_drugs, mondo_to_node, direct = load_primekg_full(data_dir)
    _, chembl_to_db, _ = load_ot(data_dir)
    ot = data_dir / "opentargets_26.09_drug"
    ci = pq.read_table(ot / "clinical_indication/00000000.parquet").to_pandas()
    rep = pq.read_table(ot / "clinical_report/00000000.parquet",
                        columns=["id", "source", "clinicalStage", "trialStartDate", "trialOverallStatus", "trialStopReasonCategories"]).to_pandas()

    # --- mapped pairs
    ci["pk_drugs"] = ci.drugId.map(lambda d: chembl_to_db.get(d, set()) & pk_drugs)
    ci["pk_nodes"] = ci.diseaseId.map(lambda d: mondo_to_node.get(d, set()))
    ci = ci[ci.pk_drugs.map(bool) & ci.pk_nodes.map(bool)].copy()
    ci["pk_direct"] = [
        sorted(set().union(*(direct.get((a, b), set()) for a in ds for b in ns))) for ds, ns in zip(ci.pk_drugs, ci.pk_nodes)
    ]

    # --- pair -> reports -> dates
    links = ci[["id", "clinicalReportIds"]].explode("clinicalReportIds").rename(columns={"id": "pair", "clinicalReportIds": "report"})
    rep["date"] = pd.to_datetime(rep.trialStartDate)
    rep["valid"] = rep.date.between(MIN_DATE, RELEASE_DATE)
    lr = links.merge(rep, left_on="report", right_on="id", how="left")
    ct = lr[lr.source == "ClinicalTrials.gov"]
    first_any = ct[ct.valid].groupby("pair").date.min()
    first_ph2 = ct[ct.valid & ct.clinicalStage.isin(PH2_PLUS)].groupby("pair").date.min()
    ci = ci.set_index("id")
    ci["first_any"] = first_any
    ci["first_ph2p"] = first_ph2
    ci["has_any_report"] = ci.index.isin(lr.pair)
    return ci, lr


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)
    data_dir = args.data_dir.resolve()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    ci, lr = build_pairs(data_dir)
    ct = lr[lr.source == "ClinicalTrials.gov"]
    n_ct_reports = ct.report.nunique()
    n_invalid = ct.loc[ct.date.notna() & ~ct.valid, "report"].nunique()
    n_missing = ct.loc[ct.date.isna(), "report"].nunique()

    n_pairs = len(ci)
    dated = ci.first_any.notna()
    year_hist = ci.loc[dated, "first_any"].dt.year.value_counts().sort_index()
    sources_undated = lr[lr.pair.isin(ci.index[~dated])].source.value_counts().head(8).to_dict()

    # --- cutoff scenarios
    scen = []
    for tr, va, te in CUTOFF_SCENARIOS:
        tr_, va_, te_ = map(pd.Timestamp, (tr, va, te))
        for endpoint in ("first_any", "first_ph2p"):
            f = ci[endpoint]
            train = f <= tr_
            val = (f > tr_) & (f <= va_)
            test = (f > va_) & (f <= te_)
            test_df = ci[test]
            scen.append({
                "t_train": tr, "t_val": va, "t_test": te, "endpoint": endpoint,
                "train_pos": int(train.sum()), "val_new": int(val.sum()), "test_new": int(test.sum()),
                "test_diseases": int(test_df.diseaseId.nunique()),
                "test_diseases_ge3": int((test_df.diseaseId.value_counts() >= 3).sum()),
                "test_in_primekg_direct": int(test_df.pk_direct.map(bool).sum()),
                "test_in_primekg_indication": int(test_df.pk_direct.map(lambda r: "indication" in r).sum()),
            })

    stats = {
        "mapped_pairs": n_pairs,
        "pairs_with_valid_ct_date": int(dated.sum()),
        "pairs_undated": int((~dated).sum()),
        "undated_pair_report_sources": sources_undated,
        "ct_reports_linked": int(n_ct_reports), "ct_reports_invalid_date": int(n_invalid), "ct_reports_missing_date": int(n_missing),
        "mapped_pairs_in_primekg_direct": int(ci.pk_direct.map(bool).sum()),
        "first_any_year_hist": {int(k): int(v) for k, v in year_hist.items()},
        "scenarios": scen,
    }
    (args.out_dir / "temporal_coverage.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n")

    hist = " · ".join(f"{y}: {n:,}" for y, n in year_hist.loc[2005:].items())
    rows = "\n".join(
        f"| {s['t_train'][:4]} / {s['t_val'][:7]} | {'모든 단계' if s['endpoint'] == 'first_any' else 'Phase 2+'} | {s['train_pos']:,} | {s['val_new']:,} | {s['test_new']:,} "
        f"| {s['test_diseases']:,} ({s['test_diseases_ge3']:,}) | {s['test_in_primekg_direct']:,} ({s['test_in_primekg_indication']:,}) |"
        for s in scen)
    md = f"""# Temporal coverage (데이터 점검)

- 생성: {datetime.now().astimezone().isoformat(timespec='seconds')} by `scripts/temporal_coverage.py`
- 대상: OT 26.09 `clinical_indication` 중 약물·질병 모두 PrimeKG에 매핑된 쌍 {n_pairs:,}개
- 날짜: 연결된 ClinicalTrials.gov report의 `trialStartDate` 최솟값 (유효 범위 {MIN_DATE.date()} ~ {RELEASE_DATE.date()})
- **한계: trialStartDate는 시험 시작일(사건일)이며 최초 공개일이 아니다.** 공개일 기준 가용성은 CT.gov first-posted date로 보완 필요.

## 날짜 가용성

| 항목 | 값 |
| --- | --- |
| 유효 CT.gov 날짜가 있는 쌍 | {stats['pairs_with_valid_ct_date']:,} / {n_pairs:,} |
| 날짜 없는 쌍 (label·DB 출처만) | {stats['pairs_undated']:,} — 주요 출처: {', '.join(f'{k} {v:,}' for k, v in sources_undated.items())} |
| 연결된 CT.gov report | {n_ct_reports:,} (날짜 결측 {n_missing:,}, 범위 밖 {n_invalid:,}) |
| PrimeKG에 이미 직접 관계(indication/off-label/contraindication)가 있는 쌍 | {stats['mapped_pairs_in_primekg_direct']:,} |

최초 임상 근거 연도 분포 (2005~): {hist}

## Cutoff 시나리오

train: 최초 근거 ≤ t_train · validation: (t_train, t_val] · test: (t_val, 2026-09-30]

| t_train / t_val | endpoint | train positive | val 신규 | test 신규 | test 질병 수 (≥3쌍) | test 쌍 중 PrimeKG 직접 관계 (indication) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
{rows}

## 해석 시 주의

- 날짜 없는 쌍은 "언제 알려졌는지 모름"이다. 주 temporal 실험에서는 test 신규 사건으로 쓰지 않고, 학습 시 known positive로 볼지 제외할지 G1에서 결정한다.
- test 신규 쌍이 PrimeKG에 이미 직접 관계로 있으면 고정 graph를 통한 라벨 누수다. 해당 관계 마스킹 또는 평가 제외 규칙이 필요하다.
- PrimeKG(2021~22 자료 기반)보다 이른 cutoff일수록 graph 자체에 미래 정보가 섞일 가능성이 커진다.
"""
    (args.out_dir / "temporal_coverage.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
