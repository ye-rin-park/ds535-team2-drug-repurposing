# 추가 평가 실행 안내 — filters, R4, 통계, 층별 분석

현재 코드: `ranking-v4-final`. [11/01 평가 규칙](../docs/evaluation_protocol_20261101.md) 확정, 기본 프로필 `all-positive-index`.
v1.1은 실제 패키지·기준선으로 검증했다.
v1.2는 제공된 발표자료의 스키마/로더 API를 기준으로 구현하고 가상 데이터로 검증했다.
**실제 v1.2 패키지, 학습 모델 scores, random_matched 실제 split, 유전적 근거 태그는 아직 수령하지 않았다.**
가상 데이터 테스트 성공을 해당 실험 완료로 해석하지 않는다.

## 1. v1.2 — 패키지를 받은 뒤

공식 패키지의 `stats.json` version은 `benchmark_v1.2`여야 한다.
기존 pairs/drugs/diseases에 `primekg_treat_pairs`, `ot2106_pairs`가 필요하다.
새 `load_benchmark.py` 소스를 먼저 검토한다. 실제 실행은 checksum/manifest 검증과 공용 로더의
후보·train positive·val/test 정답·세 필터 전체를 대조하며, 불일치는 오류다.
후보 수나 Unknown 수를 발표자료 숫자로 고정하지 않는다.

```bash
.venv/bin/python -m evaluation evaluate-run \
  --benchmark-dir /path/to/Benchmark_v1.2 \
  --scores runs/ACTUAL_RUN/scores.parquet \
  --run-config runs/ACTUAL_RUN/config.yaml \
  --condition N0 --score-id-space index \
  --protocol-profile all-positive-index \
  --out-dir outputs/ACTUAL_RUN_eval
```

`ACTUAL_RUN`과 경로는 실제 파일로 교체한다. config의 data/candidate version·condition·seed는 실제 학습과 같아야 한다.
`all-positive-index`는 평가 담당이 확정한 기본값이며 기존 `v1.1-rc`와 수학적 규칙이 같다.
이 확정이 v1.2 실제 패키지 검증이나 주 데이터 버전 결정을 뜻하지 않는다. 하나의 비교표에서는 한 프로필/코드 버전만 사용한다.

기본 출력은 `known_unknown/{validation,test}`, `known/{validation,test}`, `none/{validation,test}`다.
`--filters known+unknown known` 등으로 명시적으로 범위를 줄일 수 있다.
- primary: train/이전 val + snapshot Known + Unknown 제외
- sensitivity: train/이전 val + snapshot Known만 제외
- supplementary: 필터 없음

Unknown을 train positive로 섞지 않고, snapshot에만 있는 known 관계도 train 라벨에 추가하지 않는다.
각 필터의 실제 pair hash가 결과에 남는다. 정답을 필터링하는 입력은 거부한다.
C1은 `--universe C1`, 확장 후보 민감도는 `--universe C2_incl_unknown`이며 해당 전체 후보의 별도 점수가 필요하다.

## 2. R4 random_matched / 별도 endpoint

평가기에서 분할을 새로 만들지 않는다. 모델 담당이 **실제로 학습한 분할**의 다음 파일을 내보낸다.
- `candidates.parquet`: canonical global-index `disease_id, drug_id`; val/test 질병 합집합 × 전체 후보
- `splits.parquet`: 같은 ID 열 + `split` (train/validation/test), positive만 포함
- v1.2 계열이면 `known_pairs.parquet`, `unknown_pairs.parquet`: 같은 ID 열, pair별 고유 행

```bash
.venv/bin/python -m evaluation prepare-inputs \
  --candidates exports/random_matched/candidates.parquet \
  --splits exports/random_matched/splits.parquet \
  --candidate-version ACTUAL_CANDIDATE_VERSION --data-version ACTUAL_DATA_VERSION \
  --split-mode random_matched --endpoint any_phase \
  --data-kind benchmark --out-dir outputs/random_matched_inputs

.venv/bin/python -m evaluation evaluate-run \
  --prepared-dir outputs/random_matched_inputs \
  --scores runs/ACTUAL_RUN/scores.parquet --run-config runs/ACTUAL_RUN/config.yaml \
  --condition N0 --score-id-space index --protocol-profile all-positive-index \
  --out-dir outputs/ACTUAL_RUN_eval
```

config에도 `split_mode: random_matched`를 기록한다. v1.2 export는 prepare-inputs에
`--known-pairs ... --unknown-pairs ... --filter-mode known+unknown`을 함께 준다.
Phase 2+는 해당 정답/필터를 공식 export받아 `--endpoint phase2_plus`로 별도 준비한다.
임상 단계 라벨을 임의 추측하거나 any-phase 결과를 Phase 2+로 재표기하지 않는다.

prepared 입력은 파일 hash로 검증하며 모델 config와 버전·split_mode를 대조한다.
이 검사는 파일 일관성 검사이지 random/temporal 두 실험이 과학적으로 조건 매칭됐다는 인증은 아니다.
train popularity와 cold-start도 각 분할의 train positive에서 다시 계산해야 한다.

## 3. 여러 모델/조건/seed 일괄 실행

YAML manifest는 `evaluate-run`에 넘길 인자 목록들의 리스트다. 각 결과 경로는 고유해야 한다.

```yaml
- [--prepared-dir, outputs/random_matched_inputs, --scores, runs/RUN_A/scores.parquet,
   --run-config, runs/RUN_A/config.yaml, --condition, N0, --score-id-space, index,
   --protocol-profile, all-positive-index, --out-dir, outputs/RUN_A_eval]
- [--prepared-dir, outputs/random_matched_inputs, --scores, runs/RUN_B/scores.parquet,
   --run-config, runs/RUN_B/config.yaml, --condition, N1, --score-id-space, index,
   --protocol-profile, all-positive-index, --out-dir, outputs/RUN_B_eval]
```

```bash
.venv/bin/python -m evaluation evaluate-batch --manifest exports/evaluation_runs.yaml --out-dir outputs/batch
```

한 run 실패 후에도 나머지를 처리하고 `batch_manifest.json`에 실패 이유와 완료 summary 경로를 남긴다.
일부 실패가 있으면 전체 명령은 종료 코드 2다. 모델 학습/score export는 이 명령의 작업이 아니다.

## 4. 신뢰구간·paired 비교·보고서 표

```bash
.venv/bin/python -m evaluation analyze \
  --summaries outputs/RUN_A_eval/test/summary.json outputs/RUN_B_eval/test/summary.json \
  --expected-seeds 0 1 2 --n-bootstrap 2000 --bootstrap-seed 0 \
  --out-dir outputs/ranking_report
```

실제 사용 시 전체 모델·조건·seed의 summary 경로를 나열한다. 각 summary 옆 `per_disease.csv`가 필요하다.
- 질병별 seed 평균을 먼저 계산하고 질병을 2,000회 복원 추출하여 percentile 95% CI 산출.
- CI는 관측된 seed 집합에 조건부이며 학습 무작위성 전체를 추정하지 않는다. seed 표준편차를 별도 보고.
- 모델−Popularity, N1−N0, N2−N0, **N3−N1**, N3−N2, **N3−N2−N1+N0**를 같은 질병 추출로 비교.
- 조건/모델 간 training seed 집합이 다르면 paired 비교를 거부. seed 부족은 preliminary로 표시.
- Popularity는 결정적 기준선으로 1회 허용. 다른 결정적 모델은 `--deterministic-models popularity degree_product`처럼 명시.
- 데이터·후보·정답·필터·endpoint·split_mode·평가기 코드가 다르면 별도 표로 분리.
- R4는 분할별 표와 분할 내 모델−Popularity 차이를 제공. **분할 간 차이의 유의성 검정을 수행했다고 쓰지 않는다.**
- CI가 0을 포함하면 `not_distinguished`다. 동등성 입증이나 다중비교 보정을 뜻하지 않는다.

출력: `R3_models.csv`, `R4_split_comparison.csv`, `R5_conditions.csv`, `paired_contrasts.csv`, `report.md`.
공급한 실행만 들어가므로 빈 모델/조건은 자동으로 채워지지 않는다. R3/R4 파일에는 버전/필터/분할 구분 열이 있다.
통계 담당 석환님에게 `per_disease.csv`와 `analysis_manifest.json`을 함께 전달해 규약을 확인한다.

## 5. 인기도 × 인기도, cold-start, 유전적 근거

```bash
.venv/bin/python -m evaluation stratify \
  --summary outputs/RUN_A_eval/test/summary.json \
  --train-pairs outputs/random_matched_inputs/train_pairs.parquet \
  --reference-summary outputs/POPULARITY_eval/test/summary.json \
  --n-bins 4 --min-diseases 10 --out-dir outputs/RUN_A_strata
```

유전적 근거 파일이 있으면 `--genetic-tags exports/genetic_tags.parquet`를 추가한다.
필수 열: `disease_id, drug_id, genetic_evidence`; 마지막 값은 `present/absent/missing`.
태그를 받지 않았으면 유전적 근거별 분석을 했다고 보고하지 않는다. target overlap을 근거 태그로 대체하지 않는다.

모든 순위는 전체 후보에서 계산한 원래 순위다. 셀마다 relevance/분모를 해당 층의 positive로 한정하며 후보를 다시 정렬하지 않는다.
양성의 전체 순위가 있는 `positive_ranks.parquet`가 필요하다. 상위 K 결과만으로 MRR이나 분모를 추정하지 않는다.
약물/질병 인기도는 해당 run의 train positive만 사용하며 입력 train hash를 대조한다.
0은 cold, 나머지는 train 분포 분위로 묶고 동률 degree를 나누지 않는다. cold는 임상 train 관계 0개이지 graph에 없는 노드라는 뜻이 아니다.

4개 bin/질병 10개 미만 숨김은 **11/01 확정한 평가용 진단 기본값**이다. sampler의 학습 bin과는 별도다.
표본 수와 숨김 사유는 보존한다. 같은 질병은 여러 셀에 나타날 수 있어 셀 평균을 전체 macro로 해석하면 안 된다.
각 실행의 bootstrap이며 여러 seed를 합친 CI가 아니다. 모델 간 층별 lift 차이는 같은 질병을 짝지어 계산한다.
CSV·SVG·PNG를 생성하고, 0점 기준선에 대한 비율 lift는 비워 둔다.

## 6. 지금 실제로 검증한 결과

v1.1 Popularity 1회 + Random 3 seeds × val/test 8건을 재평가했다.
기존 macro·coverage가 모두 같고, 전체/질병 warm/cold 신뢰구간 및 Popularity/Random 층별 결과를 산출했다.
[신뢰구간](../reports/baseline_v11_cluster_bootstrap.csv), [층별 결과](../reports/baseline_v11_popularity_strata.csv).
학습 모델 R3/R4/R5 결과와 실제 v1.2 실험은 입력 수령 전이다.
