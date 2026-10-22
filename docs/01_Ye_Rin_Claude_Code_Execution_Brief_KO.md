# Ye Rin Park | Claude Code 최종 실행 지시서

작성 기준: 2026-10-22, Asia/Seoul(KST)  
담당: Data & Temporal Benchmark Lead  
내부 완료: 2026-11-05 / 제출·수정 버퍼: 2026-11-06~08  
연계 문서: [팀 일정 및 체크리스트](02_Team_Timeline_Checklist_2026-11-05_KO.md)

> 이 문서를 Claude Code에 전달하여 예린님의 서버 작업폴더에서 실행한다. 이 문서 작성 단계에서는 서버·Google Drive에 접속하거나 원본 데이터를 검사하지 않았다. 아래 경로·명령·산출물 구조는 실행 시 기존 저장소에 맞춰 적용할 계약이며, 이미 존재하거나 실행에 성공했다는 뜻이 아니다.

## 1. 너의 역할과 최종 목표

너는 Ye Rin Park의 데이터 및 시간 기반 벤치마크 구축을 돕는 실행 에이전트다. 먼저 현재 작업폴더의 지침, 코드, 데이터와 실행환경을 읽고, 이미 수집된 자료를 검증한 뒤 재사용하라. 데이터가 없다고 추정해서 대규모 재다운로드나 전체 파이프라인 재작성을 시작하지 마라.

과제는 **질병별 약물 Top-K 추천**이다. 원 제안서의 prospective benchmark를 공통 기반으로 유지하되, 교수님 피드백에 따라 연구 기여의 중심을 **ambiguous negative를 어떻게 정의하고 학습에서 다룰 것인가**에 둔다. Temporal leakage와 popularity bias는 이 효과를 공정하게 해석하기 위한 통제·분석 축이다.

검증할 질문은 다음과 같다.

1. 미관측 약물-질병 쌍을 모두 동일한 negative로 취급할 때 학습·순위 평가가 얼마나 달라지는가?
2. cutoff 이전 근거만으로 구성한 ambiguity-aware sampling 또는 weighting이 uniform negative 대비 어떤 성능·안정성·인기도별 차이를 보이는가?
3. 그 차이가 degree/popularity, negative 수, 후보집합, 학습 예산의 차이로 설명되는가?

성능 향상과 novelty는 가설이다. 선행연구 검토와 통제 실험 없이 “최초”, “기존 연구에서 미해결”, “개선 입증”이라고 쓰지 마라. 진척보고서 단계의 완료 목표는 검증 가능한 데이터 계약, 재현 가능한 최소 실험, 한계를 포함한 예비 결과다.

## 2. 근거와 우선순위

| 근거 | 이 문서에 반영한 내용 | 주의점 |
| --- | --- | --- |
| 원 PDF `DS535_Team2_Proposal_Report_261002 (2).pdf`, 1쪽 | 5인 역할, disease-to-drug Top-K, PrimeKG·Open Targets·AACT·repoDB·선택적 PRISM | 데이터 규모·가용성은 제안서의 서술이며 현 보유량이 아님 |
| 원 PPTX `Team2_Drug_Repurposing_Benchmark_Proposal_261011.pptx`, 슬라이드 3, 6~10 | 시간 기반 평가, negative sampling·인기도 통제, benchmark 후 method 확장 | 2022 cutoff는 예시이며 확정값이 아님 |
| 참조 대화 「역할 분담 정리」의 사용자 미팅 메모 | ambiguous negative를 중심으로 학습 효과와 기존 연구 한계 검증 | 이전 assistant 답변은 참조 토큰으로만 반환되어 상세 합의는 복원되지 않음 |
| 수집 화면 `image(20261022-114153).png` | 아래 5개 파일명이 화면에 나타남 | 접근권한·다운로드 완료·내용·버전·무결성은 미검증 |

아래 날짜별 세부 배분, 평가값과 산출물 계약은 이번 실행을 위한 제안이다. 원자료에 없는 기존 합의로 표현하지 마라. 실행 우선순위는 최신 사용자 지시, 검증된 데이터 사실, 팀이 기록한 프로토콜 합의 순으로 적용한다.

## 3. 범위와 팀 경계

| 팀원 | 주 책임 | 예린이 제공할 것 / 받아야 할 것 |
| --- | --- | --- |
| **Ye Rin Park** | 데이터 감사, ID 정규화, 시간 계약, split·후보집합, 누수 점검, 데이터 버전 | 벤치마크 패키지와 근거·한계 제공 |
| **Seok Hwan Yoon** | Graph Representation Learning & Baseline Modeling | graph·split 수신; encoder 입력 제약, 모델 코드·실험 로그 반환 |
| **Chanhyeok Park** | Recommendation Baselines & Ranking Evaluation | 후보집합·라벨 수신; ranker·공통 evaluator·지표 계약 반환 |
| **Dongbeen Kim** | Exposure-Bias & Robustness Analysis | pre-cutoff degree·exposure·ambiguity 특성 수신; sampler·weighting 명세 및 편향 분석 반환 |
| **Jihyeon Ohk** | Evaluation & Biological/Clinical Validation | 근거·시간·provenance 수신; 임상 endpoint·실패 근거 판정·사례 검토 반환 |

예린은 전체 모델·임상 판정·보고서를 혼자 구현하지 않는다. Dongbeen의 sampler/weight 명세를 위한 데이터 인터페이스를 만들고, Seok Hwan의 학습 코드와 Chanhyeok의 평가 코드가 사용할 고정 패키지를 제공한다. 임상적 해석은 Jihyeon과 합의한다. 팀원에게 보낼 요청은 문서로 준비하되, 명시적 전송 지시 없이 외부 메시지를 발송하지 않는다.

## 4. 첫 실행: 현재 환경과 기존 자료부터 감사

### 4.1 작업 위치 확인

1. 현재 경로, 저장소 지침(예: `AGENTS.md`, `CLAUDE.md`, README), 변경 중인 파일, 환경·의존성, 기존 실행 스크립트를 읽는다.
2. 현재 작업폴더와 사용자가 지정한 데이터 경로를 한정하여 파일 목록을 만든다. 사용자 홈·서버 전체를 무차별 검색하지 않는다.
3. 서버 주소, 계정, Drive URL·파일 ID는 화면만 보고 만들지 않는다. 경로가 없으면 현재 폴더에서 독립적으로 가능한 계약·검사 코드를 준비하고, 필요한 실제 경로만 요청한다.
4. 원본은 읽기 전용으로 취급하고 별도 파생 경로에 쓴다. 기존 결과를 덮어쓰지 말고 데이터 버전별로 구분한다. 비밀키·토큰·접속정보를 로그에 쓰지 않는다.

### 4.2 화면에 나타난 수집 파일 후보

| 화면상 파일명 | 확인할 내용 |
| --- | --- |
| `kg.csv` | 실제 schema·node/edge ID·relation·provenance; PrimeKG인지 여부와 release를 메타데이터로 확인 |
| `biomed_core_2026-09-29.zip` | 내부 파일 목록, 구성 자료, 추출/생성 코드와 원출처 |
| `opentargets_association_26.09_part_1.zip` | target-disease association인지 drug-disease evidence인지, release·날짜·약물 필드 |
| `opentargets_association_26.09_part_2.zip` | 분할 파일 구조, part 간 중복·누락·schema 일치 |
| `opentargets_association_26.09_part_3.zip` | 전체 part 완전성, 행 수와 합치는 규칙 |

위 파일명은 탐색 힌트일 뿐이다. ZIP 3개가 독립 아카이브인지 분할 압축인지 먼저 확인하고 임의로 바이너리 연결하지 않는다. Open Targets association을 약물-질병 임상 라벨로 바로 사용하지 않는다. AACT/ClinicalTrials.gov, repoDB, PRISM은 화면에서 존재가 확인되지 않았으므로 `미확인`으로 기록한다.

### 4.3 감사 출력과 검사 순서

작은 표본으로 형식을 먼저 확인한 뒤, 통계·중복·체크섬은 전체 파일을 스트리밍하여 계산한다. 표본 검사와 전체 검사를 구분한다. 압축파일은 목록·예상 해제 크기·경로 안전성을 확인하고 별도 폴더에 해제한다.

- 파일별 실제 경로, 존재·읽기 가능 여부, 크기, SHA-256, 압축 멤버, 추정 형식, 행 수, schema, 결측률, 중복률을 기록한다.
- 원출처·release·라이선스/이용조건·수집일·관측 가능 시점·날짜 필드 의미를 분리한다. 파일 수정시각은 근거 발생시각으로 쓰지 않는다.
- 약물·질병·유전자 ID namespace, 다대다 매핑, alias 충돌, 고유 ID 수, 매핑 성공/제외 건수와 이유를 확인한다.
- 이름 일치나 fuzzy matching은 후보 생성까지만 사용한다. 확정 근거가 없는 매핑은 미해결로 남기며, 임의 병합하지 않는다.
- 시간 필드는 schema 존재뿐 아니라 실제 값·결측·최솟값/최댓값·연도별 분포를 확인한다. 오늘 받은 snapshot에 오래된 날짜가 있어도 과거에 해당 정보가 공개되었다는 보장은 없음을 기록한다.
- 각 사실에 `검증됨 / 미검증 / 부재 확인 / 차단됨` 상태와 근거 경로를 붙인다. 실제 검사하지 않은 값을 채우지 않는다.

감사 후 데이터별로 `그대로 재사용 / 변환 후 재사용 / 추가 자료 필요 / 현재 목적 부적합`을 결정한다. 추가 자료가 필요하면 필요한 필드·기간·최소 용량·담당자를 먼저 명시하고, 허용된 출처·경로에서 부족분만 확보한다. 접근이 막혀도 가짜 데이터를 실제 결과처럼 쓰지 않는다.

## 5. 시간 벤치마크 계약

### 5.1 날짜와 endpoint를 먼저 고정

실제 coverage를 확인한 후 Jihyeon·Chanhyeok과 다음을 `protocol_v1.md`에 기록한다.

- 학습 cutoff `t_train`, validation 관측 종료 `t_val`, 최종 test 관측 종료 `t_test`; 순서는 `t_train < t_val < t_test`.
- 어떤 근거가 positive인지: 신규 임상 진입, phase 상승, 승인 등 중 **주 endpoint 하나**를 사전 지정하고 다른 endpoint는 보조 분석으로 분리한다. 임상시험 등록 자체를 효능 입증으로 해석하지 않는다.
- 사건 발생일과 최초 공개/관측 가능일을 구분하고 학습 가용성에는 검증된 공개 시점을 적용한다. 날짜가 연도 단위이면 경계 처리 규칙과 보수적 제외를 명시한다.
- `t_train` 시점에 endpoint를 이미 충족한 쌍의 제외/별도 평가 규칙. “신규 근거”와 “기존 근거 강화” 집단을 혼합할 경우 각각의 분모도 보고한다.
- 각 질병의 후보 약물집합, 기존 positive 제외 정책, transductive/inductive 범위, 미관측·중도 관측 종료 처리, 평가 가능한 질병의 선정 기준.

기본 최소 구현은 **t_train의 학습 그래프·후보집합을 고정**하고 `(t_train, t_val]`을 validation, `(t_val, t_test]`을 test 근거 구간으로 사용한다. 모델·sampler·threshold는 train/validation만으로 선택한다. Test에서 validation까지 이미 endpoint를 충족한 쌍을 처리하는 규칙은 test 공개 전에 고정한다. Rolling refit을 추가하면 별도 프로토콜로 데이터·후보집합을 버전 관리한다.

관측 기간이 서로 다르면 단순 hit 비율 비교가 왜곡될 수 있으므로 고정 horizon을 우선 검토한다. horizon·최소 질병 수 등 숫자는 실제 coverage와 함께 확정하며, 원하는 결과를 만들기 위해 cutoff를 바꾸지 않는다. 충분한 사건이 없으면 축소 benchmark의 범위와 불확실성을 보고한다.

### 5.2 미래 정보 차단

- Split을 먼저 정한 뒤 train만으로 degree, popularity, exposure, ambiguity score, 임베딩 입력 및 정규화 통계를 계산한다.
- 학습 graph의 직접 drug-disease label 관계, 역방향/중복 관계, 동의어·동치 ID, 라벨을 복제하는 관계, feature·텍스트·pretrained embedding의 정보 시점을 점검한다.
- 최신 PrimeKG를 fixed backbone으로 쓰는 경우 모든 관계가 과거에 알려졌다고 주장하지 않는다. 관계별 시간 근거가 없으면 검증 가능한 부분만 제한하거나, **현대 KG를 조건으로 한 retrospective temporal-label evaluation**으로 명확히 이름 붙인다.
- 역사적 snapshot·dated edge 등 근거가 없으면 “strict prospective”, “누수 없음”이라는 결론을 내리지 않는다. 미검증 관계군과 가능한 누수 경로를 남긴다.
- Test/future positive를 train negative에서 미리 제외하면 미래 정보를 사용한 것이다. 운영 현실에 맞춘 실험은 cutoff 당시 알려진 positive만 제외한다. 미래 positive와 겹치는 sampled negative는 **실험 동결 후 사후 진단**에서만 측정한다.
- 미래 positive를 oracle로 제거하는 분석이 필요하면 주 실험과 분리하여 비현실적 참고 실험임을 표시한다. 그 결과로 모델·sampling 설정을 선택하지 않는다.

### 5.3 시간 근거 부족 시 단계적 대안

1. **A: 역사적 재구성 가능** - 검증된 시점의 graph/features/labels로 temporal benchmark 진행.
2. **B: 라벨 시간만 검증 가능** - 고정 최신 graph의 시간 한계를 공개하고 temporal-label benchmark 진행. 순수 prospective 효과로 해석하지 않는다.
3. **C: 라벨 시간도 부족** - static negative-ambiguity pilot으로 전환한다. 승인/근거 수준이 확인된 라벨만 사용하고 temporal 성능 주장을 보류한다.

어느 단계든 ambiguous-negative 통제 실험과 데이터 감사는 유지한다. 현재 release에서 날짜만 잘라 역사적 snapshot을 복원했다고 쓰지 않는다.

## 6. Ambiguous negative의 데이터 계약과 실험

### 6.1 상태와 해석

| 데이터 상태 | 의미 | 처리 원칙 |
| --- | --- | --- |
| `positive` | 사전 정의한 endpoint를 관측 | 해당 시점 규칙에 따라 train/validation/test에 배정 |
| `unlabeled` | endpoint 근거가 현재 관측되지 않음 | true negative로 단정하지 않음; 기본 sampling 모집단 |
| `ambiguous_proxy` | cutoff 이전 특성이 모호성을 시사하는 unlabeled 부분집합 | 모델링용 proxy이며 실제 효능·미래 positive의 정답이 아님 |
| `documented_failure` | 출처가 확인된 실패/중단 근거 | 실패 이유·시점·임상 맥락을 검토; 자동으로 확정 negative로 쓰지 않음 |
| `unknown_time_or_mapping` | 시간·ID 검증 실패 | 주 temporal 실험에서 제외하거나 별도 제한 분석 |

repoDB의 failed, trial의 terminated/withdrawn/suspended 표시는 그 자체로 “효능 없음”을 뜻하지 않는다. 상업·모집·안전·기타 사유와 효능 근거를 구분하여 Jihyeon이 확인한다. 표본이 적거나 근거가 불명확하면 보조 분석에서만 사용한다.

### 6.2 최소 비교 조건

예린은 입력 특성과 검증 코드를 제공하고, Dongbeen이 sampler/weighting 명세, Seok Hwan이 학습 통합, Chanhyeok이 공통 평가를 담당한다.

| 조건 | 목적 | 반드시 동일하게 유지할 것 |
| --- | --- | --- |
| N0: uniform unlabeled sampling | 기준선 | encoder, train positives, 후보집합, negative 수/비율, seed 집합, 예산 |
| N1: degree/exposure-matched sampling | 단순 인기·노출 효과 통제 | cutoff 이전 degree/exposure만 사용; matched bin과 부족 시 대체 규칙 기록 |
| N2: ambiguity-aware sampling **또는** weighting | 핵심 가설 검증 | N0/N1과 동일한 기본 모델·평가; proxy 구성·threshold·weight 근거 기록 |

N2는 최소 한 가지 실행 가능한 방식만 먼저 선택한다. 예를 들어 pre-cutoff 임상 근거 단계, target 연결, graph 근접성 등 **실제로 확보된 필드**로 정의한 proxy를 사용해 특정 unlabeled의 negative penalty를 낮출 수 있다. 인기도와 얽히는 proxy이면 degree 통제 및 proxy 분포 분석을 함께 제공한다. 구체적인 공식·방향·weight 범위는 Dongbeen/Jihyeon과 validation 이전에 합의한다. 없는 필드를 만들어 복잡한 방법을 구현하지 않는다.

학습 sampler와 평가 negative/candidate 구성은 별개다. **주 비교에서는 평가 후보와 라벨을 고정하고 학습 처리만 바꾼다.** 평가 negative를 바꾸는 실험은 별도 sensitivity analysis로 분리한다. N2에서 negative 수가 감소하면 동일 수량 N0 또는 유효 loss 규모를 맞춘 대조군을 둔다. Positive-only/PU 비교는 목적함수가 타당할 때만 선택적으로 추가하며, negative를 단순 삭제한 퇴행적 학습을 유효한 기준선으로 제시하지 않는다.

### 6.3 공통 평가 및 기록

- 권장 초기값: `K={10,20,50}`, `seeds={0,1,2}`. 이는 이번 계획의 시작값이며 계산 여건·후보 수를 확인해 **10/25 프로토콜 동결 전** 합의한다. 단일 seed만 완료하면 예비 결과로 표시한다.
- 주 지표는 질병별 macro Recall@K와 NDCG@K, 보조 지표는 MRR 및 cutoff 이후 근거 획득 비율 등을 검토한다. Binary/graded relevance와 분모를 Chanhyeok이 명세한다.
- 관측 positive가 0인 질병의 지표 정의/제외 규칙, 평가 질병 수, 후보 수, 동점 처리, 작은 후보집합에서 K 처리, coverage를 함께 기록한다.
- Unlabeled를 negative로 계산한 precision/AUPRC/AUROC는 불완전한 라벨 기준임을 밝힌다. Sampled evaluation이면 sampling 수·분포와 class prior를 남기며 full-candidate 결과와 섞지 않는다.
- 전체 후보 ranking을 우선하되 계산 부담으로 sampling을 쓰면 모든 조건에 같은 candidate ID와 seed를 고정한다.
- Train 기준 drug/disease 인기도 구간별 결과와 표본 수를 제시한다. Seed별 값과 가능하면 질병 단위 paired uncertainty를 제시하고, 적은 seed의 편차를 과신하지 않는다.
- 사후 future-positive overlap은 관측된 미래 근거 범위에서만의 진단이다. 전체 false-negative 비율로 해석하거나 다시 학습 설정에 반영하지 않는다.
- 실제 실행에 대해서만 run ID, code/data hash, config, seed, 모델, sampler, 후보 version, metric, 상태, 실패 이유, 실행시간을 기록한다.

## 7. 산출물 계약

아래는 권장 구조다. 기존 저장소에 같은 기능이 있으면 그 경로를 재사용하고 `handoff.md`에 대응표를 남긴다. CSV/Parquet 중 실제 규모에 맞는 포맷을 선택하되 필드 의미는 공통으로 고정한다.

```text
artifacts/benchmark_v1/
  manifest.csv
  data_audit.md
  schema_contract.md
  protocol_v1.md
  entity_map.parquet
  mapping_issues.csv
  evidence.parquet
  graph_train.parquet
  pairs.parquet
  candidates.parquet
  splits.parquet
  train_pair_features.parquet
  label_resolution_log.csv
  leakage_checks.json
  dataset_stats.json
  checksums.sha256
  handoff.md
reports/
  run_registry.csv
  preliminary_results.csv
  progress_sections_1_to_7.md
  blocker_log.md
```

| 계약 | 최소 필드 / 의미 |
| --- | --- |
| `manifest` | dataset_id, 실제 path, source, release, checksum, schema, row_count, 검사범위, access_status, time_basis, limitation |
| `entity_map` | source_namespace, source_id, canonical_id, entity_type, mapping_method, evidence, status; 미해결 건은 별도 보존 |
| `evidence` | evidence_id, drug_id, disease_id, source, source_record_id, source_release, event_date, available_date, date_precision, endpoint, phase/status, provenance |
| `graph_train` | head_id, relation, tail_id, provenance, available_date 또는 unknown, 포함/제외 규칙; 역방향 관계 처리 기록 |
| `pairs` | pair_id, drug_id, disease_id, as_of_date, label_state, endpoint, evidence_ids; pair ID는 split과 무관하게 안정적으로 생성 |
| `candidates` / `splits` | query disease, candidate drug, candidate_version, eligible_reason / pair_id, split, 관측 구간, label provenance |
| `train_pair_features` | pair_id 또는 재현 가능한 후보 생성 키, cutoff, train degree/exposure, ambiguity proxy, 계산 규칙 version |
| `label_resolution_log` | evidence 충돌, 실패 이유 판정, 날짜/매핑 미해결, 검토자, 결론과 근거 |

전체 drug×disease 곱을 무조건 저장하지 않는다. 필요하면 질병별 후보 생성 규칙·ID 목록과 샘플링 로그로 재현한다. 학습 코드에는 train 전용 데이터를 제공하고 held-out outcome이 포함된 파일을 자동으로 읽지 않도록 인터페이스를 나눈다.

## 8. 완료 검사와 인계 게이트

| 게이트 | 목표일(KST) | 통과 조건 | 미통과 시 진행 가능한 일 |
| --- | --- | --- | --- |
| G0: 감사 | 10/23 | 실제 파일·schema·시간·ID·부족분과 근거가 기록됨 | 모델/evaluator 인터페이스, synthetic fixture 기반 점검; 실데이터 결과로 보고 금지 |
| G1: 계약 | 10/25 | endpoint·cutoff·후보·N0/N1/N2·metric·fallback 수준 합의 | sampler·evaluator 구현; 임의 cutoff로 본실험 금지 |
| G2: benchmark v1 | 10/27 | 변환·split·누수 검사 통과, hash와 최소 실행 예시 제공 | 유효 subset으로 범위 축소; full-data 주장은 보류 |
| G3: 실험 연결 | 10/29 | 모델 1개에서 같은 후보로 N0/N1/N2 실행 또는 N2 실패가 재현·기록됨 | 원인 분리 후 가장 단순한 N2로 축소; 비교 미완료 상태 표시 |
| G4: 예비 결과 | 11/02 | 실제 run 기반 비교표·편향/ambiguity 분석·한계 | 실패 로그·완료된 비교를 정직하게 보고 |
| G5: 보고서 동결 | 11/05 | 7개 섹션, 재현 안내, 팀별 검토 완료 | 11/06~08은 오류·제출 대응 |

필수 검사는 다음과 같다.

- [ ] 매핑 누락·다대다·중복, 동일 pair의 split 충돌을 검사했다. Endpoint별 반복 사건은 정의된 예외만 허용한다.
- [ ] Train용 근거/feature의 available_date가 cutoff를 넘지 않으며, unknown 시점 처리와 위반 건수가 기록되어 있다.
- [ ] Known positive가 같은 시점의 sampled negative에 들어가지 않는다. 미래 positive 제외를 몰래 적용하지 않았다.
- [ ] Degree·exposure·ambiguity 산출이 held-out 데이터에 의존하지 않는다.
- [ ] 후보집합·지표 입력이 N0/N1/N2에서 동일하며, negative 수·loss 규모 차이가 문서화되었다.
- [ ] 누수 검사는 pass/fail/skipped와 이유를 구분한다. 미검증 시간 관계를 pass로 표시하지 않는다.
- [ ] 같은 config/seed로 split·sample ID가 재현된다. 환경에 따른 비결정성은 별도 기록한다.
- [ ] 작은 손계산 예제로 evaluator의 ranking·tie·zero-positive 처리를 Chanhyeok이 확인했다.
- [ ] `handoff.md`에 실제 생성 경로, schema version, 명령, checksum, 사용 가능한 범위, 미해결 제한, 수신 담당자가 있다.

## 9. 실행 중 의사결정 규칙

작업 결과는 `검증 사실 → 해석 → 다음 행동` 순으로 짧게 보고한다. 한 번에 모든 downstream 질문을 사용자에게 되묻지 말고, 현재 근거로 가능한 가역적 작업을 진행한다. 경로·endpoint처럼 작업 의미를 바꾸는 미정 항목은 질문과 함께 pending으로 남긴다.

차단 사유는 `발견일 / 담당 / 필요한 입력 / 영향받는 작업 / 답변 목표일 / 대안`으로 기록한다. 24시간 내 해결 전망이 없거나 다음 게이트를 위협하면 팀 일정의 fallback을 적용한다. 팀원 동의가 필요한 연구 정의는 임의 확정하지 말고 구현 가능한 선택안을 준비한다.

금지: 미검증 다운로드/학습 완료 주장, 통계·결과·논문 인용 조작, 미래 라벨을 이용한 train 정제, 시험 결과를 본 뒤 조용한 프로토콜 변경, 무단 원본 삭제/덮어쓰기, 사용자 서버·Drive 접근권한 추정.

## 10. Claude Code가 첫 응답에서 할 일

1. 확인한 작업폴더와 적용 지침, 실제 발견 파일, 읽을 수 없는 항목을 제시한다.
2. 실행 가능한 첫 감사 작업을 수행하고 `data_audit.md`와 `manifest.csv` 초안을 저장한다. 접근 불가 항목은 그 상태 그대로 남긴다.
3. 데이터·시간·ID별 `확인됨 / 확인 필요 / 차단됨`을 정리한다.
4. G0~G2까지 다음 행동과 팀 입력 의존성을 제시한다. 경로가 막혀도 독립적인 schema·검사 scaffolding은 준비한다.
5. 실제 실행·미실행을 구분하여 보고하고, 이후 팀 일정표에 맞춰 G5까지 진행한다.

## 11. 진척보고서에 넘길 예린의 내용

- **[1] Task:** 질병별 후보·endpoint·예측 시점 정의.
- **[2] Why is it hard?:** 데이터 감사에서 확인된 시간 누수 경로와 unlabeled 모호성 사례.
- **[3] Related work:** 검증된 출처·dataset version과 재현 차이; 논문별 주장은 담당자의 원문 확인 후 반영.
- **[4] Method:** 시간 계약, train feature 생성, ambiguity-aware 학습이 받을 데이터 흐름.
- **[5] Experimental setup:** 데이터 수·제외 흐름·매핑 coverage·split·후보·누수 제한·version.
- **[6] Experimental result:** 검증된 데이터 통계와 모델별 결과를 연결하는 run/data ID, 사후 overlap 분석의 제한.
- **[7] Future direction:** 미해결 역사적 데이터, 매핑·추적관찰·확장 실험과 담당자·선행조건.

수치가 없는 칸은 `미실행` 또는 `검증 대기`로 남긴다. 데이터 감사와 fixture 성공을 모델 예비 성능으로 대체하지 않는다.
