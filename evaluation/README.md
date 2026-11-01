# evaluation/ — 공통 evaluator & 추천 기준선

**담당:** Chanhyeok Park · 리뷰: Ye Rin (후보·split), Seok Hwan (score 입력)

현재 상태: `ranking-v1-draft` 구현, synthetic fixture로 검증했다.
2026-11-01에 최신 main을 반영했다. 실제 데이터는 benchmark v1.1이며 아래 입력 대응을 사용한다.
실제 패키지와 모델 score의 로컬 수령·로드 검증, 팀 protocol 동결은 아직 완료하지 않았다.

## 실제 benchmark 입력

[handoff](../artifacts/benchmark_v1/handoff.md) 3절 기준으로 별도 `candidates.parquet`/`splits.parquet`는 없다.
- `runs/<run_id>/scores.parquet`: `disease_id, drug_id, score` (ID 공간 확인 필요)
- `data/pairs.parquet`: 관측 positive와 `split` 열
- `data/drugs.parquet`: `in_C1`/`in_C2` 후보 약물 플래그
- `data/diseases.parquet`: `val_query`/`test_query` 질의 질병 플래그
- 공용 `load_benchmark.py`는 패키지에 포함되며 Git에는 없다. 실제 로더와의 일치 검사는 수령 후 진행한다.


## 찬혁이 지금 할 일 (2026-10-26 기준)

| 일정 | 할 일 | 현재 상태 / 필요한 입력 |
| --- | --- | --- |
| 오늘 10/26, 18:00 의견 확인 | 결정 6(후보), 9(지표) 및 동점·분모·coverage 규칙 검토 | 아래 구현 규칙을 제안안으로 준비. 후보 C2 유지, 후보 밖 정답은 coverage로 공개. 팀 확인 필요 |
| 오늘 | popularity, random, 공통 evaluator, 손계산 테스트 준비 | 코드 구현·fixture 검증 |
| 10/27 | benchmark rc로 로드 확인 → popularity/무작위 실행 → evaluator 인계 | Ye Rin: candidates, splits, 필요 시 pairs, schema/version/checksum/handoff |
| 10/27–29 | graph N0/N1/N2 점수에 같은 evaluator 적용 | Seok Hwan: 전체 후보 scores + 모델 config/seed/run ID. rc 확인 10/27 15:00, v1 확인 23:59 목표 |
| 10/28–30 | seed별 공통 비교표, warm/cold와 coverage, 첫 비교 발표 | `summarize`로 표 생성. 모델·학습 예산 일치는 별도로 config 검토 |
| 11/02 18:00 | 보고서 [5] 지표, [6] 비교표 인계 | 실제 완료 run만 사용; 미실행/누락 seed 명시 |
| 11/03–05 | 대표 비교 재현, 표·본문·run ID 대조 | 11/05 18:00 내부 완료 |

근거: [팀 타임라인](../docs/team_timeline.md), [protocol 초안](../docs/protocol_v1.md).
결정 3(날짜)·4(날짜 없는 쌍)에도 찬혁이 참여하므로 예린/지현의 확정안을 함께 확인한다.
구체적인 [규칙 검토·남은 일정·보고서 [5] 초안·관련연구 검토표](../reports/chanhyeok_evaluation_notes.md)도 준비했다.
공통 책임인 관련연구 기여와 교차 검토, 코드 PR/담당자 리뷰도 남은 일정에 포함한다.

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
재실행 시 `runs/evaluation_demo_2`처럼 다른 이름을 준다. `runs/`는 git 제외 대상이다.

## 입력 계약 — 팀원에게 전달할 열

| 입력 | 필수 열 | 의미 |
| --- | --- | --- |
| `candidates.parquet` | `disease_id, drug_id` | 필터 전 질병별 전체 후보 쌍. 한 쌍당 한 행 |
| `scores.parquet` | `disease_id, drug_id, score` | candidates와 정확히 같은 쌍. 큰 점수가 높은 순위 |
| `splits.parquet` | `disease_id, drug_id, split` | 관측 positive 쌍만. `train`, `validation`(`val`도 허용), `test` |
| 대체 split 형식 | `pair_id, split` | `--pairs pairs.parquet`로 연결. pairs에는 `pair_id, disease_id, drug_id` 필요 |
| `train_pairs.parquet` | `disease_id, drug_id` | popularity 학습용 **train 전용** positive. `split`이 있으면 전부 `train`이어야 함 |

- ID는 같은 namespace의 정수(PrimeKG index) 또는 문자열이다. 정수는 문자열로 변환하며, float/결측/빈 ID는 거부한다. CSV의 `001`, `NA`도 그대로 보존한다.
- 후보·score의 `candidate_version` 열은 권장한다. 없으면 명시적인 `--candidate-version`을 사용하고, 있으면 모든 행이 인자와 일치해야 한다.
- 후보 목록이 전역 drug ID나 생성 규칙 형식이면, Ye Rin과 schema를 맞춘 뒤 질병별 명시적 쌍으로 변환한다. evaluator가 후보를 임의로 확장/축소하지 않는다.
- `splits`/train 입력에 `label_state`가 있으면 전부 `positive`, `label`이 있으면 전부 `1`이어야 한다. 같은 쌍의 중복·구간 충돌은 오류다.
- 후보 중복, 빠진/추가 score, NaN/무한 score, version 불일치는 오류다. 나중에 필터될 known positive에도 score가 있어야 한다.
- CSV/TSV도 입력할 수 있지만, 팀 인계와 생성 출력은 Parquet을 권장한다.
- 최종 schema가 아직 없으므로 이 계약은 구현 제안이다. 데이터 열 이름을 추측해 조용히 바꾸지 않는다.

## 구현한 평가 규칙

1. **Filtered ranking:** validation은 train positive 제외. test는 train+validation positive 제외. 미래 positive를 앞 구간 후보에서 제외하지 않는다.
2. **동점:** score 내림차순 → 문자열로 정규화한 `drug_id` 사전순 오름차순. 숫자 ID도 `"10" < "2"`로 정렬한다. 입력 행 순서에 영향받지 않는다. ID 순서에 따른 동점 효과가 있으므로 질병별 동점 후보 수도 저장한다.
3. **Recall@K:** `Top-K 안의 positive 수 / 해당 질병의 후보 안 positive 수`. 후보 밖 positive를 분모에 넣지 않고 별도 coverage로 공개한다.
4. **NDCG@K:** binary relevance, `DCG = Σ rel_i / log2(i+1)`, `IDCG = Σ(1/log2(i+1)), i=1..min(K,n_positive,n_candidate)`. 이 둘의 비율이다.
5. **MRR:** 전체 순위에서 첫 positive 순위의 역수. K에서 자르지 않는다.
6. **작은 후보집합:** `effective K=min(K, 필터 후 후보 수)`. Recall 분모는 후보 안 positive 수 그대로다.
7. **평가 질병:** 해당 구간 **후보 안 positive ≥1**인 질병. `zero_positive`(해당 구간 정답 0개), `no_candidate_positive`(정답이 전부 후보 밖)는 구분해 보고하며 macro에서 제외한다. 정의할 수 없는 값은 CSV 빈칸/JSON `null`; 임의로 0으로 바꾸지 않는다.
8. **Macro:** 평가 가능한 질병에 동일 가중치. 전체와 train positive 유무에 따른 warm/cold를 별도로 보고한다. 약물 인기도 구간별 분석은 Dongbeen과 bin 계약 후 연결할 후속 작업이다.

Coverage 정의:

- score coverage: 전달된 전체 후보 쌍 중 score가 있는 비율. 현재 엄격 모드는 100%만 허용한다.
- positive coverage: 해당 구간 전체 positive 쌍 중 후보 안 positive 쌍 비율. 후보가 아예 없는 질병의 positive도 분모에 포함한다.
- disease coverage: 해당 구간 positive가 있는 전체 질병 중 후보 안 positive가 있는 질병 비율.
- catalog coverage@K: 평가 질병의 Top-K에 등장한 서로 다른 약물 수 / 같은 평가 질병의 필터 후 후보 약물 합집합 크기.
- 필터 전후 후보 수, 평가/제외 질병 수, 후보 밖 정답 수, warm/cold별 질병 수도 저장한다.

손계산 예제: 필터 후 정답 순위가 `[1,3]`이면 Recall@2=1/2,
NDCG@2=`1/(1+1/log2(3))`, MRR=1. 상세 검증은 [테스트](../tests/test_evaluation.py)에 있다.

## 실제 데이터 인계 후 실행

먼저 benchmark의 schema, protocol 동결 여부, 날짜/누수 검사, checksum을 확인한다.
다음의 `benchmark_v1`, `C2-v1`은 **실제 인계 version으로 교체**한다.
train 파일 내 날짜·후보 eligibility를 이 evaluator가 대신 검증하지는 않는다.
특히 현재 초안의 train에는 날짜 없는 근거가 포함될 수 있고, C2 약물 수·degree·warm/cold도 그 가정의 영향을 받는다.
`train-only` 입력 검사는 과거 가용성의 검증과 같지 않다.

**27일 수령 직후에는 입력 점검부터 실행한다.** 팀의 `받음` 응답 대신 로드 성공/실패 로그를 공유하는 용도다.

```bash
.venv/bin/python -m evaluation check-inputs \
  --candidates artifacts/benchmark_v1/candidates.parquet \
  --splits artifacts/benchmark_v1/splits.parquet \
  --candidate-version C2-v1 --data-kind benchmark \
  --out-dir runs/input_check_rc
# pair_id split이면 --pairs artifacts/benchmark_v1/pairs.parquet 추가
# 모델 점수 인계 시 --scores runs/<run_id>/scores.parquet 추가
```

`input_checks.json`과 읽기 쉬운 `input_checks.md`에 파일 경로·계산한 SHA-256·입력 형식·중복/구간 충돌·후보 coverage·실패 사유를 남긴다.
파일이 없어도 실패 보고서를 저장하고 종료 코드 2를 반환한다. 출력 폴더를 덮어쓰지 않으며 rc와 v1은 별도 폴더로 확인한다.
Full benchmark 인계에는 train/validation/test 각각 positive가 존재하고 val/test에 평가 가능한 질병이 있어야 한다.
`input_contract_passed`는 이 입력 계약 검사를 통과했다는 뜻이다. 제공자 checksum 일치, 날짜·unknown-time 적합성,
graph 마스킹, 학습 예산, 팀 protocol 동결은 `skipped`이며 별도로 확인한다. 모델 성능은 계산하거나 registry에 등록하지 않는다.

```bash
# 1. 명시적 데이터 준비 단계. baseline 자체는 held-out 파일을 읽지 않는다.
.venv/bin/python -m evaluation prepare-train \
  --splits artifacts/benchmark_v1/splits.parquet \
  --out runs/inputs_v1/train_pairs.parquet
# splits가 pair_id 형식이면 위 명령에 --pairs artifacts/benchmark_v1/pairs.parquet 추가

# 2. cutoff 이전 positive의 약물별 질병 수로 popularity 점수 생성
.venv/bin/python -m evaluation baseline \
  --method popularity --train-pairs runs/inputs_v1/train_pairs.parquet \
  --candidates artifacts/benchmark_v1/candidates.parquet \
  --candidate-version C2-v1 --seed 0 --out-dir runs/popularity_s0

# 3. 우선 validation으로 연결 확인. test는 설정을 고정한 뒤 별도 실행
.venv/bin/python -m evaluation evaluate \
  --scores runs/popularity_s0/scores.parquet \
  --candidates artifacts/benchmark_v1/candidates.parquet \
  --splits artifacts/benchmark_v1/splits.parquet \
  --candidate-version C2-v1 --data-version benchmark_v1 \
  --split validation --run-id popularity_s0 --model popularity \
  --condition baseline --seed 0 --data-kind benchmark \
  --out-dir runs/popularity_s0/validation
# pair_id split이면 evaluate에도 --pairs를 추가

# 4. random baseline은 --train-pairs 없이 실행, seed 0/1/2로 반복
.venv/bin/python -m evaluation baseline \
  --method random --candidates artifacts/benchmark_v1/candidates.parquet \
  --candidate-version C2-v1 --seed 0 --out-dir runs/random_s0
```

Graph 점수도 위 `evaluate`에 동일 후보·split을 주고 `--model <encoder 이름> --condition N0`(N1/N2),
실제 run ID와 seed를 지정하면 된다. `--split test`와 별도의 출력 디렉터리로 test를 평가한다.
popularity는 train positive의 약물별 서로 다른 질병 수이며, train에서 보지 못한 약물은 0점이다.
이 기준선은 결정적이므로 seed 반복으로 독립적인 불확실성을 주장하지 않는다.
random은 `(seed,disease_id,drug_id)`의 SHA-256 기반 점수로 행 순서나 후보 부분집합이 달라져도 동일 쌍의 점수가 같다.

## 출력과 결과표

| 파일 | 내용 |
| --- | --- |
| baseline `scores.parquet`, `config.yaml` | 전체 후보 점수, seed, 입력 경로/hash, 코드 hash, 환경, 명령 |
| evaluation `per_disease.csv` | 질병별 지표·분모·warm/cold·coverage·제외 사유 |
| evaluation `topk.parquet` | 최대 K까지의 약물·score·rank·관측 정답 여부. 후보 질병 전체 포함 |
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
- 실제 benchmark 평가에만 `--registry reports/run_registry.csv`를 추가해 등록할 수 있다. 기존 registry schema가 다르면 덮어쓰지 않고 오류를 낸다. 중복 `(run_id, split)`도 거부한다. 여러 실행의 등록은 순차적으로 수행한다.
- registry의 `code_hash`는 평가 코드, `config`는 평가 명령이다. 모델 학습 코드/hash·예산·실패 로그는 Seok Hwan이 제공한 run config와 함께 보관해야 한다.
- 모든 입력을 메모리에 올리는 full-candidate 구현이다. 대규모 실데이터 성능·메모리는 인계 후 확인한다.

## Python 연결

```python
from evaluation import evaluate, popularity_scores

scores = popularity_scores(train_pairs, candidates, candidate_version="C2-v1")
result = evaluate(scores, candidates, splits, split="validation", candidate_version="C2-v1")
print(result.summary["macro"]["all"])
```

`evaluate`는 결과만 반환한다. 파일 hash·환경·run metadata를 포함한 저장과 registry 등록은 CLI가 담당한다.
지표는 불완전하게 관측된 임상 진입 라벨에 대한 순위 성능이며, 약물 효능이나 true negative를 입증하지 않는다.
