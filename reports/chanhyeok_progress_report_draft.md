# Progress report — evaluation contribution (Chanhyeok, 2026-11-01)

This draft supplies evaluation content for sections [5] and [6]. A scoped evaluation contribution, including the reproduced v1.1 baseline confidence intervals, was inserted into [the shared Google Doc](https://docs.google.com/document/d/1Ud-ab8c1PQgWXeKxtz1nvYcgDcC7eWmTVhnxeiwkvSs) on November 1 and read back for verification. Other contributors' sections were preserved. The full `PROGRESS_REPORT_OUTLINE.md` assigns Chanhyeok the metric description in [5] and replacement of the existing R3/R4/R5 tables in [6], after Seok Hwan evaluates the model checkpoints. The baseline table below is supporting evidence, not completion of those model comparisons.

**Version scope:** all measured numbers below are v1.1 temporal results. The October 30 presentation describes a v1.2 rebuild with changed known/unknown labels, C2 candidates, and three evaluation filters. The filter contract and adapter are now implemented and tested with fixtures, but the real v1.2 package has not been received or verified. Confirm the report's main dataset version before adopting this text. Metric-only reevaluation of v1.1 checkpoints does not require retraining; the presentation explicitly calls for retraining on v1.2's changed positives and negatives.

## [5] Experimental setup: evaluation

We evaluate disease-specific drug rankings for newly observed clinical-entry associations using Benchmark v1.1. The benchmark has a training cutoff of June 30, 2021, a validation endpoint of December 31, 2022, and a test endpoint of September 30, 2026. Its primary C2 universe contains 2,852 drugs. The validation and test sets contain 1,429 and 2,815 new positive pairs across 561 and 838 disease queries, respectively. Training includes 3,405 undated known-positive pairs as specified in the received v1.1 package. This is a retrospective temporal-label evaluation, not a claim of strict prospective validity or drug efficacy.

The common evaluator requires scores for every pair in the fixed C2 universe crossed with the union of validation and test query diseases: 1,026 diseases and 2,926,152 pairs. Before ranking, training positives are filtered for validation; training and validation positives are filtered for test. Undated known positives remain in these filters. Candidate IDs, labels, input hashes, evaluator rules, and score coverage are checked consistently across runs. The received package passed all eight supplied Parquet checksums and its manifest check. Candidate sets, training positives, and every query's target and filter sets were also compared with the provider's shared loader.

Our main metric family is disease-macro Recall@K and NDCG@K with K in {10, 20, 50}; untruncated MRR is auxiliary. We additionally report warm/cold disease results, candidate-positive coverage, and the number of contributing diseases. Random-baseline results use seeds {0, 1, 2}, reporting their mean and sample standard deviation. Popularity ranks drugs by the number of distinct training-positive diseases and is deterministic, so it is evaluated once. Its counts match the provider's `train_degree` for all 7,957 drugs in the catalog.

**Evaluation rules finalized by Chanhyeok Park on November 1:** ties use numeric global `drug_index` order, and Recall includes all observed split positives, including those outside C2. NDCG uses an ideal list of length min(K, all observed positives, eligible candidate count). Diseases whose positives are all outside the candidate set contribute zero; diseases with no positive in the split are excluded and counted separately. These rules match the previously evaluated RC convention and supersede the October 29 proposal. The Python API and CLI now default to `all-positive-index`. Finalization occurred after preliminary baseline and AUROC inspection; the comparison with the earlier rule proposal is exploratory, not preregistered. See the [final evaluation protocol](../docs/evaluation_protocol_20261101.md).

For subsequent model/checkpoint selection, the evaluation criterion is maximum validation macro NDCG@20, with ties resolved by the earliest epoch. Existing checkpoints must retain their actual selection history; this criterion does not imply they have already been reselected. The report's main dataset version and the modeling owner's run metadata remain separate integration items.

## [6] Preliminary experimental results

The following results were computed directly on the received v1.1 package on November 1. They use the RC convention, whose mathematical rules were subsequently finalized as described above, and all 838 test query diseases, including 741 warm and 97 cold diseases. There are 2,789 in-C2 positives out of 2,815 test positives (99.0764%); 26 positives are outside the candidate universe. One test disease has no in-C2 positive. Original result metadata are preserved; different profile names or evaluator hashes are not silently combined.

| Baseline | Recall@10 | Recall@20 | Recall@50 | NDCG@10 | NDCG@20 | NDCG@50 | MRR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Popularity | 0.106975 | 0.161763 | 0.254804 | 0.070502 | 0.087600 | 0.112315 | 0.104084 |
| Random, 3-seed mean | 0.004240 | 0.008093 | 0.021838 | 0.002438 | 0.003587 | 0.006999 | 0.007934 |

For random ranking, the sample standard deviations of Recall@20, NDCG@20, and MRR are 0.001030, 0.000322, and 0.000751. Complete seed statistics, validation results, and warm/cold breakdowns are in [baseline_v11_summary.csv](baseline_v11_summary.csv). Popularity is substantially above random on these metrics, establishing a baseline that learned models must be compared against. These results alone do not establish whether a knowledge-graph encoder or an ambiguity-aware sampler improves ranking.

The modeling branch contains reported AUROC values for R-GCN, BPR-MF, and LightGCN under N0–N3 and three seeds. These are model-author reports, not results reproduced by the shared ranking evaluator. Their full-candidate score exports are still required before a common Recall/NDCG/MRR model comparison can be reported. The `n_queries` column in that AUROC file equals the positive-pair counts, so it must not be used as the denominator for disease-macro reporting.

As a rule-sensitivity check, the same popularity scores evaluated under the earlier Chanhyeok proposal give Recall@20=0.162461 and NDCG@20=0.087869 over 837 evaluable test diseases. This difference reflects denominator, query-inclusion, and tie conventions, not a model improvement. The two conventions must not be mixed in a model comparison table.

## Confidence intervals and preliminary strata

The updated evaluator reproduced all prior macro metrics and coverage in eight v1.1 baseline evaluations. Disease-cluster bootstrap (2,000 resamples, seed 0) gives the following test macro intervals:

| Baseline | Recall@20 [95% CI] | NDCG@20 [95% CI] | MRR [95% CI] |
| --- | --- | --- | --- |
| Popularity | 0.161763 [0.142122, 0.182663] | 0.087600 [0.076178, 0.100136] | 0.104084 [0.089208, 0.119848] |
| Random, mean of seeds 0/1/2 | 0.008093 [0.005494, 0.010962] | 0.003587 [0.002536, 0.004703] | 0.007934 [0.006250, 0.009816] |

Seeds are averaged within each disease before disease resampling. These CIs condition on the observed seed set; the seed SDs above are separate. Paired model-minus-Popularity and N-condition contrasts are implemented with shared disease resamples. This is the finalized evaluator aggregation convention; the statistics owner should reconcile it with earlier pooled AUROC analyses when integrating learned-model results. [All intervals](baseline_v11_cluster_bootstrap.csv), [paired baseline differences](baseline_v11_paired_bootstrap.csv).

Train-only disease-popularity × drug-popularity strata were run for Popularity and Random seed 0, preserving full-candidate ranks. The evaluation defaults, finalized on November 1, request four positive-degree quantile bins plus a cold group and suppress performance estimates for cells with fewer than 10 diseases. Equal degrees remain together, so the number of bins may decrease. These diagnostic bins do not change the training sampler's bins. No genetic tags were supplied. These single-run stratified intervals are not across-seed model evidence. [Popularity strata](baseline_v11_popularity_strata.csv), [NDCG@20 heatmap](baseline_v11_popularity_heatmap_ndcg20.svg).

## Remaining integration before submission

- Receive and verify the official v1.2 package/loader if selected for the main report. Known+Unknown primary, Known-only sensitivity and unfiltered supplementary evaluation are implemented; real package parity remains unverified. Retain all v1.1 results under their original version.
- Obtain the actual random-matched split inputs for R4. `prepare-inputs` and `evaluate-run --prepared-dir` now accept that supplied split, without inventing or reshuffling labels.
- Replace the existing R3/R4/R5 tables with model ranking results, rather than treating the separate baseline table above as the final contribution. Request raw logits to avoid sigmoid-saturation ties.
- Share the implemented per-disease bootstrap and paired contrasts with Seok Hwan, the statistics owner. Cross-split significance of a difference in lift is not implemented; the R4 export contains separate split estimates.
- Evaluate learned-model exports with the same candidate IDs, evaluator profile, and split hashes. Distinguish temporary N0 runs from runs using the official fixed negative sets.
- Use the N0–N3 2×2 interpretation: N0 neither control, N1 popularity only, N2 ambiguity only, N3 both. The comparison N3 versus N1 examines ambiguity control while matching popularity.
- Combine the ranking results with the sampling owner's popularity-bin analysis and sample counts; do not recompute separate within-bin rankings as though they were the same task.
- Apply the finalized evaluation rules and obtain the actual checkpoint-selection history. Any v1.2 data changes require separate versioned evaluation.
- Retain the benchmark's limitations: incomplete clinical-entry labels, undated training assumptions, and upstream mapping/publication-time issues reported in the team's manual audit.

Evidence: [receipt and checks](benchmark_v11_receipt.json), [per-run summaries](baseline_v11_summaries.json), [evaluation registry](evaluation_registry.csv), [rule comparison](baseline_v11_rule_comparison.csv), and [November 1 handoff/status](status/2026-11-01_chanhyeok.md).
