# Benchmark v1.2.1 — handoff

> **상태: 동결 (2026-11-13, Ye Rin).** 재학습과 최종 보고서는 v1.2.1로 한다. **v1.2 결과와 v1.2.1 결과를 섞지 않는다.**
> 규칙 문서: `Protocol/protocol_v1.2.1.md` (zip 안에 포함). v1.2 handoff: [`handoff_v1.2.md`](handoff_v1.2.md).
> 배경: 리뷰 의견 "KG 없는 LightGCN이 더 좋다 → 데이터 무결성 확인"에 대한 라벨 감사(지현님 11/10~11/12). 라벨 오류와 시점 문제는 인기 약물의 가짜 정답을 늘려 popularity 계열 모델에 유리했다.

## 0. v1.2 사용자가 먼저 볼 것

| 바뀐 것 | 영향 | 해야 할 일 |
| --- | --- | --- |
| **쌍 날짜 = min(CT.gov 등록일, 실제 시작일)** (결정 2 개정). 예정 시작일은 쓰지 않음 | test → val 211쌍 (val 구간에 등록, test 구간에 시작) | 학습·튜닝 다시 실행 |
| cutoff 전에 공개만 되고 시작하지 않은 근거, 관찰 연구만 있는 근거 → `unknown` (보류) | train 1,926쌍 등 unknown으로 이동 | 학습 positive 다시 로드 |
| 근거가 오류뿐인 쌍(계열명 확장, 위약 arm, 이식 전처치, Supportive Care, 건강인 시험, 철회·중단만) → `unknown` (제외) | val/test 831쌍이 unknown으로 이동 | 평가에서 자동 filter |
| `pairs`에 `unknown_kind`(hold / exclude), `v121_reason`, flag 열 추가 | `split` 값은 v1.2와 같은 4종 | `split == "train"` 필터는 그대로 동작. v1.2 split은 `split_v12`에 보존 |
| `eval_queries(split, exclude_flags=...)` 추가 | 기본 호출(primary)은 flag를 빼지 않음 | 필수 민감도: `exclude_flags=("flag_planned_only",)` |
| unknown 1,327 → **4,053** | negative pool 변경 | negative set 다시 생성 (`unlabeled_pool` 그대로 사용) |
| C2 2,649 → **2,632** | `train_degree` 변경 | popularity bin 재계산 |
| graph·노드·drug_targets·disease_genes | **v1.2와 같음 (sha256 동일)** | graph 전처리·임베딩 캐시는 다시 만들 필요 없음 |

## 1. 배포본과 경로

Git에는 올리지 않는다(`CONTRIBUTING.md` 데이터 규칙).

- **zip:** `benchmark_v1.2.1_20261113.zip` (32개 파일, 74 MB)
- **sha256:** `5017af22514ad8ee66dc69b119cb51012a982ed994ea6c92e07a8903047b2f22`
- **서버 경로:** `/data/user_home/yrpark/PYR/Graph/261111/benchmark_v1.2.1_20261113.zip` (압축 풀린 패키지: `/data/user_home/yrpark/PYR/Graph/261111/Benchmark_v1.2.1/`)
- 공유 Drive에도 같은 zip을 올린다. 받은 사람은 sha256을 확인하고, 본인 쪽 경로를 이 파일에 추가로 적는다.

```text
Protocol/protocol_v1.2.1.md          # 규칙 (동결본)
Benchmark_v1.2.1/
  README.md, load_benchmark.py, build_benchmark_v121.py
  manifest.csv, SHA256SUMS            # sha256sum -c SHA256SUMS
  stats.json, leakage_checks.json
  manual_overrides.csv                # 사람이 확인한 108쌍 (근거 포함)
  c1_text_decisions.csv               # 계열명이 아닌 요법·복합제 이름 판정 31개
  data/
    pairs, drugs, diseases            # 다시 계산
    trial_evidence                    # 새 파일: 쌍 × CT.gov 시험 판정 (감사용)
    nodes, graph_train, graph_masked_edges, drug_targets, disease_genes,
    ot2106_pairs, primekg_treat_pairs # v1.2와 같은 파일
  scripts/, work/                     # 재빌드용 (CT.gov 수집본 2026-11-11 고정)
```

수령 확인: `python -c "import load_benchmark as bm; print(bm.verify())"`가 `True`.

## 2. Schema version / 생성 정보

```json
{
  "version": "benchmark_v1.2.1",
  "built_at": "2026-11-13T22:39:52+09:00",
  "base": "benchmark_v1.2 (2026-11-09)",
  "cutoffs": {"t_train": "2021-06-30", "t_val": "2022-12-31", "t_test": "2026-09-30"}
}
```

- cutoff는 v1.2와 같다. 바뀐 것은 쌍 날짜 정의와 라벨 규칙(protocol §3.1, §3.1b)이다.
- 같은 규칙의 후보 버전 rc2(11/13)와 수치가 같다. 버전 이름만 바꿔 두 번 빌드했고 sha256이 일치했다.
- v1.2는 비교·민감도 분석용으로 `Benchmark_v1.2`(`benchmark_v1.2_20261109.zip`)에 그대로 보존한다.

## 3. 파일·열 변경 (v1.2 대비)

기존 열 이름과 타입은 바꾸지 않았다.

| 파일 | 추가 열 / 변경 |
| --- | --- |
| `pairs` | 새 열: `unknown_kind`(hold / exclude), `v121_reason`(판정 이유), `first_date`(v1.2.1 쌍 날짜), `split_v12`, `first_date_v12`, `flag_planned_only`, `flag_comparator_only`, `flag_r4_candidate`, `flag_r4_text_only_any`, `flag_level3`, `split_ph2p_v121` |
| `trial_evidence` | 새 파일. 쌍 × CT.gov 시험: 시험 분류(started / planned / abandoned / not_evidence), 등록일, 시작일, 상태, arm 역할, 계열명·위약·QT·전처치·Supportive Care·건강인 판정 |
| `drugs`, `diseases` | 같은 정의로 다시 계산 (열 같음) |
| 나머지 | v1.2와 같은 파일 |

## 4. 사용 가능한 범위

| | v1.2 | **v1.2.1** |
| --- | ---: | ---: |
| train (known) | 26,919 | **25,272** |
| unknown (보류 / 제외) | 1,327 | **4,053** (2,833 / 1,220) |
| val 신규 (질의 질병) | 1,257 (520) | **880 (423)** |
| test 신규 (질의 질병 / warm) | 2,539 (790 / 699) | **1,837 (660 / 590)** |
| test, 실제 시작한 시험만 (필수 민감도) | — | 1,449 (576) |
| C2 / C1 | 2,649 / 7,957 | **2,632** / 7,957 |
| C2로 맞힐 수 있는 val / test 쌍 | 1,245 / 2,516 | 870 / 1,812 |
| Phase 2+ val / test | 750 / 1,632 | 521 / 1,112 |
| Popularity test Recall@20 / AUC | 0.160 / 0.848 | **0.139** / 0.842 |
| KG 공통 이웃 test Recall@20 / AUC | 0.034 / 0.562 | **0.033** / 0.557 |

- **평가 규칙** (protocol §7): primary = known+unknown filter, 전체 정답. 필수 민감도 = known-only filter, **실제 시작한 시험만**(`flag_planned_only` 제외). 보조 = unfiltered, `flag_level3` 제외, v1.2 정답 집합.
- 정답이 모두 C2 밖인 질병 val 3개, test 2개는 0점으로 포함한다 (§7.1 규칙 같음).
- 기준선 수치는 `261111/scripts/kg_integrity_rc.py`로 계산했다(C2, known+unknown filter, 질병 macro). evaluator 기준 NDCG@20은 v1.2.1로 다시 낸다.
- popularity 점수만 0.160 → 0.139로 내려가고 KG 공통 이웃은 거의 그대로다. 빠진 쌍 상당수가 많이 쓰이는 약의 가짜 정답이었다.
- `leakage_checks.json`: `negative_sampling_no_future_positives`만 `skipped`(sampler가 패키지 밖), 나머지 pass. 새 검사: `val_test_not_public_before_cutoff`, `val_test_first_evidence_in_window`, `graph_unchanged_from_v12`, `ctgov_coverage`, `r4_text_coverage`.

## 5. 라벨 규칙 요약

자세한 정의는 protocol §3.1b.

| 규칙 | 처리 | 예 |
| --- | --- | --- |
| R1 쌍 날짜 | min(등록일, 실제 시작일) | 2022-05 등록, 2023-03 시작 → val |
| R1 cutoff 전 공개 | 보류 | 2020 등록, 2023 시작 → 가설이 이미 공개됨 |
| R1 계획 시험 | 정답 유지 + `flag_planned_only` | 2024 등록, 아직 모집 전 |
| R1 철회·중단만 | 제외 | WITHDRAWN 시험 하나뿐 |
| C1 계열명 확장 | 그 시험 제외 | "antibiotics" → 약 30개로 펼쳐짐. FOLFIRI 같은 요법 이름은 인정 |
| C2 위약 arm | 그 시험 제외 | 약물이 위약 arm 설명에만 등장 |
| R4 Supportive Care | 그 시험 제외 | 항암 치료 중 오심 예방 시험이 암 정답이 되는 경우 |
| R5 관찰 연구만 | 보류 | 레지스트리 연구 |
| R6 이식 전처치 | 비악성 질환이면 제외, 암이면 인정. CAR-T·TIL 림프구 제거는 항상 제외 | busulfan–겸상적혈구병 이식 |
| 건강인 시험 | 그 시험 제외 | 건강인 생동성 시험 |
| 수동 108쌍 | 규칙보다 우선 | FDA 라벨이 cutoff 전, 출판 시험, 확실한 매핑 오류 |

## 6. 미해결 제한

- **지현님 최종 확인은 동결 후 진행한다.** 결과가 규칙 변경을 요구하면 v1.2.2로 재빌드하고 이 문서에 공지한다.
- 규칙이 바꾸지 않은 정답에도 오류가 남아 있다 (지현님 표본 S14 기준 rc 33%). 표본 쌍만 고쳤다. 표본 259쌍 불일치 0은 표본 쌍을 수동으로 고친 결과를 포함하므로 표본 밖 오류율이 아니다.
- 규칙으로 넣지 않은 것: K2 B1(하위 질병 근거를 상위 쌍에), K10(OT가 연결하지 않은 cutoff 전 시험·지침), R7 염 parent 연결, A1a(Phase 4 보고서 219쌍).
- 등록일은 CT.gov 제출일이다. 첫 공개일로 보면 split이 바뀌는 쌍이 65쌍이다.
- 악성 질환·건강인 시험·위약은 이름·제목·arm 설명 글자로 판정했다.
- 결과는 "retrospective temporal-label evaluation"이다. "strict prospective"라고 쓰지 않는다.

## 7. 수신 담당자

| 담당자 | 할 일 | 확인 |
| --- | --- | --- |
| Seok Hwan Yoon | v1.2.1로 재학습. 비교 모델 모두 같은 early stopping·HP sweep 예산, KG 유무 ablation. graph 캐시는 그대로 사용 가능 | `[ ]` |
| Chanhyeok Park | evaluator를 v1.2.1 패키지로 검증, `exclude_flags` 민감도 추가, filter 3종 + 시작한 시험만 보고 | `[ ]` |
| Dongbeen Kim | negative pool 재생성(unknown 4,053쌍 제외), popularity bin 재계산(`train_degree` 변경), N0~N3 QC 재실행. gene overlap은 변경 없음 | `[ ]` |
| Jihyeon Ohk | v1.2.1 최종 확인 (규칙 수정분, 표본 판정 수동 16행, 림프구 제거·건강인 규칙) | `[ ]` |
| Ye Rin Park | 동결·배포·이 문서 작성 (11/13). popularity 통제 평가, Top-K 적중 감사 | `[x]` |
