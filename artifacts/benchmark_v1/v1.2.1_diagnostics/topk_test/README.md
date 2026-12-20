# Test top-50 목록 (Benchmark v1.2.1, N0)

공통 evaluator(`python -m evaluation evaluate-run`)가 쓴 `known_unknown/test/topk.parquet`을 그대로 옮긴 것. `label_audit/`와 `cold_top20/`의 입력이다.

| 파일 | 모델 |
| --- | --- |
| `popularity_N0_seed0.parquet` | Popularity |
| `lightgcn_N0_seed{0,1,2}.parquet` | LightGCN |
| `txgnn_N0_seed{0,1,2}.parquet` | TxGNN-lite |
| `drdm_N0_seed{0,1,2}.parquet` | DRDM-lite |
| `rgcn_kgcontrast0.1_N0_seed{0,1,2}.parquet` | R-GCN + KG contrast (λ = 0.1) |

열: `disease_id`, `drug_id` (PrimeKG node index), `score`, `rank` (1–50), `is_positive`, `candidate_version`. 질병 824개 × 50행.
