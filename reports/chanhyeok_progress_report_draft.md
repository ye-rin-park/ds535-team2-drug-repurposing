# Progress report — evaluation contribution (Chanhyeok, 2026-11-01)

This draft supplies evaluation content for sections [5] and [6]. It has not been inserted into the shared Google Doc. The full section-owner breakdown in the KakaoTalk attachment `PROGRESS_REPORT_OUTLINE.md` was not available in the exported transcript.

## [5] Experimental setup: evaluation

We evaluate disease-specific drug rankings for newly observed clinical-entry associations using Benchmark v1.1. The benchmark has a training cutoff of June 30, 2021, a validation endpoint of December 31, 2022, and a test endpoint of September 30, 2026. Its primary C2 universe contains 2,852 drugs. The validation and test sets contain 1,429 and 2,815 new positive pairs across 561 and 838 disease queries, respectively. Training includes 3,405 undated known-positive pairs as specified in the received v1.1 package. This is a retrospective temporal-label evaluation, not a claim of strict prospective validity or drug efficacy.

The common evaluator requires scores for every pair in the fixed C2 universe crossed with the union of validation and test query diseases: 1,026 diseases and 2,926,152 pairs. Before ranking, training positives are filtered for validation; training and validation positives are filtered for test. Undated known positives remain in these filters. Candidate IDs, labels, input hashes, evaluator rules, and score coverage are checked consistently across runs. The received package passed all eight supplied Parquet checksums and its manifest check. Candidate sets, training positives, and every query's target and filter sets were also compared with the provider's shared loader.

Our main metric family is disease-macro Recall@K and NDCG@K with K in {10, 20, 50}; untruncated MRR is auxiliary. We additionally report warm/cold disease results, candidate-positive coverage, and the number of contributing diseases. Random-baseline results use seeds {0, 1, 2}, reporting their mean and sample standard deviation. Popularity ranks drugs by the number of distinct training-positive diseases and is deterministic, so it is evaluated once. Its counts match the provider's `train_degree` for all 7,957 drugs in the catalog.

**Provisional edge-case convention for the numbers below:** we apply the received v1.1 RC convention of numeric `drug_index` order for tied scores and include positives outside C2 in the Recall denominator. Consistently with that full-positive interpretation, NDCG uses all observed positives in its ideal ranking and diseases with only out-of-candidate positives contribute zero. These latter implementation details and the difference from Chanhyeok's October 29 proposal remain to be explicitly reconciled by the team. Results under the alternative proposal are kept separate. Model-selection use of validation NDCG@20 is still under review by the modeling owner; it is not described here as a finalized checkpoint-selection rule.

## [6] Preliminary experimental results

The following results were computed directly on the received v1.1 package on November 1. They use the provisional RC convention described above and all 838 test query diseases, including 741 warm and 97 cold diseases. There are 2,789 in-C2 positives out of 2,815 test positives (99.0764%); 26 positives are outside the candidate universe. One test disease has no in-C2 positive.

| Baseline | Recall@10 | Recall@20 | Recall@50 | NDCG@10 | NDCG@20 | NDCG@50 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Popularity | 0.106975 | 0.161763 | 0.254804 | 0.070502 | 0.087600 | 0.112315 | 0.104084 |
| Random, 3-seed mean | 0.004240 | 0.008093 | 0.021838 | 0.002438 | 0.003587 | 0.006999 | 0.007934 |

For random ranking, the sample standard deviations of Recall@20, NDCG@20, and MRR are 0.001030, 0.000322, and 0.000751. Complete seed statistics, validation results, and warm/cold breakdowns are in [baseline_v11_summary.csv](baseline_v11_summary.csv). Popularity is substantially above random on these metrics, establishing a baseline that learned models must be compared against. These results alone do not establish whether a knowledge-graph encoder or an ambiguity-aware sampler improves ranking.

The modeling branch contains reported AUROC values for R-GCN, BPR-MF, and LightGCN under N0–N3 and three seeds. These are model-author reports, not results reproduced by the shared ranking evaluator. Their full-candidate score exports are still required before a common Recall/NDCG/MRR model comparison can be reported. The `n_queries` column in that AUROC file equals the positive-pair counts, so it must not be used as the denominator for disease-macro reporting.

As a rule-sensitivity check, the same popularity scores evaluated under the earlier Chanhyeok proposal give Recall@20=0.162461 and NDCG@20=0.087869 over 837 evaluable test diseases. This difference reflects denominator, query-inclusion, and tie conventions, not a model improvement. The two conventions must not be mixed in a model comparison table.

## Remaining integration before submission

- Evaluate learned-model exports with the same candidate IDs, evaluator profile, and split hashes. Distinguish temporary N0 runs from runs using the official fixed negative sets.
- Use the N0–N3 2×2 interpretation: N0 neither control, N1 popularity only, N2 ambiguity only, N3 both. The comparison N3 versus N1 examines ambiguity control while matching popularity.
- Combine the ranking results with the sampling owner's popularity-bin analysis and sample counts; do not recompute separate within-bin rankings as though they were the same task.
- Record the final edge-case convention and checkpoint-selection rule. Any v1.2 data changes require separate versioned evaluation.
- Retain the benchmark's limitations: incomplete clinical-entry labels, undated training assumptions, and upstream mapping/publication-time issues reported in the team's manual audit.

Evidence: [receipt and checks](benchmark_v11_receipt.json), [per-run summaries](baseline_v11_summaries.json), [evaluation registry](evaluation_registry.csv), [rule comparison](baseline_v11_rule_comparison.csv), and [November 1 handoff/status](status/2026-11-01_chanhyeok.md).
