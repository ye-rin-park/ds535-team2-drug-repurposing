# Head/tail 약물 기준 (Benchmark v1.2.1) — 2026-11-30, 예린

**목적**: 약물 인기도 층별 평가용 팀 공통 기준. R6(약물 인기도 축), R8, R9가 같은 정의를 쓴다. 라벨은 그대로이고 재학습 없이 기존 평가 결과로 계산한다.

## 정의
- 약물 인기도 = train 정답 쌍 수 (`drugs.parquet`의 `train_degree`와 같음)
- **head = train_degree ≥ 24** (274개, train 약물 2,632개의 상위 10.4%), **tail = 나머지** (C2 후보 중 2,358개)
- 24는 R1의 "상위 10%"(263번째 약물의 인기도)다. 인기도가 24로 같은 약물 12개를 한쪽으로 몰기 위해 개수가 아니라 기준값으로 정했다.

## 파일
| 파일 | 내용 |
|---|---|
| `drug_head_tail.csv` | 약물 7,957개: `drug_index, drug_id, drug_name, train_degree, in_C2, popularity_rank, drug_group` |
| `eval_pairs_head_tail.csv` | val·test 정답 쌍 2,717개: `split, disease_index, drug_index, …, drug_group, disease_cohort(warm/cold)` |
| `head_tail_counts.csv` | split × cohort × head/tail 쌍 수와 질병 수 |
| `popularity_positive_ranks.parquet` | Popularity 기준선의 정답 순위 (val·test, known+unknown filter, C2). **레포에는 없음** (parquet는 gitignore) — 스크립트를 실행하면 생성됨 |
| `make_head_tail.py` | 위 파일 생성: `python -I make_head_tail.py <Benchmark_v1.2.1 폴더> <출력 폴더>` |

## test 구성
| cohort | head 쌍 (질병) | tail 쌍 (질병) |
|---|---|---|
| all (660) | 944 (499) | 893 (405) |
| warm (590) | 865 (449) | 858 (378) |
| cold (70) | 79 (50) | **35 (27)** |

## Popularity 기준선 (test, Recall@20, 질병 macro)
- 전체 0.1385 — 공식 값과 일치 (검증)
- **head 0.229 / tail 0.000** (cold: head 0.461 / tail 0.000)
- Popularity의 상위 20개는 전부 head 약물이라 tail Recall은 정의상 0이다. 그래서 tail에서는 "Popularity보다 나은가"가 아니라 **모델끼리 또는 처방 전후(예: R9 α vs α=0)** 를 비교해야 한다.

## 계산 방법
1. 모델 평가 폴더의 `positive_ranks.parquet`(공식 `evaluate-run` 산출물, 전체 후보 기준 정답 순위)를 읽는다.
2. `eval_pairs_head_tail.csv`와 (disease, drug)로 합쳐 `drug_group`을 붙인다. ID는 PrimeKG node index(문자열이면 int로 변환).
3. 질병마다 head 정답과 tail 정답 각각의 Recall@K = (rank ≤ K인 정답 수) / (그 그룹 정답 수)를 구하고, 그 그룹 정답이 1개 이상인 질병끼리 평균낸다.
4. 비교는 같은 질병 집합에서 질병 단위 paired bootstrap (공식 규약과 같음).

주의: cold의 tail 정답은 35쌍(27개 질병)뿐이라 신뢰구간이 넓다.
