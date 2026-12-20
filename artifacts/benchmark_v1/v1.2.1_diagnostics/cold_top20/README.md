# Cold 질병 top-20 목록 비교 (Benchmark v1.2.1) — 2026-12-19, 지현

Final report Appendix F (Table 12). cold test 질병 70개의 top-20 목록이 질병마다 얼마나 다른지 본다.

```bash
python artifacts/benchmark_v1/v1.2.1_diagnostics/cold_top20/table12_cold_top20_variation.py
```

| Model | Pairwise overlap | Distinct drugs | Overlap with Popularity | Cold Recall@20 |
| --- | --- | --- | --- | --- |
| Popularity | 0.97 | 25 | 1.00 | 0.3116 |
| R-GCN + KG contrast | 0.68–0.92 | 30–59 | 0.48–0.68 | 0.3079 |
| TxGNN-lite | 0.74–0.94 | 24–73 | 0.57–0.67 | 0.2957 |
| DRDM-lite | 0.31–0.42 | 113–180 | 0.30–0.34 | 0.2486 |
| LightGCN | 0.06 | 508–539 | 0.09–0.12 | 0.0694 |

- Pairwise overlap: 두 cold 질병의 목록이 겹치는 비율의 평균 (2,415쌍 전부)
- Distinct drugs: 70개 목록에 나오는 서로 다른 약 수 (최대 1,400)
- Overlap with Popularity: 같은 질병의 Popularity top-20과 겹치는 비율의 평균
- 범위는 seed 0, 1, 2의 최소–최대. seed별 값은 `cold_top20_variation.csv`.

입력은 `../topk_test/`의 top-50 목록(N0)이다.
