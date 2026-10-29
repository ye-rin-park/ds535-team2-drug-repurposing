# evaluation/ — 공통 evaluator & 추천 기준선

**담당:** Chanhyeok Park · 리뷰: Ye Rin (후보·split), Seok Hwan (score 입력)

## 입력 (실제 파일명은 `artifacts/benchmark_v1/handoff.md` 3절 대응표 참고 — `candidates.parquet`/`splits.parquet`라는 별도 파일은 없음)
- `runs/<run_id>/scores.parquet`: `disease_id, drug_id, score`
- 평가 라벨/후보: `pairs.parquet`(`split` 컬럼으로 val/test 신규 라벨) + `drugs.parquet`(`in_C1`/`in_C2`로 후보 약물 정의) + `diseases.parquet`(`val_query`/`test_query`로 평가 대상 질병 정의). `load_benchmark.eval_queries(split)`/`candidates(universe)`로 바로 로드 가능

## 출력
- 질병별 지표 + 전체 macro 평균: Recall@K, NDCG@K (주), MRR (보조). 초기값 `K = {10, 20, 50}`
- 평가 질병 수, 후보 수, coverage

## 고정할 규칙 (10/26 실험 규칙 확정 때 `docs/protocol_v1.md`에 기록)
- 동점(tie) 처리, positive가 0개인 질병의 처리, 후보 수가 K보다 적을 때의 처리
- 모든 모델·조건(N0/N1/N2)에 같은 후보 ID와 같은 evaluator를 적용
- 손계산 예제를 `tests/`에 넣어 ranking·tie·zero-positive 처리를 검증

## 기준선
- popularity/degree 추천 (train 시점 통계만 사용)
