# Evaluation protocol — finalized by Chanhyeok Park, 2026-11-01

**결정 ID: `evaluation-2026-11-01` · 평가 담당: Chanhyeok Park · 상태: 평가 규칙 확정**

사용자의 11/01 확정 지시에 따라 기록한다. 수령한 protocol v1.1 결정 9가 CH에게 맡긴
평가 예외 처리를 확정하며, 10/29 CH 제안의 후보 안 정답 분모·사전순 동점 규칙을 대체한다.
원본 [10/27 수령본](../artifacts/benchmark_v1/protocol_v1.1_received.md)은 과거 기록으로 보존한다.
기존 기준선과 임시 AUROC 결과를 확인한 뒤의 결정이므로 사전등록이나 결과를 보기 전 동결로 표현하지 않는다.
이전 제안과의 규칙 민감도 비교는 사후 **탐색 분석**으로 표시한다. 최종 규칙의 수학은 이미 실행한 RC 기준선과 같다.

## 1. 공통 순위 평가 규칙

| 항목 | 확정 규칙 |
| --- | --- |
| 주 평가 | disease → drug, binary observed clinical-entry relevance |
| 후보 | 해당 데이터 버전의 C2. 모든 비교 모델·N0~N3에 동일한 후보 ID와 필터 사용 |
| 주 지표 | 질병별 Recall@K, NDCG@K; K = 10, 20, 50. 질병 macro 평균 |
| 보조 지표 | 전체 후보 순위에서 첫 정답의 역수인 MRR. 정답을 추천하지 못하면 0 |
| 순서/동점 | score 내림차순 → PrimeKG 전역 `drug_index` **숫자 오름차순** |
| Recall 분모 | 해당 split의 **전체 관측 positive 수**, 후보 밖 정답 포함 |
| NDCG | binary DCG, 할인 `1/log2(rank+1)`. IDCG 길이 = min(K, 전체 positive 수, 필터 후 후보 수) |
| 정답은 있으나 전부 후보 밖 | 모든 지표 0점으로 macro에 포함. 후보가 아예 없는 질병도 동일 |
| 해당 split의 정답 자체가 0개 | macro에서 제외, 제외 수 별도 보고 |
| 후보 수 < K | effective K = min(K, 필터 후 후보 수) |
| 출력 | 질병별 지표, all/warm/cold macro, 후보/질병 수, 정답 coverage, 후보 밖 정답 수, Top-K, 전체 positive 순위 |
| score 입력 | 필터 전 전체 후보 쌍을 정확히 한 번씩 포함. 누락·중복·NaN·무한값·ID/버전 불일치는 오류 |

v1.1 validation은 train positive를, test는 train+validation positive를 제외한다.
미래 positive를 앞 구간에서 미리 제외하지 않는다. 점수는 큰 값이 높은 순위이며 raw logit을 권장한다.
source ID는 공용 adapter로 전역 index에 매핑한다. local embedding index를 전역 ID로 사용하지 않는다.

v1.2를 사용할 때는 제공자 패키지와 검증된 Known/Unknown 집합에 따라
Known+Unknown 제외를 주 결과, Known-only를 필수 민감도, unfiltered를 보조로 각각 분리한다.
이 규칙 확정은 아직 받지 못한 v1.2 패키지의 검증 완료나 11/8 주 데이터 버전 결정을 뜻하지 않는다.

예: 정답이 3개이고 C2 안의 2개를 모두 Top-K에 추천하면 Recall=2/3이다.
후보 안 정답만으로 2/2를 계산하는 기존 제안은 보조 민감도 분석으로만 보존한다.

## 2. 모델 선택과 결과 집계

- 향후 공통 모델/checkpoint 선택 기준은 **validation macro NDCG@20 최대화**로 고정한다.
  동일한 validation 값이면 더 이른 epoch/checkpoint를 선택하고 실제 선택 기준·epoch를 기록한다.
  test 결과로 모델이나 평가 규칙을 고르지 않는다.
- 기존 checkpoint의 선택 기준은 모델 담당이 제공한다. 다른 기준으로 선택했거나 기록이 없으면
  이를 그대로 명시한다. 이 평가기는 기존 checkpoint를 다시 선택하거나 재학습하지 않는다.
- 학습 모델은 기존 합의의 seeds 0/1/2를 기준으로 집계한다. 부족한 seed는 preliminary로 표시한다.
  결정적인 Popularity는 1회만 평가한다.
- 질병 내 seed 평균을 낸 뒤 **질병 단위 bootstrap 2,000회, seed 0, percentile 95% CI**를 계산한다.
  이는 관측된 seed 집합에 조건부인 CI이며, seed별 macro의 표준편차를 별도로 보고한다.
- 모델−Popularity 및 N조건 차이는 같은 질병 재추출을 쓰는 paired bootstrap으로 계산한다.
  CI가 0을 포함하면 구분되지 않는다고 서술하며, 동등성의 증거라고 쓰지 않는다.
- N3−N1은 popularity 통제하의 ambiguity 효과, N2−N0은 popularity 비통제하의 ambiguity 효과다.
  interaction은 N3−N2−N1+N0이다. 실제 공급된 모델/조건만 보고한다.
- 이 집계 규약은 평가 산출물의 기준이다. 통계 담당 Seok Hwan은 기존 pooled AUROC 집계와
  차이를 확인해야 한다. R4 분할별 CI만으로 분할 간 효과 차이의 유의성을 주장하지 않는다.

## 3. 층별 진단과 보고 범위

- 기본 warm/cold는 각 분할의 train positive 유무로 정의한다.
- 평가용 popularity 교차 그림은 각 축의 **train positive degree에 대한 4분위**, degree=0 cold 별도,
  **질병 10개 미만 셀의 성능값 숨김**을 기본 규약으로 고정한다. 같은 degree는 같은 bin에 두므로
  중복 경계가 생기면 실제 bin 수가 줄 수 있다. 표본 수·경계·설정을 함께 저장한다.
- 이는 학습용 sampler의 popularity bin을 바꾸는 결정이 아니다. 동빈의 sampling 분석과 비교할 때는
  각 bin 정의를 명시한다. test 분포나 더 좋은 결과에 맞춰 경계를 바꾸지 않는다.
- 층별 평가는 원래 전체 후보 순위를 유지하며 그 층의 정답만 relevance/분모로 사용한다.
  현재 층별 CI는 개별 run 기준이고 여러 seed를 합친 CI로 표현하지 않는다.
- 유전적 근거는 제공받은 present/absent/missing 태그로만 구분한다. overlap proxy나 결측을
  유전적 근거 부재로 바꾸지 않는다. 태그가 없어도 기본 평가와 보고서 표 작성은 진행한다.
- R3 전체 모델, R4 실제 random-matched/temporal 분할, R5 N0~N3의 기존 AUROC 표를
  공통 순위 지표로 교체한 뒤 결론을 재검토한다. AUROC는 개발·과거 결과로 구분한다.

## 4. 실행·이전 결과 호환

`ranking-v4-final`의 Python API, `evaluate`, `evaluate-run` 기본 프로필은 **`all-positive-index`**다.
새 실행 명령에는 재현성을 위해 `--protocol-profile all-positive-index`를 명시하는 것을 권장한다.
`v1.1-rc`는 같은 수학적 규칙의 과거 재현용 이름이고 `chanhyeok-draft`는 10/29 민감도 재현용이다.
과거 JSON·원본 protocol·기준선 provenance는 소급 수정하지 않는다.
규칙이 같아도 프로필/코드 hash가 다른 결과를 자동 병합하지 않으므로 최종 비교표는 같은 버전으로 다시 평가한다.
CLI 기본값의 변경으로 이전 호출이 자동으로 예전 제안을 선택하지 않으며, 문자열 source ID는 먼저 정규화해야 한다.

## 5. 평가 규칙 확정과 별도로 남은 인계

- **Ye Rin + Seok Hwan:** 11/8 주 결과의 데이터 버전과, v1.2 사용 시 검수된 패키지/로더 및 같은 버전의 학습 결과.
- **Seok Hwan:** 전체 후보 scores + run config 또는 이 평가기의 출력. R4는 실제 random-matched 분할/후보도 전달.
  checkpoint 선택 이력도 포함. 먼저 한 run을 연결한 뒤 전체 모델·조건·seed로 확대한다.
- **Dongbeen + Seok Hwan:** 실제 N0~N3가 1:1·seed 0/1/2·seed별 고정 negative라는 10/29 합의대로 실행됐는지 확인.
  PPT의 1:10 표기와 실제 config의 차이를 정리하고 sampling 검사 결과/인기도 구간 정의를 공유한다.
- **Jihyeon + Ye Rin:** 기존 50쌍 QC의 데이터 반영/한계 기재 범위, 확보된 근거 태그 유무.
  평가 후 Top-K 목록을 전달해 임상 사례 검토를 이어간다.

평가 담당의 결정은 확정됐으며 위 입력의 실제 수령, 전체 모델 평가, 다른 담당자의 동의나 실행 완료를 대신하지 않는다.
