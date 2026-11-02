# 2026-11-01 | Chanhyeok Park

> **최신 상태:** 사용자 지시로 [11/01 평가 규칙](../../docs/evaluation_protocol_20261101.md)을 확정했다. `ranking-v4-final`의 기본 프로필은 `all-positive-index`이며 이전 제안은 명시적 민감도 분석으로만 남긴다. v1.2/무작위 분할 연결은 가상 데이터 검증까지이며, 실제 새 패키지·학습 모델 점수 수령 및 최종 R3/R4/R5 표 교체는 남아 있다. 아래 시간순 기록의 미구현·규칙 미확정 표기는 후속 완료 기록으로 갱신한다.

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
최초 점검 당시에는 카톡 첨부 `PROGRESS_REPORT_OUTLINE.md` 원문이 없었다. 이후 11/01 사용자가 원문을 제공하여 전체 분담을 확인했다. 아래 후속 검토에 반영했다.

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

## 11/01 추가 자료·노션 검토 — v1.2와 보고서 범위

확인한 자료: `261030_DS_Project_Team2_PYR-2.pptx` 18장(삽입 이미지 7개 포함), `PROGRESS_REPORT_OUTLINE.md` 전체, `v1.1.md` 수작업 감사 전체, 사용자 제공 `PAPER_RESULTS_NARRATIVE.md` 본문 전체.
노션에서는 [Overview](https://app.notion.com/p/Overview-407ef5afa62880149b8ae2f37786d73c), [Discussions](https://app.notion.com/p/Discussions-405ef5afa62880fdad3acb4d1596ad59), [10/30 회의 안건](https://app.notion.com/p/10-30-408ef5afa62880a09cafc3285c855c55), [데이터 현황](https://app.notion.com/p/408ef5afa628805a94a0c688c981a583), [Evaluation & Robustness](https://app.notion.com/p/Evaluation-Robustness-405ef5afa628806180d1eaa93a942b30)를 직접 열어 관련 내용을 확인했다. 전체 워크스페이스를 모두 읽었다는 뜻은 아니다. Evaluation 페이지 본문은 비어 있고 상태는 `준비`였으며, 공유 페이지는 편집하지 않았다.

### 문서가 서로 다른 단계에 있어 구분할 항목

| 항목 | 확인 내용 | 적용 원칙 / 남은 일 |
| --- | --- | --- |
| 결정표 | Discussions 본문과 PPT 마지막 표는 10/26 기록. 구 cutoff·후보 수·N0→N1→N2 설계와 미확인 표시가 남아 있음 | 페이지 `완료`를 모든 쟁점 확정으로 해석하지 않음. 후속 카톡·배포본·분담표와 대조 |
| v1.2 규모 | 노션 초기안은 C2 2,168 / Unknown 2,921. PPT 6~12장의 OT 21.06 반영안은 C2 2,646 / Unknown 1,498 / train 26,748 / val 1,257 / test 2,539 | PPT도 매핑 QC 완료 전 수치라고 명시. 실제 v1.2 패키지/로더/manifest 수령 후 검증. PPT 1장의 484쌍만 Known 설명도 이전 단계 |
| v1.2 평가 | Known+Unknown 제외가 primary, Known-only가 필수 sensitivity, unfiltered가 보조. C1 및 Phase 2+도 추가 분석 축 | 현재 v1.1 adapter는 이 필터 계약을 지원하지 않음. 새 버전 지원과 필터별 테스트 필요 |
| 학습 negative 수 | PPT 5장은 1:10, 10/29 카톡과 10/30 노션 안건은 1:1 | sampler/model 담당이 실제 config로 확인. 지표 코드가 임의 변경하지 않음 |
| 재학습 | outline의 지표 전환은 기존 v1.1 checkpoint 재평가로 충분. PPT 12장의 v1.2는 바뀐 train positive와 negative로 재학습 요구 | graph가 동일하다는 것과 학습 데이터가 동일하다는 것을 구분. v1.1 모델 결과를 v1.2 실험으로 재표기하지 않음 |
| 모델 선택 | PPT 5장은 val macro NDCG@20 표기, 카톡 회의록은 SH 검토 | 실제 checkpoint 선택 규칙/실행 기록 확인. test 결과를 선택에 사용하지 않음 |
| 지표·결론 | Recall/NDCG@10/20/50 + 보조 MRR 확정. 기존 R3/R4/R5는 AUROC | 최종 표를 Top-K 결과로 교체하고 결론 재확인. 개별 CI 겹침만으로 “동등”을 확정하지 않음 |

공유 데이터 폴더 재확인 및 Drive 검색에서 v1.2 실행 패키지를 찾지 못했다. 현재 실제 수령·검증한 것은 v1.1이다. v1.2의 배포 여부를 전체 조직 범위에서 단정하지 않는다.

### 찬혁 담당과 협업 순서

1. **지금:** evaluator 규칙 최종 제안과 실제 지원 범위를 전달. numeric index tie, 전체 split positive 분모, 후보 밖 정답만 있는 질병 0점 포함, 진짜 zero-positive 질병 제외, 작은 후보는 min(K, 후보 수)라는 RC 계열 제안을 명시하되 팀 합의 완료로 표기하지 않는다.
2. **버전 연결:** 11/8 주 표가 v1.1인지 v1.2인지 팀 기록을 맞춘다. v1.2라면 예린의 QC 배포본/공용 로더와 새 후보·정답·필터를 연결하고 기준선부터 재평가한다. v1.1 기준선 숫자는 v1.1로 보존한다.
3. **모델 인계:** 석환이 전체 후보 raw logit score와 config를 export하여 평가기를 실행. sigmoid 포화로 이미 잃은 순서는 evaluator가 복원할 수 없다. R4 무작위 비교에는 그 분할의 실제 라벨·train·후보 입력도 필요하며 현재 `evaluate-run`은 `random_matched`를 명시적으로 거부한다.
4. **보고서 필수:** 찬혁은 [5]의 지표 설명, [6]의 **R3/R4/R5 기존 표 교체와 해석**을 담당. 별도 기준선 표만 추가하고 완료로 처리하지 않는다. 전체 모델 학습/추론은 석환 담당이다.
5. **통계:** outline에서 질병 cluster bootstrap 95% CI와 paired 차이 검정의 담당은 **석환**. evaluator의 질병별 결과를 제공하여 연결한다. 현재 seed 표준편차는 bootstrap CI를 대체하지 않는다.
6. **P1:** 찬혁은 질병 popularity×약물 popularity·cold-start·유전적 근거 층별 분석. 현재 warm/cold 질병 집계만 구현돼 있으며 교차 히트맵은 미완료. bin 정의/최소 표본 기준 및 예린·지현의 근거 태그가 필요하다. 약물/질병 cold-start 확장은 P2에도 중복 기재돼 있어 11/8 포함 범위를 분리한다.

카톡의 “오늘 이후 변경사항은 (찬혁님 평가 기준에 따른 모델 결과 수정 이외) 따로 말씀”은 **이미 예정된 지표 전환 외의 변경은 공유하라**는 일정 안내로 해석한다. 모든 쟁점 확정 또는 데이터·규칙 변경의 포괄 승인으로 해석하지 않는다. 특히 v1.2 데이터/후보/학습 변경은 단순 metric 교체와 다르다.

수작업 감사 `v1.1.md`는 protocol 문서가 아니다. 표본 50쌍에서 split 일치는 50/50이지만 질병 매핑 6건·약물 매핑 3건의 문제가 보고됐고 한 쌍이 중복된다. 날짜 분할 검사 통과와 positive 의미 정확성을 구분하며, 라벨을 평가 단계에서 임의 수정하지 않는다.

## 11/01 구현 완료 — 추가 요청 후

위 검토에서 미구현으로 확인한 항목을 다음과 같이 보완했다.

- **필터/입력:** Known+Unknown / Known-only / unfiltered, 발표자료 기준 v1.2 adapter, 공용 로더의 세 필터 대조, 정답/Unknown 충돌 검사. 실제 v1.2 패키지는 없으므로 fixture 검증과 실제 데이터 검증을 구분한다.
- **R4/endpoint:** 외부에서 확정한 실제 split을 `prepare-inputs`로 보존하고 `evaluate-run --prepared-dir`로 평가한다. random_matched 분할을 새로 만들어 팀 실험을 대체하지 않는다. Phase 2+도 공식 label/filter export를 받는 경로가 있으며, 자동 라벨 생성은 하지 않는다.
- **통계/표:** 질병 내 seed 평균 → 질병 bootstrap 2,000회, seed SD 별도. 동일 재추출의 모델−Popularity, N1−N0, N2−N0, N3−N1, N3−N2 및 2×2 interaction. 다른 contract는 분리하고 seed 부족은 preliminary로 표시. R3/R4/R5 CSV와 report 생성. R4 분할 간 lift 차이의 유의성 검정은 미구현이며 분할별 CI를 그 검정으로 대체하지 않는다.
- **층별:** train hash를 검사하고 질병/약물 popularity·cold-start, 선택적 유전적 근거 태그로 분석. 원래 전체 후보 순위를 유지하고 작은 셀을 숨긴다. CSV/SVG/PNG와 표본 수·paired 기준선 차이를 출력. 분위 4개/최소 10질병은 분석 제안값이며 팀 확정으로 표기하지 않는다.
- **일괄 실행:** 여러 모델·조건·seed의 평가를 manifest로 실행하고, 한 건 실패 후에도 나머지를 처리하며 실패 이유를 저장한다.
- **실제 재검증:** v1.1 패키지 checksum/loader 재확인. Popularity 1회·Random 3회 × val/test **8건의 기존 macro와 coverage 모두 일치**. 실제 신뢰구간·기준선 paired 차이·층별 히트맵 생성. 새 독립 실험으로 중복 집계하지 않는다.
- **테스트:** 필터 순위 손계산, snapshot-only known의 train 유입 방지, 실제 분할 bundle 무결성, seed 평균/paired bootstrap, N3−N1 및 interaction, 셀 내 재정렬 방지, 작은 표본 숨김, 태그 결측, batch 실패 후 계속 실행 등을 포함해 **96 passed**.
- **공동 보고서:** [Google Docs](https://docs.google.com/document/d/1Ud-ab8c1PQgWXeKxtz1nvYcgDcC7eWmTVhnxeiwkvSs)의 [5]·[6] placeholder에 찬혁의 평가 기여 초안을 반영. v1.1 실측값과 CI, 버전/규칙 잠정 상태, R3/R4/R5 미완료 입력을 명시했다. 다른 5개 섹션 placeholder와 원본 이미지·제목은 보존했고 readback으로 확인했다.

산출물: [추가 실행 안내](../../evaluation/EXTENDED_QUICKSTART.md), [CI](../baseline_v11_cluster_bootstrap.csv), [paired 차이](../baseline_v11_paired_bootstrap.csv), [층별 표](../baseline_v11_popularity_strata.csv), [히트맵](../baseline_v11_popularity_heatmap_ndcg20.svg), [검증 기록](../evaluation_extension_verification.json).

### 실제 실험을 끝내려면 필요한 입력

1. 예린: 최종 QC v1.2 패키지/로더/manifest 및 11/8 주 결과 버전.
2. 석환: 모델별·조건별·seed별 전체 후보 raw score와 config. R4는 실제 random_matched split/후보도 필요. v1.2 전환이면 그 버전으로 학습한 모델임을 기록.
3. 예린/지현: 유전적 근거 present/absent/missing pair 태그. 미제공 상태에서 이를 overlap proxy로 대신 만들지 않음.
4. 팀 기록: CH edge-case 제안, 모델 선택 기준, sampler 비율 문서 불일치, bootstrap seed 집계 규약 확인.

카톡 메시지를 보내거나 팀 합의를 대신 기록하지 않았다. 모델 점수·새 데이터가 없는 동안 모델 성능 수치를 만들어 채우지 않는다.

## 11/01 평가 담당 최종 결정 및 기본값 통일

- 사용자 지시로 [평가 규칙](../../docs/evaluation_protocol_20261101.md)을 확정했다. 전체 positive 분모,
  숫자 index 동점, 후보 밖 정답만 있는 질병 0점 포함, true zero-positive 제외, 작은 후보 min(K,n)을 채택한다.
- `ranking-v4-final` API·두 CLI의 기본값을 `all-positive-index`로 통일했다.
  `v1.1-rc`와 이전 `chanhyeok-draft`는 명시적 재현/민감도용으로 보존한다.
- 향후 모델 선택 기준은 validation macro NDCG@20, 동률이면 이른 epoch다. 기존 checkpoint의 실제
  선택 이력 확인은 남아 있으며 evaluator가 모델을 재선택하거나 재학습한 것으로 표시하지 않는다.
- 질병 bootstrap 2,000회·seed 0·paired 차이, 평가용 train-degree 4분위+cold·최소 10질병 규약을 기록했다.
  sampler bin·학습 비율을 변경하지 않았고, 데이터 버전과 실제 실행 정보는 해당 담당에게 요청한다.
- **검증:** 수정 후 전체 테스트 **96 passed**. 프로필 플래그 없이 실제 v1.1 Popularity를
  `evaluate-run`으로 재평가했다. validation 561/test 838질병, 2,926,152개 score의 macro·coverage·입력 hash·
  질병별 결과·전체 positive 순위가 이전 RC 결과와 모두 일치했다.
  [검증 기록](../evaluation_finalization_verification.json). 기존 점수의 재평가이며 독립 실험이 아니다.
- **공동 보고서:** [5] 평가 규칙·모델 선택·통계, [6] 층별 분석 설정, [7] 다음 작업을 영어로 갱신했다.
  모든 원래 섹션/이미지 및 변경 대상 외 텍스트 보존을 readback으로 확인했다.
- **남은 일:** 보고서 주 데이터 버전, 모델 scores/config 또는 평가 출력, R4 실제 분할, 기존 checkpoint 선택 이력,
  실제 sampler 설정 확인. 근거 태그는 추가 분석용이며 기본 평가를 막지 않는다. 입력 수령 후 R3/R4/R5 교체.
- **일정:** 11/8 제출. 10/14 카톡에서 합의한 온라인 면담은 11/9 11:20이며 CSV 이후 변경 여부는 확인되지 않았다.
- 평가 담당 결정은 완료했으며 팀원에게 카톡을 보내지는 않았다. 확정 공지와 인계 요청은 사용자 전달용 초안으로 제공한다.
