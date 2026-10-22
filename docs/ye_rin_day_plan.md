# Ye Rin Park | 일자별 작업 계획 (Day 1 ~ Day 15)

팀 일정표의 게이트(G0~G5)에 맞춘 개인 작업 분할. 날짜는 KST. 각 Day의 "완료 기준"을 못 채우면 [팀 일정표 8절](02_Team_Timeline_Checklist_2026-11-05_KO.md)의 fallback을 적용하고 `reports/blocker_log.md`에 기록한다.

| Day | 날짜 | 작업 | 완료 기준 | 팀 의존성 |
| --- | --- | --- | --- | --- |
| **1** | 10/22 목 | 저장소 뼈대, 감사 스크립트(`scripts/audit_raw.py`), 업로드된 파일 1차 감사, GitHub 저장소·4인 초대 | 스크립트+테스트 통과, manifest 초안, 팀원이 clone 가능 | 팀원 GitHub ID |
| **2** | 10/23 금 | 업로드 완료된 5개 전체 감사: kg.csv relation·ID·provenance, biomed_core 구성, OT part 1~3 일치·중복·누락. 추가 수집 목록 확정 | **G0**: data_audit.md 공유, 파일별 `재사용/변환/추가 필요/부적합` 결정 | 데이터 업로드 |
| **3** | 10/24 토 | ID namespace·매핑 coverage(EFO/MONDO ↔ kg ID, 약물 ID), 시간 필드 실제 분포, 가능한 cutoff 후보와 A/B/C 수준 판단. P0 부족분 확보 | coverage 표, cutoff 후보 비교안 | Jihyeon endpoint 초안 |
| **4** | 10/25 일 | `protocol_v1.md` 작성: endpoint, t_train/t_val/t_test, 후보집합, 기존 positive 처리, fallback 수준 | **G1** 동결 | Jihyeon, Chanhyeok, Dongbeen |
| **5** | 10/26 월 | entity_map, evidence, pairs, splits, graph_train 생성; 누수 검사 | benchmark rc + leakage_checks.json | — |
| **6** | 10/27 화 | candidates, train_pair_features(train-only degree/exposure/proxy 입력), checksums, dataset_stats, handoff.md | **G2**: 모델·평가 담당이 로드 성공 | Seok Hwan, Chanhyeok 로드 확인 |
| **7** | 10/28 수 | split·마스킹·매핑 이슈 수정, version 기록 | 수정 version 공지 | 수신자 이슈 |
| **8** | 10/29 목 | N0/N1/N2 세 조건의 data hash·시간 준수 점검 | **G3** 지원 | Seok Hwan, Dongbeen |
| **9** | 10/30 금 | 데이터 통계·누수 표 확정, 본실험 데이터 동결 | 동결 version | — |
| **10** | 10/31 토 | 사후 future-positive overlap 진단 자료 (실험과 분리) | 진단용 파일 | — |
| **11** | 11/01 일 | 사후 진단·데이터 한계 원고 | 원고 초안 | — |
| **12** | 11/02 월 | 보고서 [5] 최종 초안, [1]·[2]·[4]·[6] 근거 인계 | **G4** | Jihyeon 취합 |
| **13~15** | 11/03~05 | split/날짜/출처 교차 검토, 재현 절차, 데이터·재현 패키지 최종 확인 | **G5** 11/05 18:00 | 전원 |

## Day 1 기록 (2026-10-22)

- 저장소 뼈대: README, CONTRIBUTING, .gitignore(원본·대용량 제외), requirements, CI(pytest), PR 템플릿, blocker_log.
- `scripts/audit_raw.py`: 파일 크기·SHA-256·형식, ZIP 멤버 목록(무해제), 텍스트 헤더, parquet schema·행 수. fixture 테스트 통과.
- 1차 감사 결과 (업로드된 1개 파일만):
  - `opentargets_association_26.09_part_2.zip`은 **독립 ZIP**(분할 압축 아님)이며 `opentargets_26.09/association_overall_direct/` parquet part 00005~00009, 합계 2,601,654행.
  - schema: `diseaseId, targetId, aggregationType, aggregationValue, associationScore, evidenceCount, timeseries(year, associationScore, novelty, yearlyEvidenceCount), currentNovelty`.
  - 해석: **타깃-질병 association**이며 약물-질병 라벨이 아님. 연도별 timeseries는 cutoff 이전 특성(예: ambiguity proxy) 후보로 검토 가능. 단 연도는 근거 발생 연도이며 공개 시점과 같다는 보장은 없음(미검증).
  - part_1에 00000~00004가 있을 것으로 예상되나 미확인. part_3 내용 미확인.
- 미완료: 나머지 4개 파일 업로드 대기, source·release·라이선스 수동 확인.
