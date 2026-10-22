# models/ — Graph baseline & 학습 루프

**담당:** Seok Hwan Yoon · 리뷰: Dongbeen (sampler 연결), Ye Rin (데이터 입력)

## 입력
- `artifacts/benchmark_v1/graph_train.parquet`: 학습 그래프 (`head_id, relation, tail_id, ...`)
- `artifacts/benchmark_v1/splits.parquet`에서 `split == "train"`인 positive pair만 사용
- negative는 직접 만들지 않고 `sampling/`의 sampler를 호출 (N0/N1/N2 비교를 위해)

held-out(validation/test) outcome이 들어 있는 파일은 학습 코드에서 읽지 않는다.

## 출력
- `runs/<run_id>/scores.parquet`: `disease_id, drug_id, score` (+ `candidate_version`)
  - `artifacts/benchmark_v1/candidates.parquet`의 모든 (질병, 후보 약물) 쌍에 대해 점수를 낸다
- `runs/<run_id>/config.yaml`: encoder, sampler 조건, seed, 예산, data/code hash
- 실행 1건마다 `reports/run_registry.csv`에 한 줄 추가 (`runs/`는 git 제외)

## 비교 원칙
N0/N1/N2 사이에서 encoder, train positive, 후보집합, negative 수, seed 집합, 학습 예산을 동일하게 유지한다.
