"""ID-mapping coverage across PrimeKG, Open Targets 26.09 and repoDB.

Bridges (exact ID cross-references only; no name/fuzzy matching):
  drug    : OT ChEMBL --drug_molecule.crossReferences[drugbank]--> DrugBank <-- PrimeKG / repoDB
  disease : OT MONDO_xxxxxxx == PrimeKG MONDO (incl. members of MONDO_grouped nodes)
            repoDB UMLS --OT disease.dbXRefs[UMLS]--> OT disease id (--> MONDO --> PrimeKG)

Outputs (artifacts/benchmark_v1/):
  mapping_coverage.md / .json : coverage numbers
  mapping_issues.csv          : unmapped or many-to-many entities with reason

Usage: python scripts/id_mapping_coverage.py [--data-dir PATH] [--out-dir PATH]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = Path(os.environ.get("T2_DATA_DIR", REPO_ROOT.parent / "Data"))
DEFAULT_OUT_DIR = REPO_ROOT / "artifacts" / "benchmark_v1"
BIOMED_ZIP = "biomed_core_2026-09-29.zip"


def pct(n: int, d: int) -> str:
    return f"{n:,}/{d:,} ({100 * n / d:.1f}%)" if d else "0/0"


def load_primekg(data_dir: Path) -> tuple[set[str], dict[str, set[str]]]:
    """PrimeKG drug ids, and MONDO_xxxxxxx -> PrimeKG disease node ids."""
    kg = pd.read_csv(data_dir / "primekg/kg.csv", usecols=["x_id", "x_type", "x_source"], dtype=str).drop_duplicates()
    drugs = set(kg.loc[kg.x_type == "drug", "x_id"])
    mondo_to_node: dict[str, set[str]] = defaultdict(set)
    for node_id in kg.loc[kg.x_type == "disease", "x_id"]:
        for member in node_id.split("_"):  # grouped nodes join member MONDO numbers with "_"
            mondo_to_node[f"MONDO_{int(member):07d}"].add(node_id)
    return drugs, mondo_to_node


def load_ot(data_dir: Path) -> tuple[pd.DataFrame, dict[str, set[str]], dict[str, set[str]]]:
    """clinical_indication, ChEMBL -> DrugBank, UMLS -> OT disease ids."""
    ot = data_dir / "opentargets_26.09_drug"
    ci = pq.read_table(ot / "clinical_indication/00000000.parquet", columns=["drugId", "diseaseId", "maxClinicalStage"]).to_pandas()

    chembl_to_db: dict[str, set[str]] = defaultdict(set)
    mol = pq.read_table(ot / "drug_molecule/00000000.parquet", columns=["id", "crossReferences"]).to_pylist()
    for row in mol:
        for ref in row["crossReferences"] or []:
            if ref["source"].lower() == "drugbank":
                chembl_to_db[row["id"]].update(ref["ids"] or [])

    umls_to_ot: dict[str, set[str]] = defaultdict(set)
    with zipfile.ZipFile(data_dir / BIOMED_ZIP) as zf, zf.open("opentargets_26.09/disease/00000000.parquet") as f:
        for row in pq.read_table(f, columns=["id", "dbXRefs"]).to_pylist():
            for x in row["dbXRefs"] or []:
                if x.startswith("UMLS:"):
                    umls_to_ot[x.split(":", 1)[1]].add(row["id"])
    return ci, chembl_to_db, umls_to_ot


def load_repodb(data_dir: Path) -> pd.DataFrame:
    with zipfile.ZipFile(data_dir / BIOMED_ZIP) as zf, zf.open("repoDB/full.csv") as f:
        return pd.read_csv(f, dtype=str)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args(argv)
    data_dir = args.data_dir.resolve()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    pk_drugs, mondo_to_node = load_primekg(data_dir)
    ci, chembl_to_db, umls_to_ot = load_ot(data_dir)
    repodb = load_repodb(data_dir)
    issues: list[dict] = []
    stats: dict[str, dict] = {}

    # --- OT clinical_indication drugs: ChEMBL -> DrugBank -> PrimeKG
    ci_drugs = sorted(ci.drugId.unique())
    with_db = [d for d in ci_drugs if chembl_to_db.get(d)]
    in_pk = [d for d in with_db if chembl_to_db[d] & pk_drugs]
    multi = [d for d in with_db if len(chembl_to_db[d] & pk_drugs) > 1]
    db_to_chembl: dict[str, set[str]] = defaultdict(set)
    for c in ci_drugs:
        for db in chembl_to_db.get(c, ()):
            db_to_chembl[db].add(c)
    db_multi = {db: cs for db, cs in db_to_chembl.items() if len(cs) > 1}
    for d in ci_drugs:
        if not chembl_to_db.get(d):
            issues.append({"source": "OT", "entity_type": "drug", "id": d, "reason": "no DrugBank xref in drug_molecule"})
        elif not chembl_to_db[d] & pk_drugs:
            issues.append({"source": "OT", "entity_type": "drug", "id": d, "reason": "DrugBank id not in PrimeKG: " + ",".join(sorted(chembl_to_db[d]))})
        elif d in multi:
            issues.append({"source": "OT", "entity_type": "drug", "id": d, "reason": "maps to >1 PrimeKG drug"})
    for db, cs in db_multi.items():
        issues.append({"source": "OT", "entity_type": "drug", "id": db, "reason": "DrugBank id shared by ChEMBL ids: " + ",".join(sorted(cs))})
    stats["ot_drugs"] = {"total": len(ci_drugs), "with_drugbank": len(with_db), "in_primekg": len(in_pk),
                         "chembl_to_multi_primekg": len(multi), "drugbank_shared_by_multi_chembl": len(db_multi)}

    # --- OT clinical_indication diseases: MONDO -> PrimeKG
    ci_dis = sorted(ci.diseaseId.unique())
    prefix_counts = pd.Series([d.split("_")[0] for d in ci_dis]).value_counts().to_dict()
    mondo = [d for d in ci_dis if d.startswith("MONDO_")]
    dis_in_pk = [d for d in mondo if d in mondo_to_node]
    dis_multi = [d for d in dis_in_pk if len(mondo_to_node[d]) > 1]
    for d in ci_dis:
        if not d.startswith("MONDO_"):
            issues.append({"source": "OT", "entity_type": "disease", "id": d, "reason": "non-MONDO id (needs ontology bridge)"})
        elif d not in mondo_to_node:
            issues.append({"source": "OT", "entity_type": "disease", "id": d, "reason": "MONDO id not in PrimeKG"})
        elif d in dis_multi:
            issues.append({"source": "OT", "entity_type": "disease", "id": d, "reason": "MONDO id in >1 PrimeKG node"})
    stats["ot_diseases"] = {"total": len(ci_dis), "by_prefix": prefix_counts, "mondo": len(mondo),
                            "in_primekg": len(dis_in_pk), "mondo_in_multi_primekg_nodes": len(dis_multi)}

    # --- OT pairs mappable on both ends, by clinical stage
    ci["drug_ok"] = ci.drugId.map(lambda d: bool(chembl_to_db.get(d, set()) & pk_drugs))
    ci["dis_ok"] = ci.diseaseId.map(lambda d: d in mondo_to_node)
    ci["both_ok"] = ci.drug_ok & ci.dis_ok
    by_stage = ci.groupby("maxClinicalStage").agg(pairs=("both_ok", "size"), mapped=("both_ok", "sum"))
    stats["ot_pairs"] = {"total": len(ci), "drug_mapped": int(ci.drug_ok.sum()), "disease_mapped": int(ci.dis_ok.sum()),
                         "both_mapped": int(ci.both_ok.sum()),
                         "by_stage": {k: {"pairs": int(v.pairs), "mapped": int(v.mapped)} for k, v in by_stage.iterrows()}}

    # --- repoDB: DrugBank direct; UMLS -> OT disease -> MONDO -> PrimeKG
    r_drugs = sorted(repodb.drugbank_id.dropna().unique())
    r_dis = sorted(repodb.ind_id.dropna().unique())
    r_dis_ot = {u: umls_to_ot.get(u, set()) for u in r_dis}
    r_dis_pk = {u: {o for o in ots if o in mondo_to_node} for u, ots in r_dis_ot.items()}
    for u in r_dis:
        if not r_dis_ot[u]:
            issues.append({"source": "repoDB", "entity_type": "disease", "id": u, "reason": "UMLS not in OT disease dbXRefs"})
        elif not r_dis_pk[u]:
            issues.append({"source": "repoDB", "entity_type": "disease", "id": u, "reason": "OT match has no PrimeKG MONDO: " + ",".join(sorted(r_dis_ot[u]))})
        elif len(r_dis_pk[u]) > 1:
            issues.append({"source": "repoDB", "entity_type": "disease", "id": u, "reason": "UMLS maps to >1 MONDO: " + ",".join(sorted(r_dis_pk[u]))})
    for d in r_drugs:
        if d not in pk_drugs:
            issues.append({"source": "repoDB", "entity_type": "drug", "id": d, "reason": "DrugBank id not in PrimeKG"})
    repodb["both_ok"] = repodb.drugbank_id.isin(pk_drugs) & repodb.ind_id.map(lambda u: bool(r_dis_pk.get(u)))
    stats["repodb"] = {
        "drugs": len(r_drugs), "drugs_in_primekg": sum(d in pk_drugs for d in r_drugs),
        "diseases": len(r_dis), "diseases_in_ot": sum(bool(v) for v in r_dis_ot.values()),
        "diseases_in_primekg": sum(bool(v) for v in r_dis_pk.values()),
        "diseases_multi_mondo": sum(len(v) > 1 for v in r_dis_pk.values()),
        "rows": len(repodb), "rows_both_mapped": int(repodb.both_ok.sum()),
        "rows_both_mapped_by_status": repodb[repodb.both_ok].status.value_counts().to_dict(),
    }

    # --- write
    (args.out_dir / "mapping_coverage.json").write_text(json.dumps(stats, indent=2, ensure_ascii=False) + "\n")
    pd.DataFrame(issues).to_csv(args.out_dir / "mapping_issues.csv", index=False)
    s = stats
    od, ods, op, rp = s["ot_drugs"], s["ot_diseases"], s["ot_pairs"], s["repodb"]
    stage_rows = "\n".join(f"| {k} | {v['pairs']:,} | {pct(v['mapped'], v['pairs'])} |" for k, v in
                           sorted(op["by_stage"].items(), key=lambda kv: -kv[1]["pairs"]))
    md = f"""# ID mapping coverage (데이터 점검)

- 생성: {datetime.now().astimezone().isoformat(timespec='seconds')} by `scripts/id_mapping_coverage.py`
- 방법: 정확한 ID 교차참조만 사용 (이름·fuzzy 매칭 없음). 미해결 건은 `mapping_issues.csv`.

## Open Targets 26.09 `clinical_indication` → PrimeKG

| 항목 | 결과 |
| --- | --- |
| 약물 (ChEMBL) → DrugBank xref 있음 | {pct(od['with_drugbank'], od['total'])} |
| 약물 → PrimeKG 약물 노드 | {pct(od['in_primekg'], od['total'])} |
| ChEMBL 1개 → PrimeKG 약물 여러 개 | {od['chembl_to_multi_primekg']:,} |
| DrugBank 1개를 여러 ChEMBL이 공유 (salt/parent 등) | {od['drugbank_shared_by_multi_chembl']:,} |
| 질병 ID prefix | {', '.join(f'{k} {v:,}' for k, v in ods['by_prefix'].items())} |
| 질병 (MONDO) → PrimeKG 질병 노드 | {pct(ods['in_primekg'], ods['total'])} (MONDO 중 {pct(ods['in_primekg'], ods['mondo'])}) |
| MONDO 1개가 PrimeKG 노드 여러 개에 속함 | {ods['mondo_in_multi_primekg_nodes']:,} |
| **약물-질병 쌍 양쪽 모두 매핑** | **{pct(op['both_mapped'], op['total'])}** |

### 임상 단계별 쌍 매핑

| maxClinicalStage | 쌍 | 양쪽 매핑 |
| --- | ---: | --- |
{stage_rows}

## repoDB v2.1 → PrimeKG

| 항목 | 결과 |
| --- | --- |
| 약물 (DrugBank) → PrimeKG | {pct(rp['drugs_in_primekg'], rp['drugs'])} |
| 적응증 (UMLS) → OT disease (dbXRefs) | {pct(rp['diseases_in_ot'], rp['diseases'])} |
| 적응증 → PrimeKG (UMLS→OT MONDO) | {pct(rp['diseases_in_primekg'], rp['diseases'])} |
| UMLS 1개 → MONDO 여러 개 | {rp['diseases_multi_mondo']:,} |
| **행 양쪽 모두 매핑** | **{pct(rp['rows_both_mapped'], rp['rows'])}** · status: {', '.join(f'{k} {v:,}' for k, v in rp['rows_both_mapped_by_status'].items())} |

## 해석 시 주의

- PrimeKG에 없는 약물·질병은 graph 기반 모델의 transductive 평가 대상이 될 수 없다 (inductive 범위는 G1에서 결정).
- 다대다 매핑은 임의 병합하지 않았다. 처리 규칙은 `entity_map` 작성 시 결정한다.
- repoDB 질병은 OT disease의 UMLS xref 하나만으로 연결했으므로, MONDO의 UMLS xref 등 추가 bridge로 커버리지가 바뀔 수 있다.
- 약물 매핑 포화 확인 (2026-10-23, 수동): UniChem ChEMBL→DrugBank 전체 매핑(src1src2)으로 대체·합집합해도 PrimeKG 매핑 약물 수가 동일(3,090)했다.
  즉 미매핑 약물은 매핑 자원 부족이 아니라 PrimeKG 약물 집합(7,957개)에 없는 약물이다. 매핑된 약물은 대부분 승인 약물이다.
"""
    (args.out_dir / "mapping_coverage.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
