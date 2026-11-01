# evaluation/ — 공통 evaluator & 추천 기준선

**담당:** Chanhyeok Park · 리뷰: Ye Rin (후보·split), Seok Hwan (score 입력)

현재 상태: `ranking-v4-final`. **2026-11-01 찬혁 담당 평가 규칙 확정**, 기본 프로필 `all-positive-index`.
[확정 규칙·모델 선택 기준·남은 인계](../docs/evaluation_protocol_20261101.md).
실제 benchmark v1.1 수령·checksum 검증·공용 로더 연결 완료.
기본 평가와 입력 변환을 검증했다. 실제 모델 전체 후보 scores는 아직 수령하지 못했다.

**추가 구현(11/01):** v1.2 Known/Unknown 필터 3종·패키지 adapter, 실제 분할 export를 받는
`random_matched` 경로, disease bootstrap/paired contrasts, 인기도 교차 히트맵, batch 실행을 추가했다.
v1.1 기준선 8건은 실제 재검증했고 v1.2 adapter와 random_matched 연결은 가상 데이터로 검증했다.
**실제 v1.2 패키지·학습 모델 scores·무작위 split·유전적 태그는 미수령**이며 보고서 R3/R4/R5 모델 표 교체는 남아 있다.
[추가 실행 안내](EXTENDED_QUICKSTART.md), [작업 현황](../reports/status/2026-11-01_chanhyeok.md).

**모델 담당 빠른 실행:** [Seok Hwan 실행 안내](SEOKHWAN_QUICKSTART.md).
`evaluate-run` 한 명령으로 패키지 검증 → score 정규화 → validation/test 결과 저장을 수행한다.
학습 config/원본 score hash와 실패 사유를 보존한다. 사용자가 모델 score를 export하는 단계는 별도다.

## 실제 benchmark 입력과 현재 할 일

- 패키지: `data/pairs.parquet`(split 포함), `data/drugs.parquet`(in_C1/in_C2), `data/diseases.parquet`(val_query/test_query).
- `prepare-benchmark`는 **제공자의 `load_benchmark.py`를 import**하고 checksum 및 모든 질병의 정답·필터 집합을 대조한다.
- 모델 score: `disease_index, drug_index, score`를 권장한다. 기존 `disease_id, drug_id, score`도 ID 공간을 명시하면 지원한다.
- 별도 `candidates.parquet`/`splits.parquet`는 원본 패키지에 없다. 아래 준비 명령이 evaluator용으로 내보낸다.
- 현재 남은 핵심 작업: Seok Hwan의 N0~N3 모델 score를 같은 evaluator로 평가하고, Dongbeen의 인기도 구간 분석과 연결한다.
- 10/30 합의의 Recall/NDCG@10/20/50 + 보조 MRR, N0~N3 2×2를 유지한다. 11/01 평가 담당이 validation macro NDCG@20을 향후 모델 선택 기준으로 확정했다. 기존 checkpoint의 실제 선택 이력은 Seok Hwan이 제공한다.
- Progress report 제출은 **11/8**. 11/2·11/5는 기존 내부 준비 목표다.

[현황·실제 결과·남은 입력](../reports/status/2026-11-01_chanhyeok.md),
[수령한 protocol v1.1](../artifacts/benchmark_v1/protocol_v1.1_received.md)을 참고한다.

## 빠른 실행 — 실제 데이터 없이도 가능

저장소 루트에서 실행한다. Python 3.10 이상, `requirements.txt`의 공통 의존성만 사용한다.

```bash
# 처음 환경을 만들 때 (이미 .venv가 있으면 생략)
uv venv --python 3.11 .venv
uv pip install --python .venv/bin/python -r requirements.txt

.venv/bin/pytest -q
.venv/bin/python -m evaluation demo --out-dir runs/evaluation_demo
```

데모는 작은 가상 데이터, train 전용 파일, popularity/random 각 seed 0·1·2 점수,
평가 결과와 `runs/evaluation_demo/comparison/{per_seed,comparison}.csv`를 만든다.
모든 결과는 `data_kind=fixture`이며 **연구 결과로 사용하지 않는다**. 같은 출력 폴더를 덮어쓰지 않으므로
재실행 시 `runs/evaluation_demo_2`처럼 다른 이름을 준다. `runs/evaluation_demo*/`는 git 제외 대상이다. 공유 run config는 추적하며, 새 로컬 출력은 `outputs/` 아래를 권장한다.

## evaluator 내부 입력 계약

| 입력 | 필수 열 | 의미 |
| --- | --- | --- |
| 준비 결과 `candidates.parquet` | `disease_id, drug_id` | 필터 전 질병별 전체 후보 쌍. 한 쌍당 한 행 |
| `scores.parquet` | `disease_id, drug_id, score` | candidates와 정확히 같은 쌍. 큰 점수가 높은 순위 |
| 준비 결과 `splits.parquet` | `disease_id, drug_id, split` | 관측 positive 쌍만. `train`, `validation`(`val`도 허용), `test` |
| 대체 split 형식 | `pair_id, split` | `--pairs pairs.parquet`로 연결. pairs에는 `pair_id, disease_id, drug_id` 필요 |
| `train_pairs.parquet` | `disease_id, drug_id` | popularity 학습용 **train 전용** positive. `split`이 있으면 전부 `train`이어야 함 |

- ID는 같은 namespace의 정수(PrimeKG index) 또는 문자열이다. 정수는 문자열로 변환하며, float/결측/빈 ID는 거부한다. CSV의 `001`, `NA`도 그대로 보존한다.
- 후보·score의 `candidate_version` 열은 권장한다. 없으면 명시적인 `--candidate-version`을 사용하고, 있으면 모든 행이 인자와 일치해야 한다.
- v1.1의 `prepare-benchmark`는 제공된 `in_C1`/`in_C2`와 `val_query | test_query` 플래그를 내부 후보 쌍으로 펼친다. 원본 패키지는 변경하지 않는다. 질병 플래그와 실제 split의 질병 집합이 다르면 중단한다.
- `splits`/train 입력에 `label_state`가 있으면 전부 `positive`, `label`이 있으면 전부 `1`이어야 한다. 같은 쌍의 중복·구간 충돌은 오류다.
- 후보 중복, 빠진/추가 score, NaN/무한 score, version 불일치는 오류다. 나중에 필터될 known positive에도 score가 있어야 한다.
- CSV/TSV도 입력할 수 있지만, 팀 인계와 생성 출력은 Parquet을 권장한다.
- v1.1 연결 후 내부 ID는 모두 PrimeKG 전역 node index를 문자열로 정규화한다. source ID와의 대응을 검증하며, score의 ID 공간은 명시적으로 선택한다. 후보 밖 정답과 undated train을 보존한다.

## 구현한 평가 규칙

공통: binary relevance, K=10/20/50, 질병 macro, warm/cold 별도 집계.
아래는 기존 v1.1 `historical` 필터 설명이다. 추가 필터는 `--filter-mode known+unknown`, `known`, `none`으로 명시한다.
모든 실제 필터 pair hash와 split_mode/endpoint를 기록하며 서로 다른 계약은 한 비교에 섞지 않는다.
validation은 train positive, test는 train+validation positive를 필터한다.
미래 positive를 앞 구간 후보에서 미리 제외하지 않는다. MRR은 전체 순위의 첫 정답 역수다.
작은 후보집합은 effective K=min(K, 필터 후 후보 수)를 쓴다.

**11/01 확정:** 전체 정답 기준·숫자 index 동점을 기본값으로 채택했다.
10/29 제안은 명시적으로 선택하는 과거 재현/민감도 프로필로만 남긴다.
다음 표의 `v1.1-rc` 수학적 규칙이 최종 `all-positive-index`와 같다.

| 프로필 | `v1.1-rc` | `chanhyeok-draft` |
| --- | --- | --- |
| 근거 | 제공자 10/27 protocol §7.1을 적용한 RC 평가 | 10/29 찬혁 카톡 제안, 기존 코드 |
| 동점 | 전역 `drug_index` 숫자 오름차순 | 정규화 ID 문자열 사전순 |
| Recall 분모 | 구간의 전체 positive, C2 밖 포함 | 후보 안 positive |
| NDCG ideal의 positive 수 | 전체 positive | 후보 안 positive |
| 정답이 전부 후보 밖인 질병 | 0점으로 macro 포함 | macro 제외, 별도 보고 |
| 해당 구간 정답이 전혀 없는 질병 | 제외 | 제외 |

NDCG ideal 길이는 min(K, 해당 프로필의 positive 수, 필터 후 후보 수)다.
NDCG 및 후보 밖 정답만 있는 질병의 0점 포함까지 11/01 평가 담당이 확정했다.
Python API·`evaluate`·`evaluate-run` 기본값은 **`all-positive-index`**다.
이전 호출의 기본값이 바뀌므로 과거 제안을 재현하려면 `--protocol-profile chanhyeok-draft`를 명시한다.
숫자 모양만 보고 ID 공간을 추측하지 않는다. source ID는 adapter로 전역 index에 매핑한다.
`v1.1-rc`는 과거 결과 재현용으로 남기며 이름/코드 hash가 다른 결과를 자동 혼합하지 않는다.
프로필은 summary의 rules에 저장되며 서로 다른 프로필 결과는 자동 비교표에서 혼합할 수 없다.
11/01 실제 기준선은 RC로 먼저 계산했고, popularity에 대해 draft 규칙의 영향도 별도 계산했다.
두 규칙의 결과를 본 뒤 더 높은 쪽을 주 결과로 고르는 용도로 쓰지 않는다.

Coverage 정의:

- score coverage: 전달된 전체 후보 쌍 중 score가 있는 비율. 현재 엄격 모드는 100%만 허용한다.
- positive coverage: 해당 구간 전체 positive 쌍 중 후보 안 positive 쌍 비율. 후보가 아예 없는 질병의 positive도 분모에 포함한다.
- disease coverage: 해당 구간 positive가 있는 전체 질병 중 후보 안 positive가 있는 질병 비율.
- catalog coverage@K: 평가 질병의 Top-K에 등장한 서로 다른 약물 수 / 같은 평가 질병의 필터 후 후보 약물 합집합 크기.
- 필터 전후 후보 수, 평가/제외 질병 수, 후보 밖 정답 수, warm/cold별 질병 수도 저장한다.

손계산 예제: 필터 후 정답 순위가 `[1,3]`이면 Recall@2=1/2,
NDCG@2=`1/(1+1/log2(3))`, MRR=1. 상세 검증은 [테스트](../tests/test_evaluation.py)에 있다.

## benchmark v1.1 인계 후 실행

11/01에는 공유 드라이브의 실제 패키지에서 Parquet 8개 checksum과 제공자 manifest를 확인했다.
공용 로더의 C2, train positives, val/test 모든 질병의 정답·known-positive 필터 집합이 내부 입력과 일치했다.
이 검증은 데이터의 시간적 타당성이나 protocol 최종 승인을 뜻하지 않는다.

패키지의 `load_benchmark.py`는 Python 코드로 import되므로 새 패키지는 소스를 먼저 검토한다.
현재 받은 10/27 v1.1 loader는 검토 후 실행했다. `prepare-benchmark`는 `data-kind=benchmark`에서
제공자 checksum/manifest 검증과 로더 일치 검사를 필수로 실행하며 불일치 시 중단한다.
Fixture는 테이블 형식만 검사한다. Phase 2+와 undated 제외는 별도의 공식 export가 필요하다.

```bash
# 이 작업에서 받은 패키지와 C2 후보 정의. 다른 모델 config의 version 문자열과 자동으로 동일시하지 않는다.
EVAL_BENCHMARK_DIR='data/received/benchmark_v1.1_20261027/benchmark_v1.1_20261027/Benchmark_v1.1'
EVAL_CANDIDATE_VERSION='C2_benchmark_v1.1'

.venv/bin/python -m evaluation prepare-benchmark \
  --benchmark-dir "$EVAL_BENCHMARK_DIR" --universe C2 \
  --candidate-version "$EVAL_CANDIDATE_VERSION" --data-kind benchmark \
  --out-dir outputs/evaluation_v11/inputs

.venv/bin/python -m evaluation check-inputs \
  --candidates outputs/evaluation_v11/inputs/candidates.parquet \
  --splits outputs/evaluation_v11/inputs/splits.parquet \
  --candidate-version "$EVAL_CANDIDATE_VERSION" --data-kind benchmark \
  --out-dir outputs/evaluation_v11/input_check

.venv/bin/python -m evaluation baseline \
  --method popularity --train-pairs outputs/evaluation_v11/inputs/train_pairs.parquet \
  --candidates outputs/evaluation_v11/inputs/candidates.parquet \
  --candidate-version "$EVAL_CANDIDATE_VERSION" --seed 0 \
  --out-dir outputs/evaluation_v11/popularity_s0

.venv/bin/python -m evaluation evaluate \
  --scores outputs/evaluation_v11/popularity_s0/scores.parquet \
  --candidates outputs/evaluation_v11/inputs/candidates.parquet \
  --splits outputs/evaluation_v11/inputs/splits.parquet \
  --candidate-version "$EVAL_CANDIDATE_VERSION" --data-version benchmark_v1.1_20261027 \
  --split validation --run-id shared_popularity_v11_s0 --model popularity \
  --condition baseline --seed 0 --data-kind benchmark --protocol-profile all-positive-index \
  --out-dir outputs/evaluation_v11/popularity_s0/validation
```

모델 score를 받은 뒤에는 `prepare-benchmark`에 `--scores <실제 scores.parquet 경로>`와
`--score-id-space index`(전역 node index) 또는 `--score-id-space source-id`(원본 drug_id/disease_id)를 함께 지정하고
**새 출력 디렉터리**를 쓴다. 전달자가 ID 공간을 확인해야 한다. 숫자 모양만 보고 추측하지 않는다.
원본 score가 `disease_index, drug_index` 열이면 `index`로만 받는다. 원본 ID 열과 index 열을 동시에 넣은 모호한 score 파일은 거부한다.
생성한 `scores.parquet`, `candidates.parquet`, `splits.parquet`를 같은 `evaluate`로 평가하고 프로필도 명시한다.
실제 run ID·model·condition(N0/N1/N2/N3)·seed를 사용하며 임시 N0와 정식 sampler N0는 섞지 않는다.

`prepare-benchmark`는 3개 입력 테이블의 중복·ID 매핑·질병 플래그·warm/undated 규칙을 검사하고
후보 쌍·split·train 전용 파일과 `preparation.json`을 쓴다. 메타데이터에는 입력 hash, package stats,
명시한 score ID 공간과 로더 파일 hash를 남긴다. 실제 benchmark 모드는 공용 로더 일치·제공자 checksum 검사 결과도 기록한다.
Fixture에서는 이 둘이 `not_verified`이며, 단순히 입력 hash를 계산한 것과 제공자 checksum 대조는 구분한다.

`check-inputs`는 실패 시에도 `input_checks.json/md`를 저장하고 종료 코드 2를 반환한다.
`input_contract_passed`는 입력 계약만 통과한 상태이며, 시간·graph 누수 및 팀 protocol 승인과 다르다.
`check-inputs` 자체의 checksum/로더 검사는 skipped이므로 실제 수령 검증 근거는 `preparation.json`과 함께 보관한다.
모든 명령은 기존 출력 폴더를 덮어쓰지 않는다. 후보 밖 positive는 삭제하지 않고 coverage에 포함한다.
validation에는 train positive만, test에는 train+validation positive를 필터한다.
val/test 합집합 score를 받으므로 해당 구간 정답이 없는 다른 구간의 질병은 `zero_positive`로 표시되며 macro에서 제외된다.

random 기준선은 `baseline --method random`으로 `--train-pairs` 없이 seed 0·1·2를 실행한다.
인기도 점수는 train positive의 약물별 서로 다른 질병 수이며, 결정적이므로 seed 반복을 독립 표본으로 해석하지 않는다.
날짜 없는 train 쌍도 포함된다는 가정은 degree와 warm/cold에 영향을 준다.

## 출력과 결과표

| 파일 | 내용 |
| --- | --- |
| baseline `scores.parquet`, `config.yaml` | 전체 후보 점수, seed, 입력 경로/hash, 코드 hash, 환경, 명령 |
| evaluation `per_disease.csv` | 질병별 지표·분모·warm/cold·coverage·제외 사유 |
| evaluation `topk.parquet` | 최대 K까지의 약물·score·rank·관측 정답 여부. 후보 질병 전체 포함 |
| evaluation `positive_ranks.parquet` | 후보 밖 정답을 포함한 모든 target positive와 전체 후보 내 순위. 층별 평가 입력 |
| evaluation `summary.json` | macro 결과, 규칙/version, coverage, 후보/라벨 hash, 실행 근거 |
| summary `per_seed.csv`, `comparison.csv` | seed별 값, 평균, 표본 표준편차(ddof=1), 누락 seed·상태·run ID |

```bash
.venv/bin/python -m evaluation summarize \
  --summaries runs/graph_N0_s0/test/summary.json runs/graph_N0_s1/test/summary.json \
  --expected-seeds 0 1 2 --out-dir runs/comparison_test_v1
```

- 비교 대상은 data/candidate version, 실제 후보·라벨 hash, split, K, evaluator 코드·규칙이 모두 같아야 한다. Fixture와 benchmark 혼합, 중복 run/seed는 거부한다.
- 위 예제는 seed 2가 없어 `incomplete`, `preliminary=True`로 표시된다. 단일 seed의 표준편차는 빈칸이다.
- 아예 전달되지 않은 모델/조건은 표에 생기지 않는다. N2 전체가 미실행이면 보고서에 별도로 `미실행`과 이유를 적는다. 실패 run의 가짜 지표 행을 만들지 않는다.
- `completed`는 명시한 seed의 평가 완료를 뜻한다. 학습 예산·encoder·negative 수·데이터 시간 계약이 통제되었는지는 모델 config와 benchmark handoff로 별도 확인해야 한다.
- 실제 benchmark 평가에만 `--registry reports/evaluation_registry.csv`를 추가해 등록할 수 있다. 기존 registry schema가 다르면 덮어쓰지 않고 오류를 낸다. 중복 `(run_id, split)`도 거부한다. 여러 실행의 등록은 순차적으로 수행한다.
- main의 `reports/run_registry.csv`는 학습 기록이며 열 구조가 다르다. 이를 덮어쓰지 않고 평가 registry를 따로 생성하고 `run_id`로 연결한다.
- 평가 registry의 `code_hash`는 평가 코드, `config`는 평가 명령이다. 모델 학습 코드/hash·예산·실패 로그는 Seok Hwan이 제공한 run config와 함께 보관해야 한다.
- 모든 입력을 메모리에 올리는 full-candidate 구현이다. v1.1의 2,926,152행 입력으로 실제 실행했으며 더 큰 후보집합의 성능·메모리는 별도 확인한다.

## Python 연결

```python
from evaluation import evaluate, popularity_scores

scores = popularity_scores(train_pairs, candidates, candidate_version="C2-v1")
result = evaluate(scores, candidates, splits, split="validation", candidate_version="C2-v1")
print(result.summary["macro"]["all"])
```

`evaluate`는 결과만 반환한다. 파일 hash·환경·run metadata를 포함한 저장과 registry 등록은 CLI가 담당한다.
지표는 불완전하게 관측된 임상 진입 라벨에 대한 순위 성능이며, 약물 효능이나 true negative를 입증하지 않는다.
