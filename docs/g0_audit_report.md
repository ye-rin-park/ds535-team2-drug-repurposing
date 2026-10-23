# 데이터 점검 보고서

작성: Ye Rin Park · 2026-10-23 (KST) · 단계: 데이터 점검 완료 (원래 일정표의 G0)
근거 파일: `artifacts/benchmark_v1/` (`data_audit.md`, `manifest.csv`, `mapping_coverage.md`, `mapping_issues.csv`, `temporal_coverage.md`)
재현: `./scripts/download_sources.sh` → `python scripts/audit_raw.py` → `python scripts/id_mapping_coverage.py` → `python scripts/temporal_coverage.py`

> 아래 수치는 모두 실제 파일에서 계산했다. "미검증"으로 표시한 항목은 아직 확인하지 않은 것이다.

## 1. 요약

- **핵심 benchmark는 현재 데이터로 구축 가능하다.** PrimeKG(graph) + Open Targets 26.09 임상 근거(날짜 있는 라벨) + repoDB(실패 근거 보조).
- 날짜 있는 약물-질병 라벨은 팀 수집본에 없었고, OT 26.09 `clinical_indication`·`clinical_report`를 추가로 받아 해결했다. AACT는 지금 단계에서 필수가 아니다.
- PrimeKG에 매핑되는 OT 임상 쌍은 **32,920개**, 그중 **29,454개**에 ClinicalTrials.gov 시험 시작일이 있다.
- 매핑되는 약물은 대부분 기존 승인 약물이다 → 이 benchmark는 **기존 약물의 새 적응증(재창출)** 범위가 된다.
- 고정 PrimeKG graph 안에 약물-질병 직접 관계가 있어 **라벨 누수 경로**가 존재한다 (test 신규 쌍의 약 5%).

## 2. 파일별 판정

| 데이터 | 규모 | 판정 | 용도 / 처리 |
| --- | --- | --- | --- |
| PrimeKG `kg.csv` (공식 md5 일치) | 8,100,498행 = 4,050,249 관계 × 양방향, 노드 129,375 (index 기준) | **변환 후 재사용** | graph backbone. 약물-질병 직접 관계(indication 9,388 / off-label 2,568 / contraindication 30,675) 마스킹 필요 |
| OT `clinical_indication` | 86,451 쌍 | **변환 후 재사용** | 주 라벨(쌍, 최고 임상 단계) |
| OT `clinical_report` | 289,954 보고서 | **변환 후 재사용** | 라벨 날짜(`trialStartDate`), 시험 상태, 중단 사유 분류 |
| OT `drug_molecule` | 19,170 약물 | **그대로 재사용** | ChEMBL → DrugBank 매핑 |
| OT `disease` (biomed_core) | 45,896 질병 | **그대로 재사용** | MONDO/EFO ID, UMLS 교차참조(repoDB 연결) |
| repoDB v2.1 (biomed_core) | 13,558행, 날짜 없음 | **변환 후 재사용 (보조)** | 실패 근거(Terminated/Withdrawn/Suspended). temporal test에는 사용 안 함 |
| OT `drug_mechanism_of_action` | 6,092행 | 보류 | 약물-타깃 특성 후보 (PrimeKG `drug_protein`과 중복 여부 확인 전) |
| OT `target` (biomed_core) | 78,733 타깃 | 보류 | Ensembl ID → PrimeKG(NCBI) 매핑 필요 시에만 |
| OT `association_overall_direct` | part_1~3: 14/14 파티션 (SHA-256 일치) | **보류 (조건부)** | 2026-09 snapshot 점수는 과거 cutoff에 쓰면 미래 정보. 연도별 `timeseries`로 cutoff 이전 특성만 만들 수 있는지 검토 |
| AACT | — | 현재 불필요 | `clinical_report`가 CT.gov를 포함. 공개일이 필요하면 CT.gov API로 해당 NCT만 보충 |
| PRISM | — | 보류 | 선택 확장 |

무결성: biomed_core의 `manifest.json`에 기록된 19개 파일(association 14, target 3, disease 1, repoDB 1) SHA-256 모두 일치.

## 3. ID 매핑 (정확한 ID 교차참조만 사용)

| 대상 | PrimeKG 매핑 |
| --- | --- |
| OT 임상 약물 (ChEMBL → DrugBank) | 3,090 / 11,378 (27.2%) |
| OT 임상 질병 (MONDO) | 2,608 / 3,631 (71.8%), MONDO ID만 보면 98.0% |
| **OT 약물-질병 쌍** | **32,920 / 86,451 (38.1%)** — APPROVAL 4,534 · PHASE_3 6,549 · PHASE_2 11,076 |
| repoDB 행 (DrugBank, UMLS → OT → MONDO) | 8,248 / 13,558 (60.8%) — Approved 4,674 · Terminated 2,658 · Withdrawn 841 · Suspended 75 |

- 약물 매핑은 포화 상태다. UniChem 전체 ChEMBL→DrugBank 매핑으로 바꿔도 3,090개로 동일했다. 미매핑 약물은 PrimeKG(약물 7,957개)에 실제로 없다.
- 미매핑 질병은 주로 MONDO가 아닌 ID(EFO 468, HP 439)다.
- 미해결 10,185건은 사유별로 `mapping_issues.csv`에 있다. 다대다 매핑은 임의로 병합하지 않았다.

## 4. 시간 가용성

- 날짜 기준: 쌍에 연결된 ClinicalTrials.gov 보고서의 `trialStartDate` 최솟값 (유효 범위 1990-01-01 ~ 2026-09-30).
- 매핑 쌍 32,920개 중 날짜 있음 29,454개, 날짜 없음 3,466개(DailyMed·TTD·ATC 등 label 출처만).
- 최초 임상 근거 연도: 2005~2021년 매년 약 1,000~1,400쌍, 2022년 이후 감소(923 → 732).

| cutoff (train / val 끝) | train positive | val 신규 | test 신규 | test 질병 (≥3쌍) | test 중 PrimeKG 직접 관계 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2019 / 2021-12 | 23,056 | 2,569 | 3,829 | 1,008 (446) | 196 |
| 2020 / 2022-12 | 24,444 | 2,104 | 2,906 | 876 (348) | 147 |
| 2021 / 2023-12 | 25,625 | 1,810 | 2,019 | 734 (244) | 96 |
| 2022 / 2024-06 | 26,548 | 1,270 | 1,636 | 621 (198) | 80 |

endpoint = 모든 단계의 신규 임상 진입. Phase 2+로 좁히면 약 2/3 규모 (`temporal_coverage.md` 참고).

**시간 계약 수준 판단:** 라벨 시간은 검증 가능하지만 PrimeKG graph에는 관계별 날짜가 없다 → 지시서 5.3의 **B 수준(retrospective temporal-label benchmark)**. "strict prospective"라고 쓰지 않는다.

## 5. 확인된 위험과 한계

| 위험 | 영향 | 대응 |
| --- | --- | --- |
| PrimeKG 내 약물-질병 직접 관계 | test 신규 쌍의 약 5%가 graph에 이미 존재 → 누수 | `graph_train`에서 마스킹 (규칙은 10/26 protocol 확정 때) |
| 고정 graph의 시점 (PrimeKG 2022-05 공개) | 이른 cutoff일수록 graph에 미래 정보 혼입 | cutoff 2020~2021 권장, 한계 명시 |
| `trialStartDate` = 사건일 | 공개 시점과 다를 수 있음 | 한계 명시 또는 CT.gov first-posted로 보완 |
| OT association 점수 = 2026 snapshot | 특성으로 쓰면 미래 정보 | 사용 보류, timeseries 기반 pre-cutoff 특성만 검토 |
| 미매핑 약물 (신약 후보, 항체 등) | 평가 범위 축소 | 재창출 범위로 명시 |
| PrimeKG 중복 노드 63쌍 | 같은 NCBI ID의 옛/새 유전자 이름(61), anatomy(2). index 기준 노드 수는 논문과 동일(129,375) | 노드 키는 `x_index`; 병합 여부는 Seok Hwan과 결정 |
| `/data` 디스크 99% 사용 | 대용량 해제 불가 | ZIP 무해제 읽기, 필요한 열만 저장 |

라이선스·이용조건은 각 출처에서 아직 확인하지 않았다 (미검증).

## 6. 실험 규칙 확정(의견 10/25 23:59까지 카카오톡, 확정 10/26)에서 정할 질문

각 질문의 제안안과 결정 칸은 [protocol 초안](protocol_v1.md)의 "결정 요약표"에 있다. 아래 표의 첫 열은 그 표의 번호다.

| protocol 번호 | 질문 | 선택지 / 제안 | 결정 참여 |
| --- | --- | --- | --- |
| 결정 2 | 주 endpoint | 모든 단계 신규 임상 진입 / Phase 2+ 진입 / 승인 (승인은 날짜 부족) | Jihyeon, Ye Rin |
| 결정 3 | cutoff | 2020/2022-12 또는 2021/2023-12 (test 끝 2026-09-30) | Ye Rin, Jihyeon, Chanhyeok |
| 결정 4 | 날짜 없는 쌍 3,466개 (OT 쌍 기준. PrimeKG 쌍으로 합치면 3,405개) | train known positive로 포함 / 주 실험에서 제외 | Jihyeon, Chanhyeok |
| 결정 5 | 평가 범위 | PrimeKG에 있는 약물·질병만 (transductive), 비MONDO 질병 제외 | 전원 |
| 결정 6 | 후보 약물집합 | PrimeKG 약물 전체(7,957) / 임상 근거가 있는 약물(전체 기간 3,090, cutoff 2020 이전만 보면 2,848) — 인기도 편향에 영향 | Chanhyeok, Dongbeen |
| 결정 7 | PrimeKG 직접 관계 처리 | 전부 마스킹 / cutoff 이전 라벨과 일치하는 것만 유지 / contraindication 별도 처리 | Ye Rin, Seok Hwan |
| 결정 8 | 실패 근거 사용과 documented_failure 정의 | `clinical_report` 중단 사유(Negative·Safety vs 모집·사업 사유) + repoDB 상태 | Jihyeon, Dongbeen |
| 번호 없음 (protocol 6절 N2) | ambiguity proxy 입력 | cutoff 이전 임상 단계, 중단 사유, graph 근접성 등 실제 확보 필드 중 선택 | Dongbeen, Jihyeon |

결정 1(시간 계약 수준), 결정 9(지표), 결정 10(seed·예산)은 이 보고서 작성 후 protocol 초안에서 추가한 항목이다.

## 7. 다음 단계 (Ye Rin)

- Day 3: 결정용 선택지별 수치 → [`artifacts/benchmark_v1/g1_options.md`](../artifacts/benchmark_v1/g1_options.md)
- 10/25(일) 23:59 의견 마감 → 10/26(월) `protocol_v1.md` 동결 (위 질문의 결정 기록).
- Day 5~6 (10/26~27): `entity_map`, `evidence`, `pairs`, `splits`, `graph_train`, 누수 검사 → benchmark v1 데이터 전달.
