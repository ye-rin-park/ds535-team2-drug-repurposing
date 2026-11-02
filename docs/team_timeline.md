# Team 2 실행 타임라인 (10/23 ~ 11/08)

> 2026-11-01 카카오톡 기록 확인: 10/30 17:54 안내에 따르면 Progress report 제출은 **11/8**,
> 별도 추가 미팅 없이 카톡으로 의견을 나누며 공동 Google Docs에 작성한다.
> 아래 11/02·11/05는 기존 내부 준비 목표이며 제출 마감과 구분한다.
> 최신 평가 담당 상태는 [11/01 기록](../reports/status/2026-11-01_chanhyeok.md) 참고.

기준: KST · 공식 미팅은 10/30(금) 오프라인 미팅 한 번, 그 외에는 카카오톡으로 소통 · 웹 보기(팀원별 필터): https://claude.ai/artifact/VmGkRdSSijXfPkqRMPXTi8

> 날짜별 담당 작업은 팀 합의가 필요한 제안 일정이다. 변경되면 이 문서와 웹 페이지를 함께 갱신한다.
>
> 단계 이름은 원래 팀 일정표의 G0~G5와 같다: 데이터 점검 완료(G0) · 실험 규칙 확정(G1) · 데이터 전달(G2) · 실험 연결 확인(G3) · 중간 결과 확정(G4) · 내부 완료(G5).

## 핵심 날짜

| 날짜 | 단계 | 내용 |
| --- | --- | --- |
| 10/23 (금) | 데이터 점검 완료 | 데이터 점검 결과 공유, 협업 환경 합류 |
| 10/25 (일) | 의견 마감 23:59 | 각자 확인할 것과 결정 1~10 의견을 카카오톡에 남기는 마감일 (회의 없음) |
| 10/26 (월) | 실험 규칙 확정 | 의견 취합 → protocol 동결, 이어서 benchmark 후보본(rc) 생성 |
| 10/27 (화) | 데이터 전달 | benchmark rc 공유(오전) → v1 인계(저녁) |
| 10/29 (목) | 실험 연결 확인 | 비교 실행 연결 확인 + 오프라인 미팅 준비 |
| 10/30 (금) | 오프라인 미팅 | 첫 비교 결과 검토, 데이터 동결, 11/02 중간 결과까지 계획 확정 |
| 11/02 (월) | 중간 결과 확정 | 예비 결과 동결, 7개 섹션 초안 완성 |
| 11/05 (목) | 내부 완료 18:00 | 내부 완료 |
| 11/06–08 (금–일) | 제출 | 버퍼: 오류 수정과 제출만 (새 실험·새 범위 추가 없음) |

## 용어

- N0 · N1 · N2: 모델 학습 때 "정답이 아닌 쌍(negative)"을 고르는 방식 3가지. N = Negative. 모델·정답·후보·학습량은 같고 고르는 방식만 다르다.
- N0 (기준선): 임상 근거가 없는 쌍 중 무작위로 고른다.
- N1 (인기도 통제): N0와 같은 개수를, 약물 인기도(학습 데이터의 적응증 수) 분포를 맞춰 고른다.
- N2 (핵심 가설): 나중에 정답일 수도 있는 모호한 쌍(ambiguous negative)은 덜 고르거나 가중치를 낮춘다. 모호함의 기준(ambiguity proxy)은 cutoff 이전 정보로만 정한다.
- 결정 1~10: `docs/protocol_v1.md` 결정 요약표의 번호. 의견은 10/25(일) 23:59까지 카카오톡으로, 확정은 10/26(월).
- rc / v1: benchmark 데이터의 후보본(release candidate)과 첫 정식 버전.

## 소통 규칙 (카카오톡)

1. 10/30 오프라인 미팅이 유일한 공식 미팅이다. 그 전에는 따로 회의를 잡지 않고 카카오톡으로 소통한다.
2. 카카오톡에서 정한 내용은 GitHub 문서(`docs/protocol_v1.md` 등)에 옮겨 적어야 확정이다. 대화방 메시지는 나중에 찾기 어렵다.
3. 매일 22:00까지 일일 상태를 공유한다: 완료(파일/run 경로) · 다음 · 입력 필요(누구에게/언제까지) · 차단·대안.
4. 인계를 받으면 '받음'이 아니라 로드·실행 성공 로그 또는 구체적 실패 로그로 답한다.
5. 요청에는 기한을 붙이고, 기한까지 답이 없으면 요청자가 프로토콜의 제안안으로 진행하고 그 사실을 기록한다.
6. 차단은 발견 당일 `reports/blocker_log.md`에 기록하고, 24시간 안에 해결 전망이 없으면 fallback을 적용한다.
7. 코드는 각자 브랜치 → PR → 관련 담당자 리뷰 → 작성자 병합. 다른 사람 인터페이스를 바꾸면 그 사람을 리뷰어로 지정한다.

## 10/23 (금) · 카톡 · **데이터 점검 완료**

**목표:** 데이터 점검 결과 공유, 협업 환경 합류

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 데이터 점검 보고서·protocol 초안·브리핑 공유 (완료)<br>GitHub 초대 수락 확인 |
| Seok Hwan | 브리핑·protocol 초안 읽기<br>저장소 clone, 환경 확인 (`pytest -q`)<br>기존 graph 모델 코드 재사용 가능성 점검 |
| Chanhyeok | 브리핑·protocol 초안 읽기<br>기존 ranking/metric 코드 점검 |
| Dongbeen | 브리핑·protocol 초안 읽기<br>기존 negative 처리 방식 점검 |
| Jihyeon | 브리핑·protocol 초안 읽기<br>endpoint 판정 기준 초안 시작 |

**요청·확인**

- Seok Hwan, Jihyeon → Ye Rin: GitHub 저장소 초대 수락 (초대는 10/23 발송됨) (기한 10/24)
- Ye Rin → 전원: 각자 가용 시간(10/24~11/05)과 공식 제출 시각·형식 확인 (기한 10/24)

## 10/24 (토) · 카톡

**목표:** protocol 결정 항목 검토 (의견 마감은 10/25 일 23:59)

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 결정과 무관한 코드 작성: `entity_map`, `evidence` 테이블 생성<br>카카오톡에 들어온 의견을 protocol 초안에 정리 |
| Seok Hwan | synthetic fixture로 loader·forward 동작 확인<br>결정 7·10 의견 준비 |
| Chanhyeok | evaluator 뼈대 + 손계산 테스트 (tie, positive 0개 질병, 후보 < K)<br>결정 6·9 의견 준비 |
| Dongbeen | N0/N1/N2 명세 초안, degree bin 기준 제안<br>N2 proxy 후보 중 하나 선택 |
| Jihyeon | 결정 2·8 의견 준비, `documented_failure` 정의 검토<br>related work 검토표 양식 공유 |

**요청·확인**

- Dongbeen → Jihyeon: N2 proxy 후보의 임상적 타당성 확인 (기한 10/25 18:00)
- Chanhyeok → Ye Rin: 후보·split 파일에 필요한 열 목록 (기한 10/25)

## 10/25 (일) · 카톡 · **의견 마감 23:59**

**목표:** 각자 확인할 것과 결정 1~10 의견을 카카오톡에 남기는 마감일 (회의 없음)

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 결정 1·3·5·7 의견, 들어온 의견을 protocol 초안에 계속 반영<br>`entity_map`, `evidence` 코드 마무리 |
| Seok Hwan | 결정 7·10 의견 카카오톡에 남기기 |
| Chanhyeok | 결정 6·9 의견, 동점·positive 0개 질병·후보 < K 처리 규칙 제안 |
| Dongbeen | N0/N1/N2 정의 검토 의견, N2 proxy 선택안 |
| Jihyeon | 결정 2·8 의견, `documented_failure` 정의 의견 |

**요청·확인**

- 전원 → Ye Rin: 브리핑의 '각자 확인해 주실 것'과 결정 1~10 의견을 카카오톡에 남기기 (기한 10/25 23:59)

## 10/26 (월) · 카톡 · **실험 규칙 확정**

**목표:** 의견 취합 → protocol 동결, 이어서 benchmark 후보본(rc) 생성

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 오전: 의견으로 결정안 정리, 카카오톡에 요약 공유<br>18:00까지 이의가 없으면 `protocol_v1.md` 동결 (이의는 결정자가 카카오톡으로 결론, 안 되면 제안안으로 진행하고 기록)<br>`pairs`, `splits`, `candidates`, `graph_train` 생성 시작 |
| Seok Hwan | 결정안 확인, 확정 schema로 모델 연결 (fixture로 N0 작은 실행) |
| Chanhyeok | 결정안 확인, popularity baseline 코드 준비 |
| Dongbeen | 결정안 확인, N1 구현, train-only 특성인지 점검 |
| Jihyeon | 결정안 확인, 매핑·근거 표본 교차 검토 (예: 무작위 50쌍) |

**요청·확인**

- Ye Rin → 전원: 카카오톡 결정안 요약에 확인 또는 이의 (이의는 사유와 함께) (기한 10/26 18:00)
- Jihyeon → Ye Rin: 표본 검토에서 나온 매핑·날짜 오류 목록 (기한 10/27 오전)

## 10/27 (화) · 카톡 · **데이터 전달**

**목표:** benchmark rc 공유(오전) → v1 인계(저녁)

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 오전: 누수 검사 후 benchmark_v1-rc 공유<br>저녁: benchmark v1 + checksum + `dataset_stats` + `handoff.md` 공유<br>이후 데이터 변경은 version으로만 |
| Seok Hwan | rc로 N0 작은 실행 → v1로 학습·score 최소 실행 |
| Chanhyeok | rc로 popularity baseline 실행, evaluator v1 |
| Dongbeen | N0/N1/N2 interface를 Seok Hwan에게 전달, 인기도 구간 정의 전달 |
| Jihyeon | 임상 규칙·제외 사유 검토 확인 |

**요청·확인**

- Ye Rin → Seok Hwan, Chanhyeok, Dongbeen: rc 로드 결과 (성공 로그 또는 실패 로그) (기한 10/27 15:00)
- Ye Rin → Seok Hwan, Chanhyeok, Dongbeen: v1 로드·실행 성공 확인 (데이터 전달 완료 조건) (기한 10/27 23:59)
- Seok Hwan → Chanhyeok: score 파일 형식 맞춰보기 (`disease_id, drug_id, score`) (기한 10/27)
- Ye Rin → Dongbeen: `train_pair_features`에 필요한 특성 목록 (기한 10/27)

## 10/28 (수) · 카톡

**목표:** N0/N1/N2 학습 연결

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 인계 후 발견된 split·매핑 이슈 수정 (version 기록)<br>`train_pair_features` 생성 (N2 proxy 입력) |
| Seok Hwan | N0·N1 실행, N2 sampler/loss 통합 |
| Chanhyeok | 같은 후보 기준 결과표 자동 취합 |
| Dongbeen | N2 작은 실행, negative 수·degree 통제 확인 |
| Jihyeon | 대표 사례 추적, 보고서 [1]·[2] 초안 취합 시작 |

**요청·확인**

- Seok Hwan → Chanhyeok: N0/N1 run의 score 출력 전달 (기한 10/28 22:00)
- Dongbeen → Seok Hwan: N2 sampler 코드 PR (리뷰어: Seok Hwan, Jihyeon) (기한 10/28)

## 10/29 (목) · 카톡 · **실험 연결 확인**

**목표:** 비교 실행 연결 확인 + 오프라인 미팅 준비

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 세 조건의 data hash·시간 규칙 준수 점검<br>미팅용 데이터 현황 1쪽 |
| Seok Hwan | N0/N1/N2가 같은 후보·예산으로 돌아가는지 확인<br>미팅용 모델·실행 현황 1쪽 |
| Chanhyeok | 세 조건에 같은 evaluator·분모·후보 적용 확인<br>첫 비교표 초안 |
| Dongbeen | sampled negative 분포·loss 규모 확인<br>N2 진행 현황과 fallback 필요 여부 |
| Jihyeon | related work 표에서 근거 없는 주장 제거<br>미팅 안건 취합 |

**요청·확인**

- Jihyeon → 전원: 10/30 미팅 안건·현황 1쪽을 카카오톡에 제출 (기한 10/29 22:00)
- Ye Rin → 전원: 실험 연결 확인 결과 공유 (실행 가능 / 재현 가능한 실패와 축소 결정) (기한 10/29 22:00)

## 10/30 (금) · 오프라인 미팅 · **오프라인 미팅**

**목표:** 첫 비교 결과 검토, 데이터 동결, 11/02 중간 결과까지 계획 확정

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 본실험 데이터 동결 선언 (version·hash)<br>데이터 통계·누수 표 확정 |
| Seok Hwan | seed 반복 계획, 자원 사용량 보고 |
| Chanhyeok | 첫 공통 비교표 발표 (popularity vs graph, N0/N1/N2) |
| Dongbeen | 인기도별 성능·proxy-degree 연관 초기 분석 |
| Jihyeon | 사례 선정 기준 확정, 보고서 7개 섹션 담당 재확인 |

**미팅 안건**

- 실험 연결 확인 결과: N0/N1/N2 비교가 같은 조건에서 돌아갔는가
- N2 유지 또는 fallback (가장 단순한 proxy로 축소) 결정
- 데이터 동결 확인, 이후 변경 규칙
- seed 수·추가 실험 범위 (확장 실험은 핵심 비교 이후)
- 보고서 섹션별 담당·11/02 마감 확인, 교차 검토 짝 확정

**요청·확인**

- Ye Rin → 전원: 미팅 결정 사항 정리본 공유 (기한 10/30 22:00)

## 10/31 (토) · 카톡

**목표:** 필요한 결과만 보완

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 사후 진단용 자료 준비 (sampled negative ∩ 미래 positive, 실험과 분리) |
| Seok Hwan | 남은 seed, 꼭 필요한 수정 재실행 |
| Chanhyeok | 평균·seed별 값·coverage 정리 |
| Dongbeen | 핵심 대조 실험 1개 (동일 negative 수 대조 등) |
| Jihyeon | 문헌과 우리 설계의 차이표 정리 |

**요청·확인**

- Seok Hwan → Chanhyeok: 완료된 run을 `run_registry.csv`에 기록 (기한 10/31 22:00)

## 11/01 (일) · 카톡

**목표:** 섹션별 원고 작성

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 사후 진단 결과, 데이터 한계 원고 |
| Seok Hwan | 모델·config·학습 한계 원고 |
| Chanhyeok | 표·그림, 재현 실행 안내 초안 |
| Dongbeen | ambiguity·인기도 분석과 해석 원고 |
| Jihyeon | 7개 섹션 연결, 결과 없는 주장 점검 |

**요청·확인**

- Jihyeon → 전원: 섹션 원고와 근거(파일·run ID) 제출 예고 (기한 11/02 18:00)

## 11/02 (월) · 카톡 · **중간 결과 확정**

**목표:** 예비 결과 동결, 7개 섹션 초안 완성

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | [5] Experimental setup 최종 초안<br>[1]·[2]·[4]·[6]에 들어갈 데이터 근거 인계 |
| Seok Hwan | [4] 모델 설명, [6] run 로그 인계 |
| Chanhyeok | [5] 지표, [6] 비교표 인계 |
| Dongbeen | [2]·[4] 핵심 방법, [6] 통제 분석 인계 |
| Jihyeon | [3] 문헌표, 사례, [7] 계획 작성<br>전체 취합 → 통합본 v0 |

**요청·확인**

- 전원 → Jihyeon: 담당 섹션 원고 + 근거 제출 (기한 11/02 18:00)

## 11/03 (화) · 카톡

**목표:** 교차 검토

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | split·날짜·출처 관련 주장 검토 |
| Seok Hwan | evaluator 입력·모델 설명 검토 |
| Chanhyeok | 주요 비교 1개 재현, 표와 본문 수치 대조 |
| Dongbeen | N2 효과가 인기도·negative 수로 설명되는지 검토 |
| Jihyeon | 임상 해석·novelty 과장·인용 누락 검토<br>통합본 v1 + 수정 목록 (담당·기한 포함) |

**요청·확인**

- Jihyeon → 전원: 수정 목록 항목별 반영 (기한 11/04 18:00)

## 11/04 (수) · 카톡

**목표:** 수정과 리허설

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 재현 절차·데이터 한계 수정 |
| Seok Hwan | 실패 재현·필수 버그 수정, 환경 정리 |
| Chanhyeok | 표·그림과 run 연결 수정 |
| Dongbeen | 통제·불확실성 설명 수정 |
| Jihyeon | 통합본 v2, 발표 원고, 리허설 진행 (방식은 10/30 미팅에서 정함) |

**요청·확인**

- Jihyeon → 전원: 리허설 참석 (방식·시간은 10/30 미팅에서 정함) (기한 11/04)

## 11/05 (목) · 카톡 · **내부 완료 18:00**

**목표:** 내부 완료

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 데이터·재현 패키지 최종 확인 |
| Seok Hwan | 코드·config·log 최종 확인 |
| Chanhyeok | 최종 표·지표·원고 수치 확인 |
| Dongbeen | 방법·대조 실험·한계 최종 확인 |
| Jihyeon | 7개 섹션·인용·제출 형식 확인, 전원 확인 취합<br>제출 담당·백업 담당 확정 |

**요청·확인**

- Jihyeon → 전원: 최종본 확인 응답 (기한 11/05 18:00)

## 11/06–08 (금–일) · 버퍼 · **제출**

**목표:** 버퍼: 오류 수정과 제출만 (새 실험·새 범위 추가 없음)

| 팀원 | 할 일 |
| --- | --- |
| Ye Rin | 데이터 설명 오류 대응, 패키지 경로 재확인 |
| Seok Hwan | 필수 오류 수정, 실행 안내 유효성 확인 |
| Chanhyeok | 결과표·형식·링크 최종 점검 |
| Dongbeen | 주장-근거 최종 대조 |
| Jihyeon | 가능하면 11/07까지 제출, 수신 확인 공유, 최종 version 보관 |
