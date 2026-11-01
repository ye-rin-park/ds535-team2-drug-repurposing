# 2026-11-01 | Chanhyeok Park

- 완료: 최신 `origin/main`(5c8c6a0)을 기존 평가 작업과 병합. 실제 v1.1 패키지 수령, 제공자 로더 연결, 8개 Parquet checksum 검증. pytest **75 passed**. 실제 popularity 1회·random seed 0/1/2를 validation/test에서 평가.
- 다음: Seok Hwan의 전체 후보 model scores를 받아 동일 evaluator로 N0~N3 비교. Dongbeen의 popularity 구간 결과와 표본 수 연결. 평가 방법과 실제 결과를 공동 보고서에 인계.
- 입력 필요: 모델별 `scores.parquet`, run config/학습 코드 hash, 임시 N0와 정식 sampler N0 구분. edge-case 최종안 및 validation 모델 선택 기준 확인.
- 차단·대안: 모델 scores가 main/R5에 없음. `*.parquet`로 계속 제외되던 원인을 수정. 데이터는 더 기다릴 필요 없음. 모델 비교가 막힌 동안 기준선·원고·인계 명령을 완성.
- 보고서 반영: [5] 평가 설정·재현 절차, [6] 실제 기준선 표. [보고서 초안](../chanhyeok_progress_report_draft.md), [수치 CSV](../baseline_v11_summary.csv).

## 새 기록으로 정정된 일정·책임

사용자가 준 KakaoTalk CSV의 마지막 메시지는 **10/30 18:28**이다. 11/1에 내보낸 파일이므로 10/30 이후 진행 상황을 포함한다고 가정하지 않는다. 원본 대화 전체나 연락처는 저장소에 복사하지 않았다. 파일 식별 hash는 [수령 기록](../benchmark_v11_receipt.json)에 남겼다.

| 근거 시각 | 확인 내용 | 평가 작업에 미치는 영향 |
| --- | --- | --- |
| 10/27 18:29 | v1.1 ZIP·protocol·Drive 폴더 공유 | 서버 접근을 기다리지 않고 공유 패키지를 받아 실행 가능 |
| 10/29 17:03, 18:51 | N0~N3 2×2, C2, seed 0/1/2, negative 1:1, seed마다 한 번 생성해 고정 | 학습 조건 4개를 같은 후보·평가기에서 비교. N3는 popularity+ambiguity |
| 10/29 19:15 CH | 다음날까지 코드 취합·metric 동작 확인·커밋 약속. 규칙 제안 공유 | 찬혁 담당은 대기보다 evaluator 연결·검증·공유가 우선 |
| 10/30 16:44 회의록 | Recall/NDCG@10/20/50 유지, MRR 보조. 모델 선택 NDCG는 SH 검토. output에 맞춘 evaluator는 CH 담당 | 지표를 새로 늘릴 필요 없음. 선택 기준까지 확정됐다고 쓰지 않음 |
| 10/30 16:44 회의록 | unknown은 negative에서 제외. 데이터에 유지/삭제는 YR 확인 중, v1.2 작업 중 | 이번 실험은 v1.1의 undated train 포함 규칙을 그대로 사용. v1.2로 임의 변경하지 않음 |
| 10/30 17:54 | Progress report **11/8**, 추가 미팅 없이 카톡·공동 Docs로 작성 | 11/2·11/5는 기존 내부 준비 목표. 공식 제출 안내와 구분 |

공동 Google Docs는 11/1 확인 시 [1]~[7] 제목과 placeholder 상태였다.
카톡 첨부 `PROGRESS_REPORT_OUTLINE.md`의 세부 내용은 CSV에 없고 Drive 검색에서도 찾지 못했으므로 섹션 내 세부 분담을 추가로 지어내지 않았다.

## 실제 데이터 수령·검증

- 패키지: [Drive ZIP](https://drive.google.com/file/d/1oY7Y7NO_UDZZcOQzvqF9c2Ys2iw-L2S0/view), 제공자 작성 10/27.
- protocol: [수령본](../../artifacts/benchmark_v1/protocol_v1.1_received.md). 원문 상태는 v1.1-rc이며 카톡의 후속 합의를 함께 참고한다.
- 학습 기준일 2021-06-30 / validation 종료 2022-12-31 / test 종료 2026-09-30.
- train 27,798쌍(undated 3,405 포함), val 1,429쌍·561질병, test 2,815쌍·838질병.
- C2 약물 2,852개 × val/test 질병 합집합 1,026개 = **2,926,152 score 쌍**.
- test 정답 중 C2 안 2,789쌍, 밖 26쌍. 후보 안 정답이 하나라도 있는 test 질병 837개, 전체 838개.
- checksum 8개 및 manifest 모두 일치. 공용 `load_benchmark.py`의 후보, train positive, 모든 val/test 정답·필터 집합과 내부 입력 일치.
- popularity의 train 질병 수가 제공자 `drugs.train_degree`와 전체 7,957개 약물에서 일치.
- 시간 타당성·graph 누수·임상 라벨 정확성까지 검증한 것은 아니다. 10/30 JH의 50쌍 수작업 감사에서는 원자료 매핑 노이즈와 공개 지연이 보고되었다. 이번 evaluator가 그 라벨을 임의 수정하지 않았다.

검증 원본: [benchmark_v11_receipt.json](../benchmark_v11_receipt.json).

## 규칙 차이와 이번 실행의 표기

10/27 protocol §7.1은 **drug_index 숫자순 동점 처리, C2 밖 정답도 Recall 분모에 포함**한다.
10/29 CH 제안은 **문자열 drug ID 사전순, 후보 안 정답만 분모, 후보 안 정답 0개 질병 제외**다.
10/30 회의록은 지표 구성을 확인했지만 이 차이를 명시적으로 해소하지 않았다.

- `v1.1-rc`: 전체 positive 분모·숫자 index 동점. 전체 positive 원칙에 맞춰 NDCG ideal도 전체 positive 수를 쓰고, 정답이 모두 후보 밖인 질병은 0점으로 포함한다. 후자의 두 세부사항은 구현 해석임을 명시한다.
- `chanhyeok-draft`: 기존 CH 제안 유지. 후보 안 positive 기준·사전순 동점·평가 가능한 질병만 macro.
- 실제 기준선은 **RC 규칙으로 먼저 실행**했고 popularity의 draft 결과는 규칙 영향 확인용으로 분리했다. 더 높은 결과를 기준으로 규칙을 선택하지 않는다. 이미 팀 AUROC 결과를 읽은 뒤 진행한 통합 작업이며 새로운 사전등록으로 표현하지 않는다.
- 권장 전달안: 기존 v1.1 RC의 전체 정답 기준을 주 표로 유지하고 후보 안 조건부 성능은 보조표로 둔다. 최종 edge-case 합의와 SH의 validation NDCG@20 선택 여부를 기록해야 한다.

## 이번에 직접 계산한 기준선

**test / macro / v1.1 RC 적용 / 838질병(741 warm, 97 cold).** Random은 seed 0/1/2 평균 ± 표본 표준편차. Popularity는 결정적이므로 1회만 계산했다.

| 기준선 | Recall@20 | NDCG@20 | MRR |
| --- | ---: | ---: | ---: |
| Popularity | 0.161763 | 0.087600 | 0.104084 |
| Random | 0.008093 ± 0.001030 | 0.003587 ± 0.000322 | 0.007934 ± 0.000751 |

K=10/20/50 전체, validation/test, warm/cold, seed 통계는 [baseline_v11_summary.csv](../baseline_v11_summary.csv).
각 실행의 규칙·입력 hash·환경·명령·coverage는 [baseline_v11_summaries.json](../baseline_v11_summaries.json), 실행 연결은 [evaluation_registry.csv](../evaluation_registry.csv).
원본 score·질병별 결과·Top-K는 로컬 `outputs/evaluation_v11/`에 있다.

같은 popularity를 draft 규칙으로 계산하면 test 837질병, Recall@20=0.162461, NDCG@20=0.087869가 된다.
이는 **규칙 변경 효과**이며 모델 개선으로 해석하지 않는다. [규칙 비교 CSV](../baseline_v11_rule_comparison.csv).

## 모델 결과 현황: 읽은 결과와 직접 평가한 결과 구분

- main에는 임시 sampler N0 5개 run config가 있다. 학습 기록의 `완료`는 공통 ranking evaluator 완료가 아니다.
- 별도 `origin/seokhwan/r5-rgcn-n0n3`의 `d7a093c48d504007b65fb696e361546b0b60c2c1`에는 R-GCN/BPR-MF/LightGCN × N0~N3 × 3 seeds = **36 run / val·test AUROC 72행**이 있다. 이 브랜치는 main에 합쳐지지 않았으며 이번에도 통째로 병합하지 않았다.
- 기록된 AUROC의 seed 요약만 [r5_reported_auroc_summary.csv](../r5_reported_auroc_summary.csv)로 저장했다. 모델을 다시 실행하거나 Top-K 지표로 변환한 결과가 아니다.
- 해당 CSV의 `n_queries`는 val 1,429 / test 2,815로 **질병 수가 아니라 positive 쌍 수와 일치**한다. macro 질병 수에 쓰면 안 된다. 실제 질병 수는 561 / 838이다.
- 평가 negative·sampling이 AUROC 비교에 어떤 영향을 주었는지는 현재 저장소만으로 확인할 수 없다. AUROC 표를 공통 순위 비교표로 대체하거나 N1/N3 효과의 원인을 단정하지 않는다.
- `runs/` 제외를 제거해도 전역 `*.parquet` 제외가 남았던 문제를 수정해 `runs/*/scores.parquet`만 공유 가능하게 했다. 원본 benchmark, checkpoint, fixture 및 outputs는 계속 제외된다.

## 전달받으면 바로 진행할 입력

1. Seok Hwan: run별 전체 C2 × val/test 합집합 score. 권장 열 `disease_index, drug_index, score`, 전역 PrimeKG index. 이미 `_id` 열이라면 ID 공간 명시. 모든 후보 쌍에 score가 있어야 하며 known positive를 미리 빼지 않는다.
2. Seok Hwan: 같은 run ID의 seed·N0~N3·data/candidate version·학습 코드 hash·config, checkpoint 선택 기준. 임시 N0와 정식 sampler N0는 별도 결과로 유지.
3. Ye Rin/Chanhyeok: 위 edge-case 최종 기록, v1.2 변경 범위·인계 시점. v1.1 표를 v1.2 결과로 재표기하지 않는다.
4. Dongbeen: 동일 후보/약물 ID 기준 popularity-bin 분석 결과 또는 고정 bin mapping. 같은 전체 순위를 유지해 구간별 결과·표본 수를 결합한다.

## 11/01 후속 — 모델 담당 실행 안내

- `evaluate-run` 한 명령으로 package/score 검사 → ID 정규화 → validation/test 평가를 연결했다.
- [석환님 실행 안내](../../evaluation/SEOKHWAN_QUICKSTART.md)에 실제 서버 경로·기존 config 예제·출력·실패 확인 방법을 정리했다.
- **82개 테스트 통과.** 실제 popularity score 2,926,152행을 새 명령으로 재평가했고, 기존 validation/test의 macro·coverage·후보/라벨 hash·규칙이 모두 일치했다.
- [실행 검증 기록](../evaluate_run_verification.json). 새로운 독립 실험이나 학습 모델 평가 결과로 중복 집계하지 않는다.
- GitHub 공유 대상은 `chanhyeok/evaluator` 브랜치다. 카톡 메시지는 사용자가 전달할 초안으로 준비하며, 공동 보고서 편집과 학습 모델 평가 완료는 별도 남아 있다.
