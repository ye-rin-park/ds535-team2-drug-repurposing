# 실험 규칙 확정(10/26) 결정용 수치

- 생성: 2026-10-23T23:54:05+09:00 by `scripts/g1_options.py`
- 단위: PrimeKG (약물 노드, 질병 노드) 쌍. OT 매핑 쌍 32,920개 → PrimeKG 쌍 **32,042개** (MONDO_grouped 노드 등으로 병합)
- 날짜: CT.gov `trialStartDate` (사건일, 공개일 아님)

## Q1. 주 endpoint

| | 2020 / 2022-12 | 2021 / 2023-12 |
| --- | --- | --- |
| 모든 단계: train positive (날짜 있음) | 23,792 | 24,939 |
| 모든 단계: val 신규 | 2,030 | 1,738 |
| 모든 단계: test 신규 | 2,815 | 1,960 |
| Phase 2+: train positive (날짜 있음) | 16,358 | 17,090 |
| Phase 2+: val 신규 | 1,305 | 1,126 |
| Phase 2+: test 신규 | 1,908 | 1,355 |

승인 endpoint: 쌍에 연결된 APPROVAL 단계 보고서 11,374건 중 유효 날짜가 있는 것은 10건 → **승인 시점 기반 endpoint는 현재 데이터로 불가.**

## Q3. 날짜 없는 쌍

- PrimeKG 쌍 3,405개. 최고 단계: APPROVAL 2,504, PHASE_2 306, PHASE_3 208, UNKNOWN 165, PHASE_1 101, PHASE_1_2 46
- 대부분 label 출처(DailyMed 등)의 승인 적응증 → cutoff 이전부터 알려졌을 가능성이 높지만 날짜로 확인 불가.
- 선택지 A (train known positive로 포함): 모든 단계 train positive 23,792 → 27,197 (2020 기준). 선택지 B: 주 실험에서 제외.
- 어느 쪽이든 test 신규 사건으로는 쓰지 않는다.

## Q4·Q5. 평가 범위와 후보 약물집합 (모든 단계 endpoint, 날짜 없는 쌍은 known으로 계산)

| | 2020 / 2022-12 | 2021 / 2023-12 |
| --- | --- | --- |
| 후보 C1: PrimeKG 약물 전체 | 7,957 | 7,957 |
| 후보 C2: cutoff 이전 임상 근거가 있는 약물 | 2,848 | 2,855 |
| test 신규 쌍 | 2,815 | 1,960 |
| └ C2로도 커버되는 test 쌍 (약물에 이전 근거 있음) | 2,783 | 1,945 |
| test 질병 수 | 838 | 704 |
| └ train positive가 있는 질병 (warm) | 740 | 633 |

## 인기도 (Dongbeen 참고)

| | 2020 / 2022-12 | 2021 / 2023-12 |
| --- | --- | --- |
| train degree 상위 10% 약물 수 | 284 | 285 |
| test 신규 쌍 중 상위 10% 약물이 포함된 쌍 | 1,518 | 1,019 |
| test 약물의 train degree 중앙값 | 25 | 27 |
| train 약물 전체의 degree 중앙값 | 3 | 3 |

## Q6. PrimeKG 직접 약물-질병 관계 (방향 1개 기준)

| relation | edge 수 | OT 임상 쌍과 일치 |
| --- | ---: | ---: |
| contraindication | 30,675 | 656 |
| indication | 9,388 | 2,225 |
| off-label use | 2,568 | 435 |

## Q7. 실패 근거 (cutoff 이전 CT.gov 중단 시험)

| | 2020 / 2022-12 | 2021 / 2023-12 |
| --- | --- | --- |
| 중단(terminated/withdrawn/suspended) 시험이 있는 쌍 | 7,026 | 7,342 |
| └ 효능 부족(Negative) 사유 | 919 | 960 |
| └ 안전성 사유 | 512 | 528 |
| cutoff 이전 시험이 모두 중단된 쌍 | 2,781 | 2,880 |

repoDB 실패(Terminated/Withdrawn/Suspended) 행 → PrimeKG 쌍 1,916개, 그중 OT 임상 쌍과 겹침 1,049개.

**개념 주의:** "임상 진입"을 endpoint로 하면 중단된 시험이 있는 쌍도 positive다. 실패 근거를 negative 쪽 정보로 쓰려면
(a) endpoint를 "진입"이 아닌 "단계 진척/성공"으로 바꾸거나, (b) 진입 endpoint는 유지하고 실패 근거를 ambiguity/weight 특성으로만 쓰는 방식 중 하나를 G1에서 정해야 한다.
