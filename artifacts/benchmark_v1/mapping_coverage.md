# ID mapping coverage (데이터 점검)

- 생성: 2026-10-23T23:24:09+09:00 by `scripts/id_mapping_coverage.py`
- 방법: 정확한 ID 교차참조만 사용 (이름·fuzzy 매칭 없음). 미해결 건은 `mapping_issues.csv`.

## Open Targets 26.09 `clinical_indication` → PrimeKG

| 항목 | 결과 |
| --- | --- |
| 약물 (ChEMBL) → DrugBank xref 있음 | 5,500/11,378 (48.3%) |
| 약물 → PrimeKG 약물 노드 | 3,090/11,378 (27.2%) |
| ChEMBL 1개 → PrimeKG 약물 여러 개 | 1 |
| DrugBank 1개를 여러 ChEMBL이 공유 (salt/parent 등) | 0 |
| 질병 ID prefix | MONDO 2,660, EFO 468, HP 439, GO 27, Orphanet 23, OBA 10, MP 2, NCIT 1, OTAR 1 |
| 질병 (MONDO) → PrimeKG 질병 노드 | 2,608/3,631 (71.8%) (MONDO 중 2,608/2,660 (98.0%)) |
| MONDO 1개가 PrimeKG 노드 여러 개에 속함 | 0 |
| **약물-질병 쌍 양쪽 모두 매핑** | **32,920/86,451 (38.1%)** |

### 임상 단계별 쌍 매핑

| maxClinicalStage | 쌍 | 양쪽 매핑 |
| --- | ---: | --- |
| PHASE_2 | 28,601 | 11,076/28,601 (38.7%) |
| PHASE_3 | 15,811 | 6,549/15,811 (41.4%) |
| APPROVAL | 10,952 | 4,534/10,952 (41.4%) |
| UNKNOWN | 9,882 | 3,560/9,882 (36.0%) |
| PHASE_1 | 9,840 | 3,044/9,840 (30.9%) |
| PHASE_1_2 | 6,566 | 2,146/6,566 (32.7%) |
| PHASE_2_3 | 3,115 | 1,362/3,115 (43.7%) |
| EARLY_PHASE_1 | 1,304 | 586/1,304 (44.9%) |
| IND | 216 | 36/216 (16.7%) |
| PRECLINICAL | 117 | 21/117 (17.9%) |
| PREAPPROVAL | 47 | 6/47 (12.8%) |

## repoDB v2.1 → PrimeKG

| 항목 | 결과 |
| --- | --- |
| 약물 (DrugBank) → PrimeKG | 2,255/2,381 (94.7%) |
| 적응증 (UMLS) → OT disease (dbXRefs) | 810/1,462 (55.4%) |
| 적응증 → PrimeKG (UMLS→OT MONDO) | 715/1,462 (48.9%) |
| UMLS 1개 → MONDO 여러 개 | 0 |
| **행 양쪽 모두 매핑** | **8,248/13,558 (60.8%)** · status: Approved 4,674, Terminated 2,658, Withdrawn 841, Suspended 75 |

## 해석 시 주의

- PrimeKG에 없는 약물·질병은 graph 기반 모델의 transductive 평가 대상이 될 수 없다 (inductive 범위는 G1에서 결정).
- 다대다 매핑은 임의 병합하지 않았다. 처리 규칙은 `entity_map` 작성 시 결정한다.
- repoDB 질병은 OT disease의 UMLS xref 하나만으로 연결했으므로, MONDO의 UMLS xref 등 추가 bridge로 커버리지가 바뀔 수 있다.
- 약물 매핑 포화 확인 (2026-10-23, 수동): UniChem ChEMBL→DrugBank 전체 매핑(src1src2)으로 대체·합집합해도 PrimeKG 매핑 약물 수가 동일(3,090)했다.
  즉 미매핑 약물은 매핑 자원 부족이 아니라 PrimeKG 약물 집합(7,957개)에 없는 약물이다. 매핑된 약물은 대부분 승인 약물이다.
