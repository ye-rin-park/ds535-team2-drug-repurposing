# sampling/ — 학습 negative sampling / weighting (N0/N1/N2)

**담당:** Dongbeen Kim · 리뷰: Seok Hwan (학습 통합), Jihyeon (proxy 타당성), Ye Rin (train-only 특성)

## 조건
| 조건 | 내용 |
| --- | --- |
| N0 | uniform unlabeled sampling (기준선) |
| N1 | cutoff 이전 degree/exposure를 맞춘 sampling |
| N2 | ambiguity-aware sampling **또는** weighting (한 방식 먼저) |

## 인터페이스 (초안, 10/26 확정)
```python
sample_negatives(train_pairs, train_pair_features, n_neg: int, seed: int) -> DataFrame
# columns: disease_id, drug_id, weight   (N0/N1은 weight = 1.0)
```

## 원칙
- `train_pair_features.parquet`(N1/N2용 degree/exposure/ambiguity feature) 등 **cutoff 이전 정보만** 사용 — 이 파일은 아직 미생성(`artifacts/benchmark_v1/handoff.md` 5절). 그때까지는 `pairs.parquet`(`split=="train"`), `drugs.parquet`(`train_degree`, `train_degree_dated`), `diseases.parquet`(`n_train_pos`), `drug_targets.parquet`/`disease_genes.parquet`(PrimeKG 2021-06 snapshot, t_train 이전)로 직접 구성 가능
- cutoff 당시 known positive만 negative에서 제외 (미래 positive 제외 금지)
- 조건 간 negative 수 또는 유효 loss 규모를 맞추고, 차이가 있으면 기록
