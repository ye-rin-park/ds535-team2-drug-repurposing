# Benchmark Protocol v1.1

작성: Ye Rin Park · 2026-10-27 · 상태: **v1.1-rc (동결 후보)** — v1.0-rc에서 t_train만 2021-06-30으로 변경 (PrimeKG 수집일에 맞춤). 미결 항목(결정 6·7·9·10)은 제안안을 적용한 상태로 데이터를 생성했다
이전 초안: `261022/docs/protocol_v1.md` (2026-10-23) · 데이터 패키지: [`../Benchmark_v1.1/README.md`](../Benchmark_v1.1/README.md) · 이전 버전: `protocol_v1.md` + `Benchmark_v1` (t_train 2020-12-31, 민감도 분석으로 보존)
근거 수치: `261022/docs/g0_audit_report.md`, `261022/artifacts/benchmark_v1/{g1_options,temporal_coverage,mapping_coverage}.md`, `../Benchmark_v1.1/stats.json`, Chandak et al. 2023 (PrimeKG, Sci Data 10:67) Methods

> 동결 규칙 (초안에서 유지): 이의가 남은 항목은 결정자가 카카오톡으로 결론을 낸다. 그래도 결론이 나지 않으면 제안안으로 진행하고 변경 기록에 남긴다.
> 동결 이후의 변경은 변경 기록에 이유·결정자·영향을 남긴다. **test 결과를 본 뒤의 변경은 탐색 분석으로 표시한다.**

## 0. 결정 요약표

| # | 항목 | 결정 (적용값) | 팀 의견 | 상태 |
| --- | --- | --- | --- | --- |
| 결정 1 | 시간 계약 수준 | **B: retrospective temporal-label** (라벨만 시간 분할, PrimeKG 고정) | SH: PrimeKG-Plus로 graph cutoff가 가능한지 검토 요청, 불가능하면 B에 동의 | 합의 (조건 검토 결과는 §9.2) |
| 결정 2 | 주 endpoint | **모든 단계 신규 임상 진입** (CT.gov 최초 시험 시작일) | JH 동의 | 합의 |
| 결정 3 | 날짜 | **t_train 2021-06-30 / t_val 2022-12-31 / t_test 2026-09-30** | JH: 2020-12 안에 동의. v1.1에서 t_train만 변경 (§3.2 근거) | t_train 변경은 팀 확인 필요. t_val·t_test는 합의값 유지 |
| 결정 4 | 날짜 없는 쌍 (3,405) | **train known positive로 포함 + `undated` 플래그**. 제외안은 민감도 분석 | JH 동의, 제외 민감도 분석 요청 | 합의 |
| 결정 5 | 평가 범위 | **PrimeKG에 있는 약물·질병만 (transductive)** | SH 동의 | 합의 |
| 결정 6 | 후보 약물집합 | **C2: t_train 이전 임상 근거가 있는 PrimeKG 약물 (2,852)**. C1(7,957)은 민감도 분석 | CH·DB 답변 없음 | 제안안 적용. 데이터에는 `in_C1`/`in_C2`를 모두 넣어 결론이 바뀌어도 재생성할 필요 없음 |
| 결정 7 | PrimeKG 직접 약물-질병 관계 | **학습 graph에서 3종 모두 제거** (양방향). contraindication 유지안은 민감도 분석 | SH: 일단 동의, 결과를 보고 최종 선택하고 싶음 | 제안안 적용. **primary는 지금 고정한다.** 바꿔야 하면 validation 결과만으로 정하고, test 결과를 본 뒤 바꾸면 탐색 분석으로 표시한다 |
| 결정 8 | 실패 근거 사용 | **(b) 진입 endpoint 유지, 실패 근거는 ambiguity 특성으로만** | JH 동의 (중단 사유 중 효능·안전성은 약 20%) | 합의 |
| 결정 9 | 지표 | **질병별 macro Recall@K, NDCG@K (K=10,20,50), 보조 MRR**, filtered ranking | CH: edge-case 규칙 답변 대기 | 지표는 확정. edge-case는 §7.1의 잠정 규칙을 적용하고 CH가 확정 |
| 결정 10 | seed / 예산 | **seeds {0,1,2} × N0/N1/N2/N3 × encoder 1개 = 12회**, 조건 간 같은 예산 | SH: 원래 5회 생각, 학습시간에 따라 조정 | 제안안 적용. 학습시간 측정 뒤(10/29) seed 수를 늘릴 수 있음. 모든 조건에 같은 seed 수 적용 |

## 1. 과제 정의

- **질의(query):** 질병 `d` (PrimeKG 질병 노드)
- **출력:** 후보 약물 집합에 대한 점수 순위, Top-K
- **예측 시점:** t_train. 모델은 t_train까지 알려진 정보만 사용한다.
- **정답:** (t_val, t_test] 구간에 **처음으로** 임상 근거가 생긴 (약물, 질병) 쌍 (결정 2 endpoint 기준)
- **범위:** 이미 graph에 있는 약물의 새 적응증 → 약물 재창출. PrimeKG에 없는 신약 후보 물질은 범위 밖이다.

**연구 질문:** 미관측 쌍을 모두 negative로 취급할 때(N0)와 비교해, popularity 통제(N1), cutoff 이전 근거로 정의한 ambiguity 반영(N2), 둘을 함께 적용(N3)할 때 순위 성능·안정성·인기도별 결과가 어떻게 달라지는가. 2×2 설계이므로 두 요인의 주효과와 상호작용을 분리해 볼 수 있다.

## 2. 데이터와 단위

| 구성 | 출처 | 버전 / 검증 |
| --- | --- | --- |
| Graph | PrimeKG `kg.csv` | 논문 원본 release (Dataverse, 2022 공개). **소스 수집 2021-03-28 ~ 2021-06-29**. 노드 129,375 / 관계 4,050,249로 논문과 일치하며 2023년 OMIM 추가분은 없음. md5 일치 |
| 라벨 | OT `clinical_indication` + `clinical_report` | Open Targets 26.09 |
| ID 매핑 | OT `drug_molecule` (ChEMBL→DrugBank), OT `disease` (MONDO, UMLS xref) | 26.09 |
| 실패 근거 (보조) | OT `clinical_report` 중단 사유, repoDB v2.1 | repoDB 날짜 없음 |

- **쌍 단위:** PrimeKG (약물 노드, 질병 노드). OT 쌍이 같은 PrimeKG 쌍으로 매핑되면 병합한다 (32,920 → 32,042).
- **노드 키:** PrimeKG `x_index`. 같은 (id, type)의 중복 유전자 노드 63쌍은 병합하지 않은 채 제공한다. 병합 여부는 Seok Hwan이 정한다 (약물·질병은 중복 없음).
- **매핑 규칙:** 정확한 ID 교차참조만 쓴다. 이름·fuzzy 매칭은 쓰지 않는다.

## 3. 시간 계약

### 3.0 시간 계약 수준 (A / B / C)

프로젝트 내부 명칭이며 공식 벤치마크 등급이 아니다. 정의 출처: `261022/docs/01_Ye_Rin_Claude_Code_Execution_Brief_KO.md` §5.3.

| 수준 | 조건 | 정답 라벨 | 입력 graph·특성 | 주장할 수 있는 결과 |
| --- | --- | --- | --- | --- |
| **A: 역사적 재구성** | graph·특성·라벨 모두 시점이 검증됨 | 시간 분할 | t_train에 알려진 관계만 | 과거 지식 기반 미래 예측 (strict prospective에 가까움) |
| **B: retrospective temporal-label** ← **현재** | 라벨 날짜만 검증 가능 | 시간 분할 | 날짜 없는 고정 graph. **v1.1: snapshot(2021-06-29) ≤ t_train** | temporal-label prediction. graph 시점은 버전 단위로 t_train 이전임을 밝힘 |
| **C: static pilot** | 라벨 날짜도 부족 | 시간 분할 없음 | 고정 graph | static negative-ambiguity 비교만. temporal 성능 주장은 하지 않음 |

- **B인 이유:** PrimeKG 관계에는 edge별 날짜가 없고, 라벨 날짜는 시험 시작일(공개일 아님)이다.
- **v1.1에서 개선된 점:** PrimeKG 소스는 2021-03-28 ~ 2021-06-29에 수집되었다 (논문: "PrimeKG contains information up to 1 June 2021"). t_train = 2021-06-30이므로 **graph 전체가 t_train 이전 snapshot**이다. v1(t_train 2020-12-31)에서는 graph가 t_train보다 6개월 늦었다. 그래도 edge 단위 검증은 아니고 라벨 날짜 한계가 남으므로 A로 올리지 않고 B로 표기한다.
- B라고 해서 평가가 잘못된 것은 아니다. 논문·보고서에서 "strict prospective"나 "누수 없음"이라고 쓰지 않는다는 뜻이다.
- **A 쪽으로 더 가려면 (future work):** 라벨에 CT.gov 최초 공개일(first posted)을 보충하면 라벨 날짜 한계를 줄일 수 있다.
- B를 유지할 수 없으면 C로 낮춘다 (§10).

### 3.1 날짜 정의

- 쌍의 **최초 근거일** = 연결된 ClinicalTrials.gov 보고서 `trialStartDate`의 최솟값.
- 유효 범위: 1990-01-01 ~ 2026-09-30. 범위 밖이거나 비어 있는 날짜는 무시한다.
- **한계:** 시험 시작일은 사건일이며 공개일이 아니다.
- **날짜 없는 쌍:** label 출처에만 근거가 있는 쌍 (3,405개, APPROVAL 2,504). test 사건으로는 쓰지 않는다.
  - 미래 정보 위험 추정: 약물의 가장 이른 CT.gov 시험이 t_train 이후인 쌍은 40개(1.2%), 약물에 날짜 있는 시험이 없어 판단할 수 없는 쌍은 1,054개다 (`Benchmark_v1.1/README.md` §5).
  - 민감도 분석에서 train에서 빼더라도 **negative pool로 옮기지 않는다.**

### 3.2 분할 (Benchmark v1.1 실제 값)

| 구간 | 정의 | PrimeKG 쌍 수 | (v1) |
| --- | --- | ---: | ---: |
| train positive | 최초 근거일 ≤ 2021-06-30, + 날짜 없는 쌍 | 24,393 + 3,405 = 27,798 | 27,197 |
| validation 신규 | 2021-06-30 < 최초 근거일 ≤ 2022-12-31 | 1,429 (질의 질병 561) | 2,030 (672) |
| test 신규 | 2022-12-31 < 최초 근거일 ≤ 2026-09-30 | 2,815 (C2로 맞힐 수 있는 쌍 2,789) | 2,815 (2,783) |
| test 질병 | test 신규가 1개 이상인 질병 | 838 (train positive 있는 질병 741) | 838 (740) |
| **합계** | 날짜 없는 쌍 포함 unique 쌍 | **32,042** | 같음 |

Phase 2+ endpoint(보조): train 16,759 / val 904 / test 1,908.

**날짜 근거:**

| 날짜 | 근거 |
| --- | --- |
| t_train 2021-06-30 | PrimeKG 마지막 소스 수집일(2021-06-29, Disease Ontology) 이후. graph snapshot ≤ t_train. COVID 급증 구간(2020-01 ~ 2021-06, COVID 질병 신규 180쌍)도 train에 들어가 val이 치우치지 않음 |
| t_val 2022-12-31 | 결정 3 합의값 유지. val(18개월, 1,429쌍, 561개 질병)은 모델·sampler 선택에 충분하고 test 집합을 그대로 보존. 결과를 보기 전에 수치만으로 정함. 외부 사건에 근거한 날짜는 아님 |
| t_test 2026-09-30 | OT 26.09 release일. 최근 분기는 덜 집계됨 (2026Q3 84건, 평소 분기 약 190건) → §9.1 test 종료일 민감도 분석 |

### 3.3 학습·평가 시점 규칙

- 학습 graph, 학습 positive, 후보집합, 모든 특성(degree, ambiguity proxy, 정규화 통계)은 **t_train 기준으로 고정**한다.
- 모델·sampler·threshold 선택은 **validation만** 쓴다.
- **Filtered ranking:** 평가 구간이 시작될 때 이미 알려진 positive는 그 질병의 후보 순위에서 뺀다.
  - validation: train positive 제외 (날짜 없는 쌍 포함)
  - test: train positive + validation 신규 제외
- validation 이후 재학습(rolling refit)은 하지 않는다. 추가하면 별도 프로토콜 버전으로 관리한다.

### 3.4 미래 정보 차단과 남은 한계

- train negative에서 빼는 것은 **t_train 당시 알려진 positive뿐**이다. 미래 positive를 미리 빼지 않는다.
- sampled negative와 미래 positive의 겹침은 **실험 동결 후 사후 진단**으로만 측정한다.
- OT `association_overall_direct` 점수(2026-09 snapshot)는 특성으로 쓰지 않는다. 연도별 `timeseries`에서 t_train 이전 값만 다시 만들 수 있으면 ambiguity proxy(N2/N3)의 time-clean 버전으로 검토한다 (§6).
- **고정 graph:** PrimeKG 관계와 ambiguity proxy(N2/N3)에 쓰는 drug–target·disease–gene 관계에는 edge별 날짜가 없다. v1.1에서는 snapshot 전체가 t_train 이전(2021-06-29)이므로 미래 정보 혼입은 버전 단위로 차단된다. 그래도 결과는 "retrospective temporal-label evaluation"으로 표기하고 "strict prospective"라고 쓰지 않는다.

## 4. 학습 graph (`graph_train`)

- PrimeKG 전체 관계에서 **약물–질병 직접 관계 3종을 양방향 모두 제거**한다 (결정 7).
  - PrimeKG에서 약물–질병 관계는 이 3종뿐이다. 모든 관계는 양방향 2행으로 저장되어 있다.
  - 제거: indication 18,776 / off-label use 5,136 / contraindication 61,350 (양방향 행 기준. 방향 1개 기준으로는 9,388 / 2,568 / 30,675)
  - 결과: 8,100,498 → 8,015,236 edge. drug–disease edge 0개 (검사 통과)
  - 이유: 날짜를 알 수 없고 라벨과 겹친다. test 신규 쌍 중 **127개(4.5%, PrimeKG 쌍 기준)**가 원본 graph에 직접 관계로 있었다. 초안의 "약 150 / OT 147"은 OT 쌍 기준이었다.
- train positive는 graph edge가 아니라 **별도 라벨 파일**로 제공한다. 학습 중 graph에 넣을지는 Seok Hwan이 masking 방식과 함께 정한다.
- 민감도 분석: contraindication만 되살린 graph (`graph_train` + `graph_masked_edges`의 contraindication).

## 5. 라벨 상태

| 상태 | 정의 |
| --- | --- |
| `positive` | 결정 2 endpoint 근거가 관측된 쌍. 구간은 최초 근거일로 배정 |
| `unlabeled` | t_train까지 OT 임상 근거가 없는 (후보 약물, 질병) 쌍. **true negative로 단정하지 않는다** |
| `ambiguous_proxy` | unlabeled 중 t_train 이전 특성이 모호성을 시사하는 부분집합 (§6 N2/N3) |
| `documented_failure` | t_train 이전 CT.gov 시험이 모두 중단된 쌍 (`all_stopped_pre`, train 2,838쌍). 결정 8에 따라 **negative 라벨로 바꾸지 않는다** |
| `undated` | 날짜 없는 쌍 (train에 포함, 플래그) |

N0~N3이 추출한 쌍은 "학습 중 negative로 취급한 unlabeled 쌍"이다. 임상 실패가 확인된 negative라고 부르지 않는다.

## 6. 학습 negative 조건 (2×2: popularity 통제 × ambiguity 통제)

공통: encoder, train positive, 후보집합(C2), **negative 수**, seed 집합, 학습 예산, evaluator가 모두 같다. Unlabeled pool(질병 d) = C2 약물 − d의 train positive.

| 조건 | Popularity 통제 | Ambiguity 통제 | 정의 | 담당 |
| --- | :---: | :---: | --- | --- |
| N0 Random | X | X | 각 train positive (d, r)마다 d의 unlabeled pool에서 균등 추출 | Dongbeen, Seok Hwan (R-GCN 기본 동작 확인 완료, SH) |
| N1 Popularity | O | X | N0와 같은 수. popularity = 약물의 train unique indication 수 (`drugs.train_degree`). quantile bin으로 나누고, negative 약물의 bin 분포를 train positive 약물의 분포에 맞춘다. degree 0 bin은 C1을 쓸 때만 따로 둔다 | Dongbeen |
| N2 Ambiguity | X | O | N0의 균등 추출에서 ambiguity가 높은 쌍의 추출 확률을 낮춘다 (soft downweighting). popularity는 통제하지 않는다 | Dongbeen, Jihyeon |
| N3 Popularity + Ambiguity | O | O | N1의 popularity bin 분포를 그대로 유지하고, **같은 bin 안에서** ambiguity downweighting을 적용한다 | Dongbeen, Jihyeon |

- **비교 해석:** N1 vs N0 = popularity 통제 효과, N2 vs N0 = ambiguity 통제 효과(popularity와 섞일 수 있음), **N3 vs N1 = popularity를 통제한 상태에서 ambiguity의 효과**(핵심 비교), N3 vs N2 = ambiguity를 통제한 상태에서 popularity의 효과. 상호작용 = (N3 − N1) − (N2 − N0).
- N2와 N3은 같은 proxy, 같은 정규화식, 같은 downweight 강도를 쓴다. 두 조건의 차이는 popularity bin 매칭 하나뿐이어야 한다.

- **Ambiguity primary proxy (N2/N3):** 정규화한 target–disease gene overlap = |drug targets(r) ∩ disease genes(d)| 정규화 (`drug_targets`, `disease_genes`). 정규화식과 downweight 강도는 validation으로만 정하고, 정한 뒤 고정한다.
- **예비 검증 (reported_by_team, JH):** overlap > 0 비율은 실제 indication 15.2%, random 쌍 2.1%.
- **착수 전 QC (필수):**
  1. ambiguity 통제가 실제로 바꾸는 negative 비율. random 쌍의 약 2%만 overlap > 0이면 N0 vs N2, N1 vs N3의 차이가 seed 사이 편차보다 작을 수 있다.
  2. **popularity bin별** overlap > 0 비율. 고인기 약물에 몰려 있으면 N2(popularity 미통제)의 효과는 popularity 효과와 섞인다. 이를 분리하는 것이 N3의 역할이다.
  3. 15.2%를 계산할 때 쓴 indication 집합 (train positive인지, PrimeKG indication edge인지).
- N2/N3에서 실제로 쓰이는 negative 수나 loss 규모가 줄면, 같은 규모의 N0 대조군을 함께 실행한다.
- 보조 proxy 후보: graph 근접성, t_train 이전 임상·실패 이력 (`pairs`의 `*_pre` 열).
- 인기도 주의: test 약물의 train degree 중앙값은 27이고, train positive가 있는 약물 전체의 중앙값은 3이다. test 쌍의 54%가 상위 10% 약물이다.

## 7. 평가

- **후보:** 질병별 후보 = C2 약물에서 filtered positive를 뺀 집합. 모든 모델·조건이 같은 candidate ID를 쓴다.
- **평가 질병:** 해당 구간 신규 positive가 1개 이상인 질병 (`diseases.val_query` / `test_query`).
- **지표:** 질병별 Recall@K, NDCG@K (binary relevance, K = 10, 20, 50), MRR. 질병 macro 평균.
- **결과 분할 보고:** warm(train positive 있음) / cold 질병, 약물 인기도 구간별 성능과 표본 수.
- **기준선:** popularity (train degree), 무작위, graph baseline 1개 이상.
- 지표는 unlabeled를 negative로 놓고 계산한 것이므로 **불완전 라벨 기준 성능**임을 밝힌다.

### 7.1 Edge-case 규칙 (잠정, Chanhyeok 확정 필요)

| 경우 | 잠정 규칙 |
| --- | --- |
| 점수 동점 | `drug_index` 오름차순으로 순서를 정한다 (결정적, 재현 가능) |
| 구간 positive가 0인 질병 | macro 평균에서 빼고, 그 수를 보고한다 |
| 후보 수 < K | 있는 후보만으로 계산한다. Recall@K = hit / \|positive\| |
| C2 밖 약물이 정답인 test 쌍 (26개) | positive 수(분모)에는 넣는다. 맞힐 수 없는 쌍이 있다는 점과 그 수를 보고한다 |

## 8. 누수 검사 (Benchmark v1.1 결과)

결과 파일: `../Benchmark_v1.1/leakage_checks.json`

- [x] `graph_train`에 약물–질병 직접 관계가 0개
- [x] train 라벨의 날짜 ≤ t_train (날짜 없는 쌍 3,405는 플래그로 따로 집계)
- [x] 같은 PrimeKG 쌍이 두 구간에 동시에 있지 않음
- [x] degree·특성을 validation/test 라벨 없이 계산
- [ ] sampled negative 생성에 미래 positive 제외를 쓰지 않음 — sampler 구현 뒤 검사 (Dongbeen)
- [x] 같은 코드로 다시 빌드하면 출력 sha256이 같음
- [x] graph 시점 ≤ t_train — **버전 단위** (소스 수집 2021-03-28 ~ 06-29). edge 단위 검증이 아님을 결과 파일에 함께 기록했다

## 9. 민감도·보조 분석 (주 결과와 분리)

### 9.1 민감도 분석

1. endpoint Phase 2+ (`split_ph2p`)
2. 이전 cutoff: t_train 2020-12-31 (= Benchmark v1)
2a. 더 긴 val: t_val 2023-12-31 (test 1,960쌍 / 704개 질병)
2b. test 종료일 단축: t_test 2026-06-30 (덜 집계된 최근 분기 제외)
3. 날짜 없는 쌍 제외 (negative pool로는 옮기지 않음)
4. 후보 C1 (PrimeKG 약물 전체)
5. contraindication 유지 graph
6. 사후 진단: sampled negative와 미래 positive의 겹침 (실험 동결 후, 학습 설정에 반영하지 않음)

### 9.2 PrimeKG-Plus와 방법 B (결정 1 조건 검토)

- **PrimeKG-Plus**(2026-07 preprint)는 소스를 2025-12 release로 갱신하고 OpenTargets·RepurposeDrugs·nSIDES와 문헌 추출 관계를 추가한 확장판이다. abstract 기준으로 edge별 날짜는 확인되지 않는다. 날짜가 없다면 현재 graph보다 **나중 시점**이므로 graph cutoff 용도로는 쓸 수 없다. 따라서 결정 1은 B로 유지한다.
- **방법 B (미래 KG 관계 예측)는 future work로 둔다.** 새 edge가 새로운 발견인지, 새로 추가된 소스 때문에 생긴 것인지 구분할 수 없다. 또 신규 약물–질병 edge는 OT 임상 쌍과 겹치기 쉽다.
- **PrimeKG-Plus를 확보하면 사후 진단에만 쓴다.** N0~N3이 추출한 negative 중 PrimeKG-Plus에서 약물–질병 edge로 새로 나타나는 비율을 잰다 (9.1-6을 보강하는 독립 근거). 학습에는 쓰지 않는다.
- v1.1은 PrimeKG 원본 자체가 2021-06 snapshot이라는 점을 이용해 graph 시점을 t_train에 맞췄다. PrimeKG-Plus의 새 노드·관계는 학습 graph에 추가하지 않는다 (미래 정보 유입, 학습되지 않은 entity embedding 문제).

## 10. Fallback

- ambiguity 통제(N2/N3) 구현 실패 시 (실험 연결 확인, 10/29): 가장 단순한 proxy 하나로 줄인다. 그래도 안 되면 N0/N1 비교와 실패 원인을 보고하고, N2/N3 미완료로 표시한다. 시간이 부족하면 N3을 N2보다 먼저 실행한다 (핵심 비교 N3 vs N1).
- 자원 부족 시: encoder 1개, seed 0만. 결과는 예비로 표시한다.
- 시간 계약 B를 유지할 수 없으면 C(static pilot)로 낮추고 temporal 주장을 하지 않는다.

## 변경 기록

| 날짜 | 버전 | 변경 | 결정자 | 영향 |
| --- | --- | --- | --- | --- |
| 2026-10-23 | v1-draft | 초안 작성 | Ye Rin | — |
| 2026-10-27 | v1.0-rc | 팀 의견 반영 (결정 1·2·4·5·8 합의). 결정 6·7·10은 제안안 적용, 결정 9 edge-case는 잠정 규칙. N1/N2 정의를 Dongbeen 안으로 구체화. PrimeKG-Plus는 사후 진단 용도로 한정 | Ye Rin (팀 의견 취합) | Benchmark v1 생성 |
| 2026-10-27 | v1.0-rc | test 직접 edge 노출을 PrimeKG 쌍 기준 127개로 정정 (초안의 147은 OT 쌍 기준). 마스킹 수치를 양방향 행 기준으로 병기 | Ye Rin | 수치 정정만, 설계 변경 없음 |
| 2026-10-27 | v1.0-rc | negative 조건을 2×2 설계(N0 Random / N1 Popularity / N2 Ambiguity / N3 Popularity+Ambiguity)로 변경. 기존 N2(N1 + ambiguity)는 N3이 되고, N2는 popularity를 통제하지 않는 ambiguity 단독 조건이 됨. 실행 수 9 → 12회 | Ye Rin | sampler 4종, 학습 실행 12회 |
| 2026-10-27 | v1.0-rc | §3.0 추가: 시간 계약 수준 A/B/C 정의와 현재 B인 이유 (공유 패키지만으로 의미를 알 수 있도록) | Ye Rin | 문서만 변경, 데이터 변경 없음 |
| 2026-10-27 | v1.1-rc | **t_train 2020-12-31 → 2021-06-30.** 근거: PrimeKG 소스 수집 종료 2021-06-29 (Chandak et al. 2023 Methods) → graph snapshot ≤ t_train. t_val·t_test 유지, test 집합 동일. 민감도 분석에 이전 cutoff(v1), t_val 2023-12, t_test 2026-06 추가 | Ye Rin (팀 확인 필요) | Benchmark v1.1 생성. train +601, val −601 |
