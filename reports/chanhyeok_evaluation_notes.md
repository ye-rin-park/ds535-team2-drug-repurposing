# Chanhyeok 평가 규칙 검토·보고서 인계 초안

> 아래는 10/26 당시 기록이다. 이후 v1.1 패키지를 실제로 수령했고, 10/30 회의 기록을 확인했다.
> 현행 코드·실행 결과·남은 결정을 볼 때는 [2026-11-01 기록](status/2026-11-01_chanhyeok.md)을 우선한다.

작성일: 2026-10-26 KST. 저장소 문서·계산 코드·evaluator를 대조한 검토이며, 카카오톡에서의 팀 합의를 확인하거나 대신 선언한 기록은 아니다.

## 1. 확인 범위와 결론

- 원격 `main`과 로컬 `main`의 최신 SHA는 `7c8e6e85257bebe335d2cd9f73c0d64155f10ea9`로 같았다. 현재 원격 protocol은 DRAFT이며 결정 1~10의 결정란이 비어 있다.
- `docs/team_timeline.md`, `docs/protocol_v1.md`, `artifacts/benchmark_v1/g1_options.md/.json`, `scripts/g1_options.py`, `evaluation/`을 대조했다.
- 평가기의 filtered ranking, binary relevance, K=10/20/50, 질병 macro, warm/cold 분리는 현재 제안과 일치한다. 동점·후보 밖 정답 분모 등 미정 부분은 구현 제안으로 명시했다. HTML 검토 후 인계 검사까지 포함하여 fixture 테스트 56개가 통과한 상태다.
- 실제 candidates/splits 및 graph scores는 현재 체크아웃에 없다. 10/27 데이터 인계는 예정일이며, 도착·schema 일치·누수 검사 통과를 보장하지 않는다.
- 실데이터 평가를 기다리는 동안 할 일인 규칙 설명, 평가 방법 원고, 관련연구 검토 초안을 아래에 준비했다. 구현 코드는 아직 로컬 브랜치에 있으며 팀 공유/PR 및 담당자 리뷰는 별도 남아 있다.

## 2. 규칙 검토안과 이유

| 항목 | 검토안 | 이유와 적용 범위 |
| --- | --- | --- |
| 주 예측 대상 | 질병별로 나중에 처음 임상에 진입하는 약물의 순위 | 임상 효능·승인 성공과 구분한다. 실패한 임상시험도 진입 endpoint에서는 positive일 수 있다 |
| 시간 구간 | train ≤2020-12-31, validation 2021-01-01~2022-12-31, test 2023-01-01~2026-09-30 제안 유지 | 결과를 본 뒤 cutoff를 유리하게 바꾸지 않는다. 날짜 없는 train 가정은 아래와 같이 별도 표시 |
| 후보 | C2를 주 비교에 사용하고 모든 모델/조건에 같은 쌍 적용 | 약물 재창출 범위를 고정한다. C1 비교는 별도 민감도 분석. C2 선택의 근거를 test coverage가 높다는 점만으로 정하지 않는다 |
| 기존 정답 제외 | validation: train 정답 제외 / test: train+validation 정답 제외 | 이미 알려진 적응증을 추천해서 새 적응증 예측 점수를 얻지 않게 한다 |
| 지표 | Recall@10/20/50, NDCG@10/20/50, 보조 MRR | Recall은 얼마나 찾았는지, NDCG는 높은 순위에 배치했는지, MRR은 첫 정답까지 얼마나 내려가는지 측정 |
| 평균 | 질병별 같은 비중의 macro. warm/cold 별도 | 정답이 많은 일부 질병이 전체 결과를 지배하지 않도록 한다 |
| 동점·작은 후보집합 | score 내림차순 → 문자열 drug ID 사전순. K는 후보 수까지만 | 행 순서·실행마다 결과가 바뀌지 않는다. ID 순서 자체의 효과는 있으므로 동점 수를 함께 보고 |
| 분모·평가 불가 | 후보 안 정답 기준 Recall/NDCG. 후보 안 정답이 0인 질병은 macro 제외 | 전체 구간 정답 중 후보 밖으로 빠진 수와 제외 질병 수를 함께 공개해야 한다 |
| 비교 | popularity/random과 동일 encoder의 N0/N1/N2, seeds 0/1/2 | N0/N1/N2는 학습 negative 처리 차이이며 평가 후보를 바꾸는 조건이 아니다. 모델·예산 등은 config로 별도 확인 |

### 날짜 없는 근거와 C2: 반드시 남길 가정

`scripts/g1_options.py`는 `train = pk[(first_any <= cutoff) | undated]`로 train을 만들고,
그 약물의 합집합으로 C2 크기를 계산한다. 따라서 **2,848개는 날짜 없는 쌍을 과거 known positive로 간주하는 결정 4의 가정을 포함한 값**이다.
날짜 없는 약물 중 dated train 근거도 있는 비율, undated-only 약물 수는 현재 집계 파일에 없어 재계산 전 알 수 없다.

권고: 현재 초안대로 날짜 없는 쌍을 포함한다면 `unknown_time` 등 플래그와 포함 사유를 handoff에 보존하고,
관련 라벨·특성의 cutoff 준수 검사를 자동으로 pass 처리하지 않는다. 실제 날짜가 확인된 pre-cutoff 근거와 가정에 의한 train 편입을 구분한다.
이 가정은 후보 eligibility뿐 아니라 popularity degree와 warm/cold 구분에도 영향을 준다.
날짜 없는 쌍 제외 실험을 한다면 train 통계·후보·coverage를 어떻게 다시 만들지 별도 version에 기록한다.
이 제안은 팀이 이미 동의했다는 의미가 아니며, 결정 4/6 담당자에게 확인할 구체적인 쟁점이다.

그 외 고정 PrimeKG에는 관계별 날짜가 없고 trialStartDate는 공개일이 아니므로, 본 설계를 strict prospective라고 표현하지 않는다.
코드가 train 파일만 읽는다는 사실과 train의 모든 정보가 실제 당시 알려져 있었다는 주장은 다르다.

## 3. 27일까지 기다려도 되는 일과 남은 일

| 시점 | 할 일 | 입력/현재 준비 상태 |
| --- | --- | --- |
| 지금 | 규칙·input schema·코드 공유, 평가 제안에 대한 팀 확인 | 코드·테스트·설명·공유 문구 준비. 아직 외부 전송/PR 없음 |
| 지금 | 보고서 [5] 평가 방법 및 related-work 기여 | 아래 초안 준비. 팀 양식에 맞춰 Jihyeon에게 인계할 수 있음 |
| 10/27 오전~15:00 | rc 파일 로드 및 validation baseline 실행, 성공/실패 로그 공유 | Ye Rin의 candidates/splits, 필요 시 pairs, handoff 필요 |
| 10/27 저녁~23:59 | v1으로 같은 절차 재검증, score schema 연결 확인 | v1 version/checksum, Seok Hwan의 score 예제 필요 |
| 10/28–29 | N0/N1/N2 결과 평가, 조건·분모·seed 일치 확인, 10/29 22:00 현황 1쪽 | 실제 scores/config 필요. N2가 미실행이면 그대로 표시 |
| 10/30 | 첫 비교표 설명 | popularity vs graph 및 N0/N1/N2, 완료 범위와 한계 |
| 11/02 18:00 | [5] 확정 지표, [6] 실제 비교표 및 결과 해석 인계 | 실제 run만 사용. 표·본문·run ID 연결 |
| 11/03–05 | 대표 비교 재현, 다른 담당자의 산출물 교차 검토, 최종 수치 확인 | 공통 책임 포함. 11/05 18:00 내부 완료 |

지금 새 encoder·추가 sampler를 찬혁이 따로 만들 필요는 없다. 모델 학습은 Seok Hwan,
N1/N2 및 인기도 bin 정의는 Dongbeen의 담당이다. 찬혁은 받은 점수를 동일한 규칙으로 평가하고 결과를 재현 가능하게 연결한다.
인기도 구간별 성능·표본 수는 Dongbeen의 bin 정의를 받아 연결해야 하며 아직 완료되지 않았다.

팀 공유 문구 초안(전송하지 않음):

> 평가기와 popularity/random 기준선, 데이터 인계 점검 명령 구현했고 fixture 테스트 56개 통과했습니다. C2 전체 후보에 동일한 filtered Recall/NDCG@10·20·50, MRR을 적용하고 후보 밖 정답·제외 질병은 coverage로 별도 보고하는 안입니다. 동점은 drug ID 사전순, 정답 0개 질병은 macro 제외입니다. C2 2,848개에는 날짜 없는 근거를 train known으로 가정한 부분이 있어 결정 4/6과 unknown-time 플래그를 함께 확인하고 싶습니다. 27일 rc/v1의 후보·split·version·checksum을 받으면 입력 검사와 validation baseline부터 실행하고, 모델 score 형식도 맞추겠습니다.

## 4. 보고서 [5] 평가 방법 원고 초안

아래는 현재 구현과 제안된 protocol의 설명이다. 팀 동결 후 버전·결정된 시간 구간을 확인하여 제출본에 반영한다.

본 연구는 질병을 질의로, 고정된 후보 약물을 추천 대상으로 하는 순위 평가를 사용한다. 학습 negative의 처리 방식인 N0, N1, N2에 대해 평가 후보와 라벨을 동일하게 유지한다. Validation 평가에서는 train에서 관측된 positive를, test 평가에서는 train 및 validation에서 관측된 positive를 해당 질병의 후보 순위에서 제외한다. 모델과 처리 방식의 선택에는 validation을 사용하며 test 결과를 사용해 설정을 선택하지 않는다.

주 지표는 binary relevance 기반 Recall@K와 NDCG@K이며 K는 10, 20, 50이다. 보조 지표 MRR은 첫 positive 순위의 역수를 전체 순위에서 계산한다. Recall의 분모는 각 질병의 고정 후보집합 안에 있는 평가 구간 positive 수이다. NDCG의 ideal ranking 길이는 K, 후보 안 positive 수, 필터 후 후보 수 중 최솟값이다. 점수가 같으면 문자열 drug ID의 사전순으로 순서를 결정하고, K보다 후보가 적으면 존재하는 후보까지 평가한다.

후보 안 positive가 하나 이상인 질병에 동일한 가중치를 부여하여 macro 평균을 계산한다. 구간 positive가 전혀 없는 질병과 구간 positive가 모두 후보 밖인 질병을 구분하여 집계하며 두 집단 모두 macro에서 제외한다. 후보 밖 positive 수, positive coverage, disease coverage 및 필터 전후 후보 수를 지표와 함께 보고한다. Train positive가 있는 warm 질병과 없는 cold 질병의 성능도 따로 계산한다. 현재 cold 구분은 라벨 이력 기준이며 새로운 graph 노드에 대한 inductive 평가를 뜻하지 않는다.

비교 기준선은 약물별 train positive 질병 수를 점수로 하는 popularity와 seed 기반 random이다. Popularity의 입력은 명시적으로 분리한 train positive 파일이며 held-out 라벨을 참조하지 않는다. 단, 날짜 없는 근거를 train에 포함하는 경우 해당 degree는 그 가정을 포함한다. 모델 조건의 결과는 seed별 값 및 평균으로 제시하고, 2개 이상의 유효 값이 있을 때 표본 표준편차를 계산한다. 단일 seed와 누락된 seed는 예비/미완료 상태로 표시하며, 결정적인 popularity의 반복을 독립적인 불확실성 근거로 해석하지 않는다.

평가는 관측된 임상 진입 라벨에 대한 순위 성능을 측정한다. Unlabeled는 확정된 true negative가 아니며 높은 순위 성능이 약물의 임상적 효능을 입증하지 않는다. PrimeKG의 관계별 시점과 일부 라벨의 과거 가용성을 확인할 수 없는 한계 때문에 결과는 retrospective temporal-label 평가로 해석한다.

## 5. 관련연구 검토표 초안 — 찬혁 기여분

확인일: 2026-10-26. 전체 문헌조사나 novelty 입증 완료를 뜻하지 않는다. 주장과 확인 범위를 구분했다.

| 연구 | 원문에서 확인한 내용 | 우리 설계에 반영할 점 / 차이 | 확인 범위 |
| --- | --- | --- | --- |
| Walid Krichene & Steffen Rendle, *On Sampled Metrics for Item Recommendation*, KDD 2020 | 일부 후보만 샘플링해 계산한 순위 지표는 전체 후보 평가의 모델 간 우열을 유지하지 않을 수 있다 | 고정 C2 내부에서는 평가 후보를 추가로 샘플링하지 않는다. N0/N1/N2 학습 sampling과 평가 sampling을 구분한다. 이는 우리 C2 선택이나 불완전 라벨의 편향까지 해결한다는 근거는 아니다 | [저자 소속기관의 초록](https://research.google/pubs/on-sampled-metrics-for-item-recommendation/) 및 [IJCAI 2021 확장초록 §1–3·5](https://ijcai.org/proceedings/2021/651). KDD 전체 PDF 직접 열람은 접근 제한으로 미완료 |
| Kexin Huang et al., *A foundation model for clinician-centered drug repurposing*, Nature Medicine 30, 3601–3613 (2024), DOI 10.1038/s41591-024-03233-x | TxGNN은 KG 기반 약물 적응증/금기 예측을 다루며, 무작위 pair holdout 및 질병/질병군 holdout 평가를 제시한다. 주 비교에는 AUPRC를 사용한다 | 우리 초안은 시간으로 구분한 최초 임상 진입 라벨, 동일 후보의 Top-K 순위와 negative 처리의 통제 비교를 중심에 둔다. 라벨·분할·지표가 달라 논문 성능 수치와 직접 우열 비교하지 않는다. TxGNN의 zero-shot 설정과 우리의 train-positive 유무에 따른 cold 분리를 같다고 쓰지 않는다 | [원문](https://www.nature.com/articles/s41591-024-03233-x): Abstract, Results의 Treatment matching and zero-shot drug repurposing / Zero-shot drug-repurposing evaluation across disease areas. Supplement 전체 재현은 미실행 |

위 차이 설명은 인용한 원문과 우리 protocol을 대조한 해석이다. “최초”, “기존 연구가 다루지 않았다”, “성능 개선”이라는 주장은 현재 근거만으로 쓰지 않는다.

## 6. 보고서 [6] 현재 상태

실데이터 성능: **미실행 — benchmark 후보·split 및 모델 score 인계 대기**.
Fixture 지표는 이 섹션의 실험 결과로 사용하지 않는다. 실제 run 도착 후 공통 후보·라벨 hash를 확인하고,
seed별 값·평균·편차, 평가 질병 수, positive/disease coverage, warm/cold, run ID 및 제한을 표와 함께 인계한다.

## 7. 사용자 제공 HTML 2건 검토 (2026-10-26)

검토한 원본은 사용자의 Downloads에 있는 `Team 2 데이터 점검 브리핑.html`, `Team 2 실행 타임라인.html`이다.
원본 파일은 변경하지 않았다. 타임라인은 자바스크립트의 `DATA`에 일정이 들어 있어 본문의 빈 틀뿐 아니라 해당 JSON 데이터까지 읽어 대조했다.

| 자료 | SHA-256 | 대조 결과 |
| --- | --- | --- |
| 데이터 점검 브리핑 HTML | `cb0e7704437b9e198e160b39947044a17a218f5cf5e75023c72e571ee26abe50` | 결정 6·9, tie/zero-positive/작은 후보집합, evaluator 입력 형식 확인이 찬혁에게 요청됨. 기존 구현 및 검토 메모가 대응함 |
| 실행 타임라인 HTML | `cc97831778b71d869c78063058db2e27001018c347ebe8f73690e14318bd9c91` | 15개 날짜/기간 중 찬혁 작업 18개와 찬혁/전원 관련 요청 17개 모두 `docs/team_timeline.md`에서 동일 문구 확인 |

브리핑의 32,042쌍, test 2,815쌍/838질병, C2 약 2,848개, 인기도 상위 10% 약물에 해당하는 test 비율 약 54%는
기존 집계 파일과 일치한다. 원자료를 새로 계산한 것은 아니다. C2 숫자의 undated 가정은 2절의 검토가 여전히 적용된다.
“서버에 데이터 확보 완료”는 현재 로컬에 완성된 candidates/splits가 있다는 뜻이 아니며, 실제 rc/v1 인계는 10/27 일정이다.

이번 검토로 보완한 작업:

- `evaluation/checks.py`와 `check-inputs` 명령 추가: 파일 로드·schema·중복·split 충돌·val/test 평가 가능 여부·후보 coverage, 선택적인 모델 score 일치 여부를 검사한다.
- 성공/실패 사유와 입력 hash를 JSON/Markdown으로 보존한다. 날짜 검증·graph 마스킹·protocol 동결 등 수행하지 않은 검사를 pass로 표시하지 않는다.
- `tests/test_evaluation_checks.py`에 누락/손상 파일, 빈 split, 전부 후보 밖인 정답, 잘못된 version, 누락 score, pair_id 매핑 및 실패 로그 저장을 검증했다. 전체 56개 테스트 통과.
- 27일 데이터 수령 후 쓸 명령을 `evaluation/README.md`에 추가했다.

일정상 놓치면 안 되는 응답은 **10/26 18:00 결정안 확인**, **매일 22:00 일일 상태 공유**, **10/27 15:00 rc 로드 결과**, **10/27 23:59 v1 실행 확인**이다.
문서에 적힌 기한은 팀 계획이며 메시지 전송이나 자동 알림이 설정되었다는 의미는 아니다. 준비된 상태 문서·공유 문구는 아직 외부로 전송하지 않았다.
개인 가용 시간과 공식 제출 시각·형식은 문서만으로 알 수 없어 대리로 확정하지 않았다.
