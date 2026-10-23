# Ye Rin Park | 일자별 작업 계획 (Day 1 ~ Day 15)

팀 일정표의 단계에 맞춘 개인 작업 분할 (단계 이름: 데이터 점검 완료 · 실험 규칙 확정 · 데이터 전달 · 실험 연결 확인 · 중간 결과 확정 · 내부 완료 = 원래 일정표의 G0~G5). 날짜는 KST. 각 Day의 "완료 기준"을 못 채우면 [팀 일정표 8절](02_Team_Timeline_Checklist_2026-11-05_KO.md)의 fallback을 적용하고 `reports/blocker_log.md`에 기록한다.

| Day | 날짜 | 작업 | 완료 기준 | 팀 의존성 |
| --- | --- | --- | --- | --- |
| **1** | 10/22 목 | 저장소 뼈대, 감사 스크립트(`scripts/audit_raw.py`), 업로드된 파일 1차 감사, GitHub 저장소·4인 초대 | 스크립트+테스트 통과, manifest 초안, 팀원이 clone 가능 | 팀원 GitHub ID |
| **2** | 10/23 금 | 업로드 완료된 5개 전체 감사: kg.csv relation·ID·provenance, biomed_core 구성, OT part 1~3 일치·중복·누락. 추가 수집 목록 확정 | **데이터 점검 완료**: data_audit.md 공유, 파일별 `재사용/변환/추가 필요/부적합` 결정 | 데이터 업로드 |
| **3** | 10/24 토 | ID namespace·매핑 coverage(EFO/MONDO ↔ kg ID, 약물 ID), 시간 필드 실제 분포, 가능한 cutoff 후보와 A/B/C 수준 판단. P0 부족분 확보 | coverage 표, cutoff 후보 비교안 | Jihyeon endpoint 초안 |
| **4** | 10/25 일 → 10/26 월 | 팀 의견 마감(10/25 23:59), `protocol_v1.md` 결정 기록·동결(10/26): endpoint, t_train/t_val/t_test, 후보집합, 기존 positive 처리, fallback 수준 | **실험 규칙 확정** 동결 | Jihyeon, Chanhyeok, Dongbeen |
| **5** | 10/26 월 | entity_map, evidence, pairs, splits, graph_train 생성; 누수 검사 | benchmark rc + leakage_checks.json | — |
| **6** | 10/27 화 | candidates, train_pair_features(train-only degree/exposure/proxy 입력), checksums, dataset_stats, handoff.md | **데이터 전달**: 모델·평가 담당이 로드 성공 | Seok Hwan, Chanhyeok 로드 확인 |
| **7** | 10/28 수 | split·마스킹·매핑 이슈 수정, version 기록 | 수정 version 공지 | 수신자 이슈 |
| **8** | 10/29 목 | N0/N1/N2 세 조건의 data hash·시간 준수 점검 | **실험 연결 확인** 지원 | Seok Hwan, Dongbeen |
| **9** | 10/30 금 | 데이터 통계·누수 표 확정, 본실험 데이터 동결 | 동결 version | — |
| **10** | 10/31 토 | 사후 future-positive overlap 진단 자료 (실험과 분리) | 진단용 파일 | — |
| **11** | 11/01 일 | 사후 진단·데이터 한계 원고 | 원고 초안 | — |
| **12** | 11/02 월 | 보고서 [5] 최종 초안, [1]·[2]·[4]·[6] 근거 인계 | **중간 결과 확정** | Jihyeon 취합 |
| **13~15** | 11/03~05 | split/날짜/출처 교차 검토, 재현 절차, 데이터·재현 패키지 최종 확인 | **내부 완료** 11/05 18:00 | 전원 |

## Day 1 기록 (2026-10-22)

- 저장소 뼈대: README, CONTRIBUTING, .gitignore(원본·대용량 제외), requirements, CI(pytest), PR 템플릿, blocker_log.
- `scripts/audit_raw.py`: 파일 크기·SHA-256·형식, ZIP 멤버 목록(무해제), 텍스트 헤더, parquet schema·행 수. fixture 테스트 통과.
- 1차 감사 결과 (업로드된 1개 파일만):
  - `opentargets_association_26.09_part_2.zip`은 **독립 ZIP**(분할 압축 아님)이며 `opentargets_26.09/association_overall_direct/` parquet part 00005~00009, 합계 2,601,654행.
  - schema: `diseaseId, targetId, aggregationType, aggregationValue, associationScore, evidenceCount, timeseries(year, associationScore, novelty, yearlyEvidenceCount), currentNovelty`.
  - 해석: **타깃-질병 association**이며 약물-질병 라벨이 아님. 연도별 timeseries는 cutoff 이전 특성(예: ambiguity proxy) 후보로 검토 가능. 단 연도는 근거 발생 연도이며 공개 시점과 같다는 보장은 없음(미검증).
  - part_1에 00000~00004가 있을 것으로 예상되나 미확인. part_3 내용 미확인.
- 미완료: 나머지 4개 파일 업로드 대기, source·release·라이선스 수동 확인.

## Day 2 기록 (2026-10-23)

- 다운로드 완료(10/22 23:13): PrimeKG `kg.csv` 공식 md5 일치, OT 26.09 `clinical_indication`·`clinical_report`·`drug_molecule`·`drug_mechanism_of_action`. 재현: `scripts/download_sources.sh`.
- 전체 감사 재실행: 8개 파일 (`artifacts/benchmark_v1/data_audit.md`, `manifest.csv`). OT association part_1은 아직 미업로드.
- PrimeKG: 8,100,498행(= 4,050,249 관계 × 양방향), 노드 129,312개(논문 129,375와 63 차이 → Day 3에 해결). 약물 DrugBank, 질병 MONDO(+MONDO_grouped).
  - **누수 경로**: drug→disease 직접 관계 indication 9,388 / off-label 2,568 / contraindication 30,675 → `graph_train`에서 마스킹 또는 cutoff 이전만 유지.
- ID 매핑 (`scripts/id_mapping_coverage.py` → `mapping_coverage.md`, `mapping_issues.csv`):
  - OT 임상 약물 11,378개 중 PrimeKG 매핑 3,090개(27.2%). UniChem으로도 동일 → 실제 부재. 매핑 약물은 대부분 승인 약물(2,471).
  - OT 임상 질병 3,631개 중 PrimeKG 2,608개(71.8%); MONDO id는 98.0% 매핑, 비MONDO(EFO 468, HP 439 등)는 bridge 필요.
  - OT 약물-질병 쌍 86,451개 중 양쪽 매핑 32,920개(38.1%), APPROVAL 4,534 / PHASE_3 6,549 / PHASE_2 11,076.
  - repoDB 행 13,558개 중 양쪽 매핑 8,248개(60.8%; Approved 4,674 / Terminated 2,658 / Withdrawn 841 / Suspended 75).
  - PrimeKG의 indication 보유 약물 1,801개 중 1,424개가 OT 임상 라벨에 등장.
- 해석: PrimeKG 기반 후보집합은 사실상 "기존(주로 승인) 약물의 새 적응증" = 재창출 범위. 신약 후보 물질은 graph에 없어 transductive 평가 대상이 아님 → 10/26 실험 규칙 확정 때 범위로 명시.
- 시간 coverage (`scripts/temporal_coverage.py` → `temporal_coverage.md/json`):
  - 매핑 쌍 32,920개 중 CT.gov 유효 시작일 있음 29,454개, 날짜 없음 3,466개(DailyMed·TTD·ATC 등 label 출처).
  - 최초 임상 근거 연도별 약 1,000~1,400쌍(2005~2021), 2022 이후 감소(923→732; 2026은 9월까지).
  - cutoff 후보(모든 단계 endpoint): 2020/2022-12 → test 신규 2,906쌍·876질병, 2021/2023-12 → 2,019쌍·734질병, 2022/2024-06 → 1,636쌍·621질병.
  - test 신규 쌍 중 PrimeKG에 이미 직접 관계가 있는 쌍 약 5% (예: 2020 시나리오 147쌍, indication 71) → 마스킹/제외 규칙 필요.
  - 한계: trialStartDate는 사건일(공개일 아님). cutoff 확정은 10/26 실험 규칙 확정 때 Jihyeon·Chanhyeok과 (카카오톡).

## Day 3 기록 (2026-10-23)

- PrimeKG 노드 수: index 기준 129,375(논문과 일치). (id, type) 기준 63개 적은 것은 중복 노드 63쌍(유전자 61: 같은 NCBI ID의 옛/새 이름, anatomy 2). 약물·질병은 중복 없음 → 노드 키는 `x_index`.
- 버그 수정: PrimeKG 직접 관계 사전이 같은 쌍의 여러 관계를 덮어쓰던 문제 (`temporal_coverage.py`). indication 일치 수가 1~4씩 증가, 전체 누수 수치는 불변.
- `scripts/g1_options.py` → `g1_options.md/json` (단위: PrimeKG 쌍 32,042개):
  - endpoint: 승인 endpoint는 날짜 부족으로 불가(APPROVAL 보고서 11,374건 중 날짜 10건). 모든 단계 vs Phase 2+ 비교표.
  - 날짜 없는 쌍 3,405개, 그중 APPROVAL 2,504 → train known positive 포함 여부가 10/26 확정 때 정할 질문.
  - 후보: C1 PrimeKG 약물 7,957 vs C2 cutoff 이전 근거 약물 ≈2,850. test 신규 쌍의 99%가 C2 약물.
  - 인기도: test 약물의 train degree 중앙값 25 vs 전체 3; test 쌍의 54%(2020)가 상위 10% 약물 → 인기도 baseline이 강할 것.
  - 실패 근거: cutoff 이전 중단 시험이 있는 쌍 ≈7,000 (Negative 919, Safety 512, 모두 중단 2,781). repoDB 실패 → PrimeKG 쌍 1,916.
  - 개념 쟁점: 진입 endpoint에서는 실패 쌍도 positive → endpoint 재정의 또는 실패를 ambiguity 특성으로만 사용 중 선택 필요.
