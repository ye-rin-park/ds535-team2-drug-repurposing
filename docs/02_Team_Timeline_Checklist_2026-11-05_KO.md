# Team 2 | 진척보고서 일정과 실행 체크리스트

기준일: **2026-10-22(목)** / 모든 날짜·시간: **KST(Asia/Seoul)**  
내부 완료: **2026-11-05(목) 18:00**  
버퍼: **2026-11-06(금)~11-08(일)**  
연계 문서: [예린 Claude Code 실행 지시서](01_Ye_Rin_Claude_Code_Execution_Brief_KO.md)

> 11/05 내부 완료와 11/08 마감은 사용자 요청을 기준으로 한다. 18:00 내부 완료 시각과 아래 일별 배분은 이번 계획의 제안이며 팀 합의가 필요하다. 공식 제출 시각·형식·제출자는 10/22~23에 확인한다. 모든 체크박스는 아직 수행 여부를 확인하지 않은 계획 항목이다.

## 1. 이번 진척보고서의 완료 기준

주제는 **ambiguous negative를 고려한 약물 재창출 추천 학습과 검증**이다. 원 제안서의 temporal benchmark를 기반으로 하되, temporal leakage·popularity bias는 핵심 기여를 해석하기 위한 통제 축으로 둔다.

11/05까지 목표로 하는 최소 패키지:

- 검증된 데이터 목록, ID·시간 감사, 합의된 endpoint·후보집합·split, 누수 한계가 있는 benchmark v1.
- Popularity/degree 추천 기준선과 최소 한 개의 학습 가능한 graph baseline.
- 같은 graph baseline에서 N0(uniform), N1(degree/exposure-matched), N2(ambiguity-aware sampling 또는 weighting) 비교. 학습 negative 처리만 바꾸고 평가 후보는 고정한다.
- 실제 실행에 기반한 예비 결과, ambiguity·인기도 분석, 실패·한계 및 다음 단계.
- 요청된 7개 섹션이 모두 채워진 보고서/발표 원고, 근거 연결표, 재현 안내.

여러 encoder, 많은 cutoff, 대규모 탐색, cold-start, relation ablation, PRISM은 시간·데이터가 허용할 때의 확장 항목이다. 확장은 공통 benchmark와 핵심 negative 비교보다 먼저 수행하지 않는다. 결과가 개선되지 않아도 비교 설계·관측 사실·한계를 정확히 보고한다.

## 2. 원자료에서 확인한 사실과 이번 계획의 구분

| 구분 | 근거와 적용 |
| --- | --- |
| 확인한 역할 | PDF `DS535_Team2_Proposal_Report_261002 (2).pdf` 1쪽의 5인 역할을 유지한다. 아래 세부 공동 작업·문서 편집 역할은 이번 계획에서 배분했다. |
| 연구 틀 | PPTX `Team2_Drug_Repurposing_Benchmark_Proposal_261011.pptx` 슬라이드 3, 6~10: disease-to-drug Top-K, 시간 기반 평가, bias/negative 분석, benchmark 후 method 확장. |
| 수정된 초점 | 참조 대화 「역할 분담 정리」의 교수님 미팅 메모: ambiguous negative와 negative를 포함한 학습 효과를 중심으로 구체화. |
| 수집 화면 | `kg.csv`, `biomed_core_2026-09-29.zip`, `opentargets_association_26.09_part_1.zip`, `part_2.zip`, `part_3.zip`이 보인다. 후자의 두 이름은 같은 `opentargets_association_26.09_` 접두어를 포함한다. |
| 아직 미확인 | 서버 경로, Drive 접근권한, 실제 파일 내용·무결성·release, 역사적 snapshot, AACT·repoDB·PRISM 보유 여부, 현재 코드·실험 진행률. |
| 이번에 정한 계획 | 날짜별 할 일, 게이트, 산출물명, N0/N1/N2 최소 실험, 보고서 편집 분담. 기존 팀이 이미 동의한 것으로 해석하지 않는다. |

원 제안서의 데이터 규모나 “기존 연구가 통합하지 않았다”는 표현은 이번 과제에서 검증된 사실로 재사용하지 않는다. 실제 통계는 감사에서, novelty 주장은 원문 비교에서 확인한다. 참조 대화의 과거 assistant 답변은 내용이 복원되지 않아 추가 합의를 추정하지 않았다.

## 3. 5인 역할과 필수 산출물

| 팀원 | 담당 범위 | 11/05 필수 산출물 | 검토·협업 |
| --- | --- | --- | --- |
| **Ye Rin Park** | Data & Temporal Benchmark Lead | 데이터 감사, ID·시간 계약, benchmark v1, 누수 점검, 통계·handoff | Jihyeon과 endpoint/날짜, Chanhyeok과 후보·split, Dongbeen과 train feature, Seok Hwan과 graph 입력 |
| **Seok Hwan Yoon** | Graph Representation Learning & Baseline Modeling | 기존 코드 점검, graph baseline 1개 이상, sampler/loss 연결, config·seed·학습 로그 | Dongbeen의 N2 명세 통합; Ye Rin 데이터 검증; Chanhyeok 공통 evaluator 사용 |
| **Chanhyeok Park** | Recommendation Baselines & Ranking Evaluation | popularity/degree 추천 기준선, evaluator, 비교표·재현 recipe | 모든 모델에 동일 후보·metric 적용; Jihyeon과 결과 섹션 조립 |
| **Dongbeen Kim** | Exposure-Bias & Robustness Analysis | N0/N1/N2 명세·구현 협업, 인기도·ambiguity 분석, 통제/ablation | Seok Hwan 학습 통합, Ye Rin의 pre-cutoff 특성, Jihyeon의 proxy 타당성 검토 |
| **Jihyeon Ohk** | Evaluation & Biological/Clinical Validation | endpoint·근거 판정 기준, 사례 검토, related-work 취합, 7개 섹션 통합 초안 | 임상적 해석 검토; 전원 섹션 원고 수합. 전체 내용 단독 집필을 의미하지 않음 |

공통 책임: 모든 팀원은 자신의 코드/분석·보고서 원고·관련 논문 검토표를 제출하고, 다른 담당자의 산출물 하나를 교차 검토한다. 가용 시간이 다르면 범위를 조정하되 데이터 감사·N0/N1/N2 핵심 비교·7개 섹션의 담당자를 비워두지 않는다.

## 4. 의존성 및 인계 계약

핵심 순서:

```text
G0 기존 데이터 감사
  → G1 endpoint·시간·후보·negative·metric 계약
  → G2 benchmark v1와 누수 검사
  → 공통 evaluator + baseline + N0/N1/N2 학습 통합
  → G3 실행 연결 확인
  → G4 예비 비교·해석
  → 7개 섹션 취합·교차 검토
  → G5 11/05 내부 완료
```

| 인계 | 공급자 → 수신자 | 목표일 | 수신 완료 기준 | 입력이 늦을 때 가능한 작업 |
| --- | --- | --- | --- | --- |
| 파일·시간·ID 감사 | Ye Rin → 전원 | 10/23 | 파일별 상태·근거·부족분 확인 | 원문 검토, 입력 schema 협의, 작은 fixture로 코드 점검 |
| Endpoint/실패 근거 규칙 | Jihyeon → Ye Rin·Dongbeen·Chanhyeok | 10/24, 10/25 동결 | phase/승인/실패의 의미, 날짜·미관측 처리 명시 | 라벨과 무관한 loader/evaluator 뼈대 |
| 지표·후보 계약 | Chanhyeok + Ye Rin → 전원 | 10/25 | K·분모·후보 제외·zero-positive·동점 규칙 기록 | 손계산 ranking 예제로 evaluator 검증 |
| N0/N1/N2 명세 | Dongbeen + Jihyeon → Ye Rin·Seok Hwan | 10/25 | 사용 필드·proxy·weight·negative 수·대조군 명시 | uniform sampler·loss interface부터 구현 |
| Benchmark v1 | Ye Rin → 모델·평가·분석 담당 | 10/27 | checksum·schema·split·후보·검사 로그·실행 예시로 로드 성공 | 유효 subset의 별도 version 사용 |
| 공통 scoring/evaluation | Chanhyeok ↔ Seok Hwan | 10/27~29 | score의 query/candidate ID와 evaluator 입력 일치 | 제한된 질병·후보 smoke test |
| 학습 비교 run | Seok Hwan + Dongbeen → Chanhyeok·Jihyeon | 10/30~11/02 | 같은 data/candidate version, config·seed·상태가 연결됨 | 완료된 비교만 preliminary로 기록 |
| 통계·표·사례·섹션 원고 | 전원 → Jihyeon | 11/02 | 모든 그림·주장에 파일/run/source 근거 | 빈 칸은 미실행·차단 사유로 명시 |
| 통합본 교차 검토 | 전원 | 11/03~05 | 표·본문 수치와 범위 일치, 재현 경로 확인 | 신규 기능 대신 결함 수정 |

Fixture는 코드 연결 검사용이며 연구 결과가 아니다. Handoff에는 version, hash, 생성 명령, 검사 상태, 제한, 필요한 후속 행동을 포함한다. 수신자는 `받음`이 아니라 최소 loader/evaluator 실행 성공 또는 구체적인 실패 로그로 응답한다.

## 5. 날짜별 작업표

각 셀은 해당 날짜의 목표다. 전날 입력이 안 들어온 작업은 독립 작업을 먼저 진행하고 아래 fallback을 사용한다. 주말은 가용 시간을 확인해 배치하며, 일정상 예비일로만 간주해 핵심 인계를 미루지 않는다.

| 날짜(KST) | Ye Rin | Seok Hwan | Chanhyeok | Dongbeen | Jihyeon | 당일 산출물·게이트 |
| --- | --- | --- | --- | --- | --- | --- |
| **10/22 목** | 현재 경로·기존 파일 목록, manifest 착수 | 저장소·환경·기존 graph 모델 확인 | 기존 ranking 코드·결과 확인, metric 초안 | 현재 negative 처리·노출 특성 점검 | 원 제안서·피드백 정리, endpoint 초안 | 역할·가용시간·공식 제출 조건 확인; 현황·차단 목록 |
| **10/23 금** | schema·ID·날짜·ZIP 완전성 감사, 부족분 정리 | graph 입력 adapter와 최소 실행 준비 | popularity/degree baseline·evaluator 입력 설계 | N0/N1/N2 후보와 필요한 필드 제시 | available date·실패 이유·endpoint 판정표 | **G0**: 감사 보고와 최소 데이터 확보 계획 |
| **10/24 토** | 가능한 cutoff·coverage, 매핑·시간 한계 제시 | fixture로 loader/forward 검증 | 지표·후보·tie·0-positive 예제 검증 | degree/exposure bin과 ambiguity proxy 명세 | endpoint 원문 근거, 관련 논문 표 시작 | 프로토콜 후보 비교; A/B/C 가능 수준 판단 |
| **10/25 일** | split·graph 마스킹·후보 규칙 확정안 | 최소 encoder·예산·seed 동결 | K·후보·metric·baseline 규칙 동결 | N2 한 방식 선택, 수량/weight 통제 확정 | endpoint·novelty 가설·관련 연구 검토 범위 확정 | **G1**: protocol_v1, 미해결 항목과 fallback 기록 |
| **10/26 월** | 정규화·evidence·split 생성, 누수 검사 | 확정 schema로 모델 연결, N0 작은 실행 | 후보 ranking·baseline 실행 | N1 구현, train-only 특성 검증 | 매핑/근거 표본 교차 검토, endpoint 충돌 처리 | benchmark rc, loader·sampler 이슈 목록 |
| **10/27 화** | benchmark v1·checksum·stats·handoff 제공 | 실제 v1 로드, 학습/score 최소 실행 | evaluator v1와 baseline 첫 결과 | N0/N1/N2 interface와 인기도 구간 전달 | 임상 규칙·제외 이유 검토 서명 | **G2**: 데이터 인계 완료; 이후 변경은 version 기록 |
| **10/28 수** | split·마스킹·매핑 이슈 수정, version 기록 | N0/N1 실행, N2 loss/sampler 통합 | 같은 후보의 결과표 자동 취합 | N2 작은 실행·수량/degree 통제 확인 | 대표 사례 추적, [1]·[2] 초안 취합 | 모델×negative 연결 결과, 오류·자원 사용량 |
| **10/29 목** | 세 조건의 data hash·시간 준수 점검 | N0/N1/N2 실행 연결 확인 | 동일 evaluator·분모·candidate 검사 | sampled negative 분포·loss 규모 확인 | 문헌 검토표의 미검증 주장 제거 | **G3**: 비교 실행 가능 또는 재현 가능한 실패·축소 결정 |
| **10/30 금** | 데이터 통계·누수 표 확정, 본실험 데이터 동결 | 합의된 seed 반복·실행 로그 | popularity/degree와 graph 결과 취합 | 인기도별 성능·proxy/degree 연관 분석 | 사례 선정 기준 고정, 성공·실패 사례 초안 | 첫 공통 비교표; seed 부족·실패 셀 명시 |
| **10/31 토** | 사후 overlap 진단용 분리 자료 준비 | 남은 seed 및 꼭 필요한 수정 재실행 | 평균·seed별 값·coverage 정리 | 핵심 ablation 1개 또는 동일 negative 수 대조 | 문헌-우리 설계 차이표 정리 | 필요한 결과만 보완; optional 실험 확대 중단 |
| **11/01 일** | 사후 진단·데이터 한계 원고 | 실제 model/config·학습 한계 원고 | 표·그림·재현 실행 안내 초안 | ambiguity·인기도 분석과 해석 원고 | 7개 섹션 연결, 결과 없는 주장 점검 | 전원 섹션별 근거 패키지 준비 |
| **11/02 월** | [5] 최종 초안, [1]·[2]·[4]·[6] 근거 인계 | [4] 모델 설명, [6] run 로그 인계 | [5] metric·[6] 비교표 인계 | [2]·[4] 핵심 방법, [6] 통제 분석 인계 | [3] 문헌표, 사례, [7] 계획; 전체 취합 | **G4**: 예비 결과 동결, 7개 섹션 초안 완성 |
| **11/03 화** | split/날짜/출처 주장 교차 검토 | evaluator 입력·모델 설명 교차 검토 | 주요 비교 1개 재현, 표/본문 수치 대조 | N2 효과와 인기·수량 혼입 여부 검토 | 임상 해석·novelty 과장·인용 누락 검토 | 통합본 v1, 수정 담당·기한이 있는 리뷰 목록 |
| **11/04 수** | 재현 절차·데이터 제한 수정 | 실패 재현·필수 버그 수정, 환경 정리 | 표·그림·참고 run 연결 수정 | 통제/불확실성 설명 수정 | 통합본 v2, 발표 원고·전원 리허설 진행 | 제출 후보본; 새 실험은 결론을 좌우하는 오류 수정만 |
| **11/05 목** | 데이터·재현 패키지 최종 확인 | 코드/config/log 최종 확인 | 최종 표·metric·원고 수치 확인 | 방법·ablation·한계 최종 확인 | 7개 섹션·인용·제출 형식 확인, 전원 확인 취합 | **G5, 18:00 내부 완료**: 최종본·재현 안내·제출 담당 확정 |
| **11/06 금** | 발견된 데이터 설명 오류 대응 | 필수 오류 수정 대응 | 결과표·형식 오류 대응 | 통제 해석 수정 대응 | 최종 리허설·제출 체크 | 버퍼 1: 오탈자·누락·재현 결함; 새 범위 추가 금지 |
| **11/07 토** | 패키지 열림·경로 재확인 | 실행 안내 유효성 확인 | 파일·그림·링크 최종 점검 | 주장-근거 최종 대조 | 확정 제출자가 업로드/제출, 수신 확인 공유 | 버퍼 2: 가능하면 공식 마감 전 제출 완료 |
| **11/08 일** | 제출 관련 질의 대응 | 동일 | 동일 | 동일 | 제출 완료 증빙 확인; 미완료 시 공식 시각 전 제출 | 버퍼 3: 공식 제출 완료 확인, 최종 version 보관 |

## 6. 7개 진척보고서 섹션별 작성·검토

아래 편집 담당은 원자료 기반 역할을 실행 일정에 맞춰 배분한 것이다. 전원은 담당 원고를 11/02까지 제공하고 11/05까지 자기 내용과 연결 섹션을 검토한다.

| 섹션 | 작성 책임 / 협력 | 반드시 포함할 내용 | 완료 증거 |
| --- | --- | --- | --- |
| **[1] Task - what problem are you solving?** | Ye Rin / Jihyeon | Disease→drug Top-K, cutoff와 입력, 임상 endpoint, ambiguous-negative 연구 질문, 적용 범위 | protocol의 정의와 본문이 동일; hypothetical 예시와 실제 설정 구분 |
| **[2] Why is it hard? - why do current approaches fail?** | Dongbeen / Ye Rin·Jihyeon | 미관측≠효능 없음, 임상 근거 부족, temporal leakage, 인기/노출 혼입; 확인된 문제와 가설 구분 | 데이터 감사 사례·논문 근거 또는 예비 실험으로 뒷받침 |
| **[3] Related work - how yours differs from existing papers** | Jihyeon 취합 / 전원 | 시간 split, 후보/negative 정의, 학습 sampling/loss, 평가, popularity 통제를 논문별 비교 | 제목·URL/DOI·절/표 위치·정확한 주장·차이·미해결점이 있는 검토표 |
| **[4] Method - the key components of your approach** | Dongbeen + Seok Hwan / Ye Rin | 시간 데이터 흐름, graph baseline, N0/N1/N2 정의, ambiguity proxy, sampling/weight 공식, 미래정보 차단 | 코드/config와 일치하는 흐름·수식·의사코드; 실제 구현/계획 구분 |
| **[5] Experimental setup - datasets, baseline, metrics, settings** | Ye Rin + Chanhyeok / Seok Hwan | 실제 데이터 수·제외·매핑·기간, graph 시간 한계, 후보·split, 기준선, metric·K·seed·예산 | manifest·stats·protocol·config와 대응; sampled 평가 여부 명시 |
| **[6] Experimental result (preliminary)** | Chanhyeok / 전원 | 같은 조건의 비교, seed별 값/불확실성, 인기도·ambiguity 분석, 사례, 실패와 제한 | 각 표·그림이 실제 run ID·data version에 연결; 빈 결과는 미실행으로 표시 |
| **[7] Future direction until the final report** | Jihyeon 취합 / 전원 | 예비 결과에 따른 다음 실험, 추가 데이터, 미해결 위험, 담당·의존성·우선순위 | 11/08 이후 계획을 단계별로 제시; 최종보고서 공식 날짜는 별도 확인 |

### Related work 공동 검토 배분

원 제안서의 참고문헌을 출발 목록으로 사용하되 제목·연도·주장·접근 가능성을 원문에서 검증한다. 최신 연구까지 확인하기 전 novelty를 확정하지 않는다.

- **Ye Rin:** temporal snapshot·historical reconstruction·temporal benchmark와 데이터 provenance.
- **Seok Hwan:** KG encoder·기존 graph 모델의 negative sampling/loss·입력 누수 가능성.
- **Chanhyeok:** drug recommendation baseline·ranking protocol·후보집합·negative evaluation.
- **Dongbeen:** ambiguous negative, false negative, hard negative, PU/noise-aware learning, exposure/popularity 통제.
- **Jihyeon:** 임상 endpoint·실패 근거·biological validation 및 전원 검토표 취합.

각자 관련 핵심 원문 최소 1개를 깊게 검토하고 필요한 연결 문헌을 추가한다. 검토표에는 `우리와 겹침 / 실제 차이 / 아직 확인하지 못한 점`을 남긴다. Hard negative라는 용어만으로 ambiguous negative와 같다고 처리하지 않는다. Negative construction 개선과 새로운 learning objective를 구분한다.

## 7. 공통 실험 규칙

1. **데이터 우선:** 수집 화면은 보유·접근·내용을 보증하지 않는다. 기존 파일 감사 후 최소 부족분을 확보한다.
2. **시간 규칙:** cutoff는 실제 coverage로 정하고 본실험 전 동결한다. 2022는 원 PPT의 예시이지 확정 cutoff가 아니다.
3. **미래 라벨:** cutoff 당시 known positive만 train negative에서 제외한다. Future-positive overlap은 동결된 실험의 사후 진단으로만 사용한다.
4. **고정 graph 한계:** 최신 PrimeKG에 날짜 없는 관계가 있으면 strict prospective를 주장하지 않는다. 역사적 정보 범위가 검증된 만큼만 해석한다.
5. **라벨 의미:** unlabeled/ambiguous proxy/documented failure를 구분한다. Trial 중단이나 repoDB failed를 자동 true negative로 바꾸지 않는다.
6. **주 비교:** N0/N1/N2에서 동일 encoder·positive·후보·metric·예산을 사용하고 negative 수·loss 규모를 통제한다. 평가 negative 변경은 별도 실험이다.
7. **평가 시작값:** K={10,20,50}, seeds={0,1,2}를 제안한다. 10/25까지 후보 규모·자원에 맞춰 확정한다. 단일 seed는 예비 결과라고 표시한다.
8. **관측 한계:** 임상 근거 획득은 약효·안전성 보증이 아니다. 미관측을 negative로 계산한 지표, 추적기간 차이, zero-positive 질병 처리와 평가 coverage를 명시한다.
9. **검증/시험 분리:** 모델·proxy·threshold 선택은 train/validation만 사용한다. Test 확인 후 정의를 바꾸면 기존 test의 최종 검증 지위를 포기하고 탐색 분석으로 표시한다.
10. **재현 기록:** 실제 run마다 code/data/candidate version·config·seed·결과·실패 이유를 남긴다. Fixture·미실행·실제 결과를 섞지 않는다.

## 8. 위험별 fallback과 결정 시점

| 위험 / 판단 시점 | 책임자 | 즉시 대안 | 유지할 최소 결과 / 주장 제한 |
| --- | --- | --- | --- |
| 실제 경로·권한 없음, **10/23 G0** | Ye Rin + 자료 보유자 | 필요한 파일 경로·전달 방식만 요청; 현재 접근 가능한 자료 감사와 fixture 작업 병행 | 파일 접근을 추정하지 않음; synthetic 성능 보고 금지 |
| AACT·repoDB 또는 필요한 evidence 부재, **10/23~25** | Ye Rin + Jihyeon | 확인된 기존 자료의 최소 필드로 endpoint 가능성 점검; 부족분만 확보 | source 부재·축소 endpoint 명시; association을 임상 라벨로 대체 금지 |
| 과거 snapshot/graph 시간 정보 부족, **10/25 G1** | Ye Rin + Jihyeon, 전원 합의 | A 역사적 평가 → B 최신 고정 graph + 검증된 temporal label → C static ambiguity pilot 순으로 축소 | B는 retrospective temporal-label 한계, C는 temporal 주장 보류 |
| ID mapping·날짜 결측으로 데이터 손실, **10/26~27 G2** | Ye Rin + Jihyeon | 검증된 ID·날짜 subset으로 version 고정, 제외·coverage 표 작성 | 전체 dataset 대표성을 과장하지 않음 |
| N2 필드 또는 구현 미완료, **10/29 G3** | Dongbeen + Seok Hwan | 검증된 pre-cutoff 필드의 단순 weighting/sampling 한 방식으로 축소 | N2 완료가 목표; 실패하면 N0/N1 비교·실패 근거와 N2 계획을 명시, 기여 검증 미완료 표시 |
| GPU·메모리·실행시간 부족, **10/29~30** | Seok Hwan + Chanhyeok | encoder 1개·고정된 유효 subset·작은 설정, 탐색/확장 중단 | N0/N1/N2 통제 유지; seed 부족은 preliminary 명시 |
| 성능 개선 없음 또는 인기 효과만 나타남, **11/02 G4** | Dongbeen + Chanhyeok | 분포·수량 통제와 오류를 확인하고 관측 결과 그대로 보고 | 실패 조건·불확실성 자체를 분석; 유의한 개선 주장 금지 |
| 주요 run 실패·결과 부족, **11/02** | Seok Hwan + 전원 | 완료된 baseline, 데이터 감사·방법·실패 로그로 7개 섹션 작성 | 미실행 셀·남은 검증을 공개; 수치 창작 금지 |
| 핵심 결론에 영향을 주는 누수/지표 오류, **11/03~05** | 관련 책임자 + 전원 | 영향 결과를 철회·격리하고 수정 재실행; 시간이 없으면 해당 주장 제거 | 기존 잘못된 수치를 최종본에 유지하지 않음 |
| 팀원 지연·부재, **매일** | 해당자 + 다음 인계 수신자 | 코드·원고·로그 공유 후 가장 가까운 역할이 최소 작업 인수, 선택 작업 삭제 | 한 사람이 전체 데이터·모델·보고서를 떠안지 않도록 업무량 조정 |

차단은 발견 당일 기록한다. 24시간 내 해결 전망이 없거나 다음 게이트를 위협하면 fallback을 선택한다. 후속 담당자는 입력을 기다리는 동안 인터페이스·fixture·문헌 검토·원고를 진행한다. 범위 변경은 원인·영향·결정자·새 version을 기록한다.

## 9. 담당자별 완료 체크리스트

### Ye Rin Park

- [ ] 화면 파일 후보와 실제 접근 파일을 구분한 manifest·감사 보고를 만들었다.
- [ ] ID 충돌·매핑 손실·시간 결측·역사적 가용성을 정량화했다.
- [ ] Jihyeon과 endpoint, Chanhyeok과 후보/metric 계약을 맞췄다.
- [ ] Train-only feature·split·label 마스킹·누수 검사와 데이터 version을 제공했다.
- [ ] 모델·평가·분석 담당자가 benchmark v1를 실제로 읽을 수 있음을 확인했다.
- [ ] 보고서 데이터 수치·한계·재현 경로를 검토했다.

### Seok Hwan Yoon

- [ ] 기존 코드 재사용 가능성을 확인하고 graph baseline 최소 1개를 고정했다.
- [ ] 공통 데이터와 evaluator를 연결하고 N0/N1/N2 비교를 구현했다.
- [ ] 같은 예산·seed·positive·encoder 조건 및 sampler/loss 차이를 기록했다.
- [ ] 실제 실행 로그·실패 로그·config·환경·score 출력이 보존되어 있다.
- [ ] 최소 대표 비교의 재현 안내와 모델 설명을 제공했다.

### Chanhyeok Park

- [ ] Popularity/degree 추천 기준선을 구현하고 train 시점 통계만 사용했다.
- [ ] 후보·지표·K·동점·zero-positive·분모·coverage 규칙을 고정했다.
- [ ] 손계산 예제로 evaluator를 검증하고 모든 조건에 같은 평가를 적용했다.
- [ ] Seed별 값·평균·완료/미완료 상태가 있는 비교표를 작성했다.
- [ ] 표·본문·run ID가 일치하고 최소 대표 비교를 재현했다.

### Dongbeen Kim

- [ ] N0/N1/N2의 의미·필드·구현 책임·대조군을 문서화했다.
- [ ] Ambiguity proxy를 true negative/미래 정답과 구분했다.
- [ ] Train-only degree·exposure·proxy 사용을 점검했다.
- [ ] Negative 수·weight/loss 규모·인기도 혼입을 통제하거나 제한을 밝혔다.
- [ ] 전체·인기도별·ambiguity 분석과 필요한 핵심 대조 실험을 제공했다.

### Jihyeon Ohk

- [ ] 임상 endpoint·공개 시점·실패 이유·미관측 상태의 해석을 확인했다.
- [ ] 성공/실패/모호 사례의 원출처와 선택 기준을 기록했다.
- [ ] 전원의 related-work 표를 취합하고 novelty 주장을 검증 범위로 제한했다.
- [ ] 전원 원고를 받아 7개 섹션을 연결했다.
- [ ] 임상 과장·인용 누락·미완료 결과 표시를 검토하고 제출 조건을 확인했다.

## 10. 공통 산출물과 내부 완료 체크

권장 저장 구조는 예린 실행 지시서의 계약을 따른다. 기존 저장소 구조가 있으면 대응 경로를 `handoff.md`에 기록한다.

| 패키지 | 필수 내용 | 최종 책임 |
| --- | --- | --- |
| `artifacts/benchmark_v1/` | manifest, audit, schema, protocol, mappings, evidence, graph, pairs, candidates, splits, features, checksums, 검사 로그, handoff | Ye Rin; Jihyeon/Chanhyeok 검토 |
| 실제 저장소의 코드·config·환경 기록 | graph baseline, 추천 baseline, N0/N1/N2, evaluator, 재현 명령 | Seok Hwan·Chanhyeok·Dongbeen |
| `reports/run_registry.csv` | run ID, version, 조건, seed, metric, 상태, 실패 이유 | Seok Hwan 제공, Chanhyeok 취합 |
| `reports/preliminary_results.csv` 및 그림 | 공통 비교, seed·표본 수, 인기도/ambiguity 분석, 사례 근거 | Chanhyeok·Dongbeen·Jihyeon |
| `reports/progress_sections_1_to_7.md` 및 실제 제출본 | 7개 섹션, 출처, 한계, 후속 계획 | 전원 집필, Jihyeon 취합 |
| `reports/blocker_log.md` 및 변경 기록 | 미해결 문제, 담당·의존성, fallback·결정 이유 | 전원 |

**11/05 18:00 내부 완료 확인:**

- [ ] 5명 모두 자기 담당 원고·근거·검토를 완료했다.
- [ ] 7개 섹션이 모두 있으며 `Xxx`·빈 표·출처 없는 주장이 없다. 미실행은 사유와 계획으로 표시했다.
- [ ] 데이터/후보/코드 version과 결과표가 일치한다.
- [ ] N0/N1/N2 비교의 완료 여부와 통제·seed·제한이 정확하게 표시되어 있다.
- [ ] Strict temporal, temporal-label, static pilot 중 실제 달성 수준을 명시했다.
- [ ] 주요 표 하나를 다른 팀원이 재현하거나 재현 불가 원인을 기록했다.
- [ ] Related-work 차이는 원문에 근거하며, novelty·성능·임상 효능을 과장하지 않았다.
- [ ] 공식 제출 시각·형식·제출 담당·백업 담당을 확인했다.
- [ ] 최종본·재현 안내·공유 위치·checksum/version을 전원이 확인했다.

**11/06~08 버퍼 운영:** 새 기능·대규모 실험을 추가하지 않는다. 오탈자, 형식, 파일 누락, 재현 결함, 결론에 영향을 주는 오류만 수정한다. 수정 시 최종본 version과 영향받은 결과를 갱신한다. 가능하면 11/07까지 제출하고, 11/08에는 공식 마감 전에 수신 확인과 최종 파일 보관까지 마친다.

## 11. 매일 공유할 상태 양식

```markdown
### YYYY-MM-DD | 이름
- 완료: 산출물 경로 / version / 실제 검증 근거
- 다음: 내일 끝낼 구체적 작업
- 입력 필요: 누구에게 / 무엇을 / 언제까지 / 없을 때 영향
- 차단·대안: 문제 / fallback / 결정 필요 시점
- 보고서 반영: [섹션 번호] / 표·그림·출처 / 제한
```

인계가 있는 날에는 짧은 동기화 시간을 갖고, 다음 담당자가 작업을 시작할 수 있는지 확인한다. 상태 보고는 “진행 중” 대신 실제 파일·로그·결정에 연결한다. 이 문서 자체는 메시지 전송, 서버 접근, 일정 등록을 수행하지 않는다.
