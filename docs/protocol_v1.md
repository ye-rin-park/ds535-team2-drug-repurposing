# Benchmark Protocol v1 — **초안 (DRAFT, 미동결)**

> 2026-11-01 확인: 이 파일은 10/23~26의 이전 초안이다. 실제 데이터는
> [10/27 protocol v1.1 수령본](../artifacts/benchmark_v1/protocol_v1.1_received.md)을 따른다.
> 10/30 회의에서 N0~N3와 지표 구성을 유지하기로 한 내용 및 미결 규칙은
> [11/01 평가 인계 기록](../reports/status/2026-11-01_chanhyeok.md)에 정리했다.
> 아래 예전 날짜·C2 수량을 v1.1 실험에 적용하지 않는다.
> **11/01 평가 규칙 확정:** 결정 9와 평가 예외 처리는 [CH 확정 문서](evaluation_protocol_20261101.md)가 이 초안을 대체한다.
> 이 파일의 나머지 과거 결정·데이터 수치를 일괄 확정한 것은 아니다.

작성: Ye Rin Park · 2026-10-23 · 동결 목표: **2026-10-26** (회의 없이 카카오톡으로 의견 취합, 의견 마감 10/25 23:59)
근거 수치: [`g0_audit_report.md`](g0_audit_report.md), [`g1_options.md`](../artifacts/benchmark_v1/g1_options.md), [`temporal_coverage.md`](../artifacts/benchmark_v1/temporal_coverage.md), [`mapping_coverage.md`](../artifacts/benchmark_v1/mapping_coverage.md)

> 이 문서의 **제안**은 Ye Rin이 감사 수치를 근거로 작성한 것이며 팀 합의 전이다. 진행: 10/25(일) 23:59까지 결정자들이 카카오톡에 의견 → 10/26(월) 오전 Ye Rin이 `결정` 칸을 채워 공유 → 10/26 18:00까지 이의가 없으면 상태를 `동결`로 바꾼다. 이의가 남은 항목은 결정자가 카카오톡으로 결론을 내고, 그래도 안 되면 제안안으로 진행하고 변경 기록에 남긴다.
> 동결 이후의 변경은 맨 아래 변경 기록에 이유·결정자·영향을 남기고, test 결과를 본 뒤의 변경은 탐색 분석으로 표시한다.

## 0. 결정 요약표

| # | 항목 | 제안 | 대안 | 결정자 | 결정 |
| --- | --- | --- | --- | --- | --- |
| 결정 1 | 시간 계약 수준 | **B: retrospective temporal-label** (라벨 시간만 검증, graph는 고정) | C: static pilot | 전원 | |
| 결정 2 | 주 endpoint | **모든 단계 신규 임상 진입** (CT.gov 최초 시험 시작일) | Phase 2+ 진입 (보조 분석으로 병행) | Jihyeon, Ye Rin | |
| 결정 3 | 날짜 | **t_train 2020-12-31 / t_val 2022-12-31 / t_test 2026-09-30** | 2021-12-31 / 2023-12-31 / 2026-09-30 | Ye Rin, Jihyeon, Chanhyeok | |
| 결정 4 | 날짜 없는 쌍 (3,405) | **train known positive로 포함**, 플래그로 구분 | 주 실험에서 제외 (민감도 분석) | Jihyeon, Chanhyeok | |
| 결정 5 | 평가 범위 | **PrimeKG에 있는 약물·질병만 (transductive)**, MONDO 매핑 질병만 | — | 전원 | |
| 결정 6 | 후보 약물집합 | **C2: t_train 이전 임상 근거가 있는 PrimeKG 약물 (≈2,848)** | C1: PrimeKG 약물 전체 7,957 (민감도) | Chanhyeok, Dongbeen | |
| 결정 7 | PrimeKG 직접 약물-질병 관계 | **학습 graph에서 전부 제거** (indication, off-label use, contraindication) | contraindication만 유지 (민감도) | Ye Rin, Seok Hwan | |
| 결정 8 | 실패 근거 사용 | **(b) 진입 endpoint 유지, 실패 근거는 ambiguity 특성으로만 사용** | (a) endpoint를 단계 진척으로 재정의 | Jihyeon, Dongbeen | |
| 결정 9 | 지표 | **질병별 macro Recall@K, NDCG@K (K=10,20,50), 보조 MRR**, filtered ranking | — | Chanhyeok | |
| 결정 10 | seed / 예산 | **seeds {0,1,2}**, encoder 1개, 조건 간 동일 예산 | 자원 부족 시 seed 0만 (예비 결과 표시) | Seok Hwan | |

## 1. 과제 정의

- **질의(query):** 질병 `d` (PrimeKG 질병 노드)
- **출력:** 후보 약물 집합에 대한 점수 순위, Top-K
- **예측 시점:** t_train. 모델은 t_train까지 알려진 정보만 사용한다.
- **정답:** (t_val, t_test] 구간에 **처음으로** 임상 근거가 생긴 (약물, 질병) 쌍 (결정 2 endpoint 기준)
- **범위:** 이미 graph에 있는 약물의 새 적응증 → 약물 재창출. PrimeKG에 없는 신약 후보 물질은 범위 밖이다 (OT 임상 약물 중 PrimeKG 매핑은 27%, 대부분 승인 약물).

**연구 질문 (지시서 1절):** 미관측 쌍을 모두 negative로 취급할 때와, cutoff 이전 근거로 정의한 ambiguity를 반영해 sampling/weighting할 때 순위 성능·안정성·인기도별 결과가 어떻게 달라지는가.

## 2. 데이터와 단위

| 구성 | 출처 | 버전 / 검증 |
| --- | --- | --- |
| Graph | PrimeKG `kg.csv` | Dataverse v2 (2022-05), md5 `aac8191d…` 일치 |
| 라벨 | OT `clinical_indication` + `clinical_report` | Open Targets 26.09 |
| ID 매핑 | OT `drug_molecule` (ChEMBL→DrugBank), OT `disease` (MONDO, UMLS xref) | 26.09 |
| 실패 근거 (보조) | OT `clinical_report` 중단 사유, repoDB v2.1 | repoDB 날짜 없음 |

- **쌍 단위:** PrimeKG (약물 노드, 질병 노드). OT 쌍이 같은 PrimeKG 쌍으로 매핑되면 병합한다 (32,920 → 32,042).
- **노드 키:** PrimeKG `x_index`. 같은 (id, type)의 중복 노드 63쌍(gene/protein 61, anatomy 2)은 병합 여부를 Seok Hwan이 결정한다 (약물·질병은 중복 없음).
- **매핑 규칙:** 정확한 ID 교차참조만 사용한다. 이름·fuzzy 매칭은 쓰지 않는다. 다대다 매핑은 임의로 병합하지 않는다 (`mapping_issues.csv`).

## 3. 시간 계약

### 3.1 날짜 정의

- 쌍의 **최초 근거일** = 연결된 ClinicalTrials.gov 보고서 `trialStartDate`의 최솟값.
- 유효 범위: 1990-01-01 ~ 2026-09-30. 범위 밖이거나 비어 있는 날짜는 무시한다 (보고서 193건 범위 밖, 1,084건 결측).
- **한계:** 시험 시작일은 사건일이며 공개일이 아니다. 공개일(first posted)은 사용하지 않는다. 필요하면 민감도 분석에서 CT.gov API로 보충한다.
- **날짜 없는 쌍:** DailyMed·TTD·ATC 등 label 출처에만 근거가 있는 쌍 (3,405개, 그중 APPROVAL 2,504). 결정 4에 따라 처리하며 test 사건으로는 쓰지 않는다.
- **10/26 평가 담당 검토:** 날짜 없는 쌍을 train known으로 포함하는 것은 cutoff 이전 가용성을 확인한 사실이 아니라 가정이다. `g1_options.py`의 C2 ≈2,848개도 이 가정을 포함한 train 약물 합집합이다. unknown-time 플래그를 보존하고, 후보 eligibility·popularity degree·warm/cold 집계가 이 가정의 영향을 받음을 명시한다. 날짜가 검증되지 않은 행을 날짜 누수 검사에서 pass로 처리하지 않는다. 상세 검토는 [`chanhyeok_evaluation_notes.md`](../reports/chanhyeok_evaluation_notes.md) 참고; 팀 확인 전이다.

### 3.2 분할 (제안 결정 3 기준)

| 구간 | 정의 | PrimeKG 쌍 수 |
| --- | --- | ---: |
| train positive | 최초 근거일 ≤ 2020-12-31, + 날짜 없는 쌍 (결정 4) | 23,792 + 3,405 = 27,197 |
| validation 신규 | 2020-12-31 < 최초 근거일 ≤ 2022-12-31 | 2,030 |
| test 신규 | 2022-12-31 < 최초 근거일 ≤ 2026-09-30 | 2,815 (후보 C2 안: 2,783) |
| test 질병 | test 신규가 1개 이상인 질병 | 838 (train positive 있는 질병 740) |

Phase 2+ endpoint(보조): train 16,358 / val 1,305 / test 1,908.

### 3.3 학습·평가 시점 규칙

- 학습 graph, 학습 positive, 후보집합, 모든 특성(degree, exposure, ambiguity proxy, 정규화 통계)은 **t_train 기준으로 고정**한다.
- 모델·sampler·threshold 선택은 **validation만** 사용한다.
- **Filtered ranking:** 평가 구간 시작 시점에 이미 알려진 positive는 그 질병의 후보 순위에서 제외한다.
  - validation: train positive 제외
  - test: train positive + validation 신규 제외 (test 공개 전에 이 규칙을 고정)
- 최소 구현에서는 validation 이후 재학습(rolling refit)을 하지 않는다. 추가하면 별도 프로토콜 버전으로 관리한다.

### 3.4 미래 정보 차단

- train negative에서 제외하는 것은 **t_train 당시 알려진 positive뿐**이다. 미래 positive를 미리 빼지 않는다.
- sampled negative와 미래 positive의 겹침은 **실험 동결 후 사후 진단**으로만 측정한다.
- OT `association_overall_direct` 점수는 2026-09 snapshot이므로 특성으로 쓰지 않는다. 연도별 `timeseries`에서 t_train 이전 값만 재구성할 수 있으면 별도 검토한다 (14개 파티션 모두 확보).
- **고정 graph 한계:** PrimeKG의 일반 관계(단백질, 표현형 등)에는 날짜가 없다. 이 부분의 미래 정보 혼입은 제거할 수 없으므로 결과를 "retrospective temporal-label evaluation"으로 표기하고 "strict prospective"라고 쓰지 않는다.

## 4. 학습 graph (`graph_train`)

- PrimeKG 전체 관계에서 **약물→질병 직접 관계를 제거**한다 (결정 7).
  - indication 9,388 / off-label use 2,568 / contraindication 30,675 (방향 1개 기준)
  - 이유: 날짜를 알 수 없고 라벨과 겹친다. OT 임상 쌍과 일치하는 것이 indication 2,225, off-label 435, contraindication 656개다. test 신규 쌍 중 약 150개(OT 쌍 기준 147)가 graph에 이미 직접 관계로 있었다.
- train positive는 graph의 edge가 아니라 **별도 라벨 파일**로 제공한다. graph에 넣을지는 모델 담당(Seok Hwan)이 학습 중 masking 방식과 함께 정한다.
- 민감도 분석: contraindication만 유지한 graph.

## 5. 라벨 상태 (지시서 6.1)

| 상태 | 이 프로토콜에서의 정의 |
| --- | --- |
| `positive` | 결정 2 endpoint 근거가 관측된 쌍. 구간은 최초 근거일로 배정 |
| `unlabeled` | t_train까지 OT 임상 근거가 없는 (후보 약물, 평가 질병) 쌍. **true negative로 단정하지 않는다** |
| `ambiguous_proxy` | unlabeled 중 t_train 이전 특성이 모호성을 시사하는 부분집합 (정의는 6절 N2) |
| `documented_failure` | t_train 이전 CT.gov 시험이 모두 중단되었고, 중단 사유에 `Negative` 또는 `Safety_Sideeffects`가 있는 쌍. repoDB 실패 상태는 보조 근거 |
| `unknown_time_or_mapping` | 날짜 없음(결정 4에서 제외를 택할 경우) 또는 매핑 실패 |

**결정 8 제안 (b):** 진입 endpoint에서는 시험이 실패한 쌍도 이미 임상에 진입했으므로 `positive`다. 그래서 `documented_failure`를 negative 라벨로 바꾸지 않는다. 대신 다음 용도로만 쓴다.
- 약물·질병 수준 ambiguity 특성 (예: 약물의 다른 적응증 실패 이력)
- 보조 분석 (Phase 2+ endpoint, 실패 사례 검토)

참고 수치 (t_train 2020): 중단 시험이 있는 쌍 7,026, 효능 부족 사유 919, 안전성 사유 512, 모든 시험이 중단된 쌍 2,781.

대안 (a): endpoint를 "단계 진척(예: Phase 2 → 3 이상)"으로 정의하면 실패를 negative 쪽 근거로 쓸 수 있다. 다만 사건 수가 줄고 단계 전환 날짜 정의가 추가로 필요하다.

## 6. 학습 negative 조건 (N0/N1/N2)

| 조건 | 정의 (초안) | 담당 |
| --- | --- | --- |
| N0 | 각 train positive (d, r)마다 후보집합 C2에서 unlabeled 약물을 균등 추출 | Dongbeen, Seok Hwan |
| N1 | N0와 같은 수를 추출하되, t_train 기준 약물 degree(train positive 수) bin 분포를 positive 약물과 맞춤 | Dongbeen |
| N2 | unlabeled 중 `ambiguous_proxy`의 negative weight를 낮추거나 추출 확률을 낮춤 | Dongbeen, Jihyeon |

- 세 조건 모두 encoder, train positive, 후보집합, negative 수, seed 집합, 학습 예산이 같다.
- N2에서 유효 negative 수나 loss 규모가 줄어들면, 같은 규모의 N0 대조군을 함께 실행한다.
- **N2 proxy 후보 (실제 확보한 필드만 사용, 하나를 먼저 선택):**
  1. **target 공유:** 약물 r의 target이 질병 d의 train positive 약물들의 target과 겹침 (PrimeKG `drug_protein`, 마스킹된 graph 기준)
  2. **graph 근접성:** `graph_train`에서 r과 d 사이 짧은 경로 존재 (예: drug–protein–disease)
  3. **임상 이력:** 약물 r이 t_train 이전 다른 적응증에서 시험 중이거나 실패 이력이 있음
- 인기도 주의: test 약물의 train degree 중앙값은 25 (전체 3), test 쌍의 54%가 상위 10% 약물이다. proxy가 degree와 얼마나 얽히는지 함께 보고한다.

## 7. 평가

- **후보:** 질병별 후보 = C2 약물에서 filtered positive를 제외한 집합 (결정 6). 모든 모델·조건에 같은 candidate ID를 사용한다.
- **평가 질병:** 해당 구간 신규 positive가 1개 이상인 질병. positive가 0인 질병은 macro 평균에서 제외하고 그 수를 보고한다.
- **지표:** 질병별 Recall@K, NDCG@K (binary relevance, K = 10, 20, 50), MRR. 질병 macro 평균.
- **결과 분할 보고:** warm(train positive 있음) / cold 질병, 약물 인기도 구간별 성능과 표본 수.
- **동점·후보 수 < K 처리 (10/26 구현 제안, 팀 확인 전):** score 내림차순, 문자열로 정규화한 drug_id 사전순 오름차순으로 동점을 처리한다. 후보 수가 K보다 적으면 effective K=min(K, 필터 후 후보 수)를 쓴다. 정수 ID도 문자열 사전순이므로 `"10" < "2"`다. 질병별 동점 후보 수도 보고한다.
- **분모·coverage (10/26 구현 제안, 팀 확인 전):** Recall 분모는 해당 질병의 후보 안 positive 수. NDCG의 ideal 길이는 min(K, 후보 안 positive 수, 필터 후 후보 수). MRR은 K에서 자르지 않는다. 후보 안 positive가 없는 질병은 macro에서 제외하되, 구간 positive 0개와 전부 후보 밖인 경우를 분리 보고한다. 전체 구간 positive 대비 후보 안 positive coverage 및 전체 구간 positive 질병 대비 평가 질병 coverage를 함께 제시한다. 손계산 검증과 CLI는 [`evaluation/README.md`](../evaluation/README.md), [`tests/test_evaluation.py`](../tests/test_evaluation.py) 참고.
- **기준선:** popularity (train degree), 무작위, graph baseline 1개 이상.
- 지표는 unlabeled를 negative로 계산한 것이므로 **불완전 라벨 기준 성능**임을 명시한다.

## 8. 누수 검사 (benchmark v1 인계 조건)

- [ ] `graph_train`에 약물→질병 직접 관계가 0개
- [ ] train 라벨·특성의 날짜 ≤ t_train (날짜 없는 쌍은 플래그로 별도 집계)
- [ ] 같은 PrimeKG 쌍이 두 구간에 동시에 있지 않음
- [ ] degree·exposure·proxy가 validation/test 라벨을 읽지 않고 계산됨
- [ ] sampled negative 생성에 미래 positive 제외가 쓰이지 않음
- [ ] 같은 config·seed로 split과 sample ID가 재현됨
- 검사 결과는 `leakage_checks.json`에 pass / fail / skipped와 이유로 기록한다. 검증하지 못한 시간 관계를 pass로 표시하지 않는다.

## 9. 민감도·보조 분석 (주 결과와 분리)

1. endpoint Phase 2+
2. cutoff 2021-12-31 / 2023-12-31
3. 날짜 없는 쌍 제외
4. 후보 C1 (PrimeKG 약물 전체)
5. contraindication 유지 graph
6. 사후 진단: sampled negative와 미래 positive의 겹침 (실험 동결 후, 학습 설정에 반영하지 않음)

## 10. Fallback

- N2 구현 실패 시 (실험 연결 확인, 10/29): 가장 단순한 proxy 하나로 축소. 그래도 실패하면 N0/N1 비교와 실패 원인을 보고하고, N2 미완료로 표시한다.
- 자원 부족 시: encoder 1개, seed 0만. 결과는 예비로 표시한다.
- 시간 계약을 B로 유지할 수 없으면: C(static pilot)로 낮추고 temporal 주장을 하지 않는다.

## 변경 기록

| 날짜 | 버전 | 변경 | 결정자 | 영향 |
| --- | --- | --- | --- | --- |
| 2026-10-23 | v1-draft | 초안 작성 | Ye Rin | — |
| 2026-10-26 | v1-draft | evaluator 구현 제안: 동점, 작은 후보집합, 후보 안 positive 분모 및 coverage 명시 | Chanhyeok 담당 작업으로 제안; 팀 확인 전 | synthetic fixture 검증만 수행. 결정 요약표·protocol 동결 상태는 변경하지 않음 |
| 2026-10-26 | v1-draft | 날짜 없는 근거의 train 편입 및 C2 집계가 시간 가정을 포함함을 명시 | Chanhyeok 담당 검토; 결정 4/6 담당자 확인 전 | 코드의 train-only 접근과 실제 pre-cutoff 가용성 검증을 구분. 수치·결정·분할 변경 없음 |
