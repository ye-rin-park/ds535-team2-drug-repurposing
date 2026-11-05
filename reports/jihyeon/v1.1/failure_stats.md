# 실패 근거 분석 (t_train = 2021-06-30)

- 생성: `failure_evidence.py` · 데이터: Open Targets 26.09 `clinical_indication` + `clinical_report`, PrimeKG `kg.csv`
- 단위: PrimeKG (약물, 질병) 쌍 중 t_train 이전에 유효한 날짜의 CT.gov 시험이 있는 24,393쌍 · 시험 51,366건

## 1. 수치 대조 (같은 정의로 재계산 · benchmark Benchmark_v1.1)

| 항목 | 이 스크립트 | benchmark pairs.parquet |
| --- | --- | --- |
| 중단 시험이 하나라도 있는 쌍 | 7,188 | 7,188 |
| └ 효능 부족(Negative) 사유 | 946 | 946 |
| └ 안전성 사유 | 522 | 522 |
| 이전 시험이 모두 중단된 쌍 | 2,838 | 2,838 |
| documented_failure (모두 중단 + 효능/안전성) | 323 | 323 |

## 2. 시험 상태 분포 (t_train 이전 시험)

| status | trials |
| --- | --- |
| COMPLETED | 34,247 |
| UNKNOWN | 6,422 |
| TERMINATED | 6,158 |
| ACTIVE_NOT_RECRUITING | 1,766 |
| WITHDRAWN | 1,764 |
| RECRUITING | 824 |
| SUSPENDED | 125 |
| ENROLLING_BY_INVITATION | 20 |
| NOT_YET_RECRUITING | 17 |
| NO_LONGER_AVAILABLE | 12 |
| APPROVED_FOR_MARKETING | 10 |
| AVAILABLE | 1 |

## 3. 중단된 시험 8,047건의 사유 분류

한 시험에 사유가 여러 개일 수 있어 합이 100%를 넘을 수 있다.

| stop_reason_category | stopped_trials | share |
| --- | --- | --- |
| Insufficient_Enrollment | 2,685 | 33.4% |
| Business_Administrative | 1,676 | 20.8% |
| (사유 없음) | 1,123 | 14.0% |
| Negative | 681 | 8.5% |
| Study_Design | 433 | 5.4% |
| Logistics_Resources | 369 | 4.6% |
| Invalid_Reason | 328 | 4.1% |
| Safety_Sideeffects | 327 | 4.1% |
| Another_Study | 283 | 3.5% |
| Study_Staff_Moved | 237 | 2.9% |
| Covid19 | 150 | 1.9% |
| Uncategorised | 147 | 1.8% |
| Regulatory | 145 | 1.8% |
| No_Context | 76 | 0.9% |

## 4. 임상 단계별 중단 사유

| clinicalStage | stopped | efficacy | safety | efficacy_share | safety_share |
| --- | --- | --- | --- | --- | --- |
| EARLY_PHASE_1 | 134 | 3 | 3 | 2.2% | 2.2% |
| PHASE_1 | 1,124 | 54 | 61 | 4.8% | 5.4% |
| PHASE_1_2 | 837 | 72 | 51 | 8.6% | 6.1% |
| PHASE_2 | 3,359 | 327 | 142 | 9.7% | 4.2% |
| PHASE_2_3 | 239 | 22 | 9 | 9.2% | 3.8% |
| PHASE_3 | 1,323 | 162 | 46 | 12.2% | 3.5% |
| PHASE_4 | 355 | 14 | 6 | 3.9% | 1.7% |
| UNKNOWN | 676 | 27 | 9 | 4.0% | 1.3% |

## 5. documented_failure 쌍 수

| 정의 | 쌍 |
| --- | --- |
| protocol 5절 (모두 중단 + Negative/Safety) | 323 |
| └ 효능만 | 183 |
| └ 안전성만 | 117 |
| └ 둘 다 | 23 |
| 제안: withdrawn 시험 사유는 제외 | 313 |

## 6. 사후 진단: cutoff 이후 같은 쌍으로 새 시험이 시작됐나

**학습·모델 선택에 쓰지 않는다** (protocol 3.4). 실패 근거가 "확실한 negative"인지 판단하는 참고용.

| 그룹 | 쌍 | cutoff 후 새 시험 | 재진입률 | cutoff 후 Phase 2+ 첫 진입 | Phase 2+ 진입률 |
| --- | --- | --- | --- | --- | --- |
| documented_failure (효능) | 183 | 14 | 7.7% | 1 | 0.5% |
| documented_failure (안전성) | 117 | 10 | 8.5% | 1 | 0.9% |
| documented_failure (둘 다) | 23 | 4 | 17.4% | 0 | 0.0% |
| 모두 중단, 다른 사유 | 2,515 | 200 | 8.0% | 45 | 1.8% |
| 중단되지 않은 시험이 하나 이상 있음 | 21,555 | 4,728 | 21.9% | 410 | 1.9% |
