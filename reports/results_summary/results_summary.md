# Graph Baseline Modeling — 결과 총정리 (윤석환)

> 원시 데이터/상세 산출물: `reports/r5_ranking_*`(최종 ranking 결과), `reports/r5_results.csv`/`reports/r5_reported_auroc_summary.csv`(AUROC 원본), `teamrepo/models/seokhwan_PROGRESS_LOG.md`(전체 작업 로그). 이 폴더는 그 전부를 하나의 표(`results_summary.csv`)로 모은 요약이며, 모든 수치는 재계산 없이 기존에 검증된 산출물에서 그대로 가져왔다.

## 요약 테이블 읽는 법

`results_summary.csv`는 long format이며 `stage` 컬럼으로 4개 라운드를 구분한다:

| stage | 시기 | 지표 | 조건 | 상태 |
|---|---|---|---|---|
| `R3_auroc_7models` | 10/29–10/30 | AUROC | N0(무작위) negative, temporal/random_matched 분할 | **superseded** |
| `R4_split_contrast` | 10/29 | AUROC 차이(모델−Popularity) | temporal vs random_matched | 완료(여전히 유효) |
| `R5_auroc_N0N3` | 10/29–10/30 | AUROC | N0~N3(popularity/ambiguity 요인설계), temporal | **superseded** |
| `R5_ranking_final` | 11/3 | Recall@{10,20,50}, NDCG@{10,20,50}, MRR | N0~N3, temporal | **final** |

**`R5_ranking_final`이 현재 유일하게 유효한 모델 비교 기준이다.** 앞의 세 stage는 전부 "AUROC vs 1:1 샘플된 negative" 기준이었고, 11/1 평가 규칙 확정 이후 "전체 C2 후보(2,852개 약물) 대상 순위"로 재평가하면서 `status=superseded_by_R5_ranking`로 표시했다 — 틀린 계산은 아니지만, **같은 모델 간 상대적 우열 관계가 바뀐 경우가 있어** 최종 결론으로 인용하면 안 된다 (아래 3절).

## 1. 왜 두 세대의 결과가 공존하는가

- **R3/R4/R5-AUROC (~10/28–10/30)**: 평가 규칙이 최종 확정되기 전, 모델마다 1:1로 샘플된 negative 집합에 대한 AUROC로 비교했다. 이 지표는 "후보 1개 뽑아서 양성과 비교했을 때 구분이 되는가"만 보기 때문에, 실제 서비스 상황(약 2,852개 약물 후보 전체를 놓고 랭킹을 매기는 것)과는 다르다.
- **R5-ranking (11/3, 최종)**: 찬혁 님이 작성한 공용 `evaluation/` 패키지가 11/1 `all-positive-index` 프로파일로 확정·merge된 뒤, 전체 C2 후보 2,852개 × 평가 대상 질병 1,026개 전수(2,926,152쌍)에 대해 Recall@K/NDCG@K/MRR로 재평가했다. 이게 논문·보고서에 실제로 실릴 "진짜" 순위 성능이다.

## 2. 최종 결과 (R5_ranking_final, Recall@20 기준 요약)

| 모델 | N0 | N1 (popularity 통제) | N2 (ambiguity 통제) | N3 (둘 다) |
|---|---|---|---|---|
| Popularity (baseline) | 0.1618 [0.1421, 0.1827] | — | — | — |
| Degree-product (baseline) | 0.1340 [0.1163, 0.1532] | — | — | — |
| **LightGCN** | 0.1942 [0.1742, 0.2139] | **0.2272 [0.2062, 0.2489]** | 0.1887 [0.1687, 0.2081] | **0.2217 [0.1999, 0.2430]** |
| R-GCN | 0.1289 [0.1149, 0.1446] | **0.0053 [0.0033, 0.0076]** | 0.1350 [0.1205, 0.1507] | **0.0065 [0.0036, 0.0100]** |
| DistMult | 0.0579 [0.0514, 0.0650] | **0.0027 [0.0016, 0.0040]** | 0.0482 [0.0417, 0.0545] | **0.0064 [0.0041, 0.0092]** |
| BPR-MF | 0.0949 [0.0843, 0.1061] | 0.0826 [0.0722, 0.0931] | 0.0956 [0.0845, 0.1061] | 0.0795 [0.0687, 0.0909] |
| TransE | 0.0950 [0.0822, 0.1093] | 0.0844 [0.0744, 0.0949] | 0.0872 [0.0748, 0.1005] | 0.0830 [0.0722, 0.0942] |

전체 지표(Recall/NDCG@{10,20,50}, MRR)는 `results_summary.csv`에 모두 있다. 각 값은 disease-cluster bootstrap(n=2000) 95% CI를 포함한다.

## 3. 핵심 발견 — AUROC 시절 서사와 달라진 점

1. **N0 조건에서조차 Popularity baseline(0.1618)을 이기는 모델은 LightGCN(0.1942)뿐이다.** R-GCN·BPR-MF·TransE·DistMult는 가장 유리한 조건에서도 단순 popularity 규칙을 못 넘는다 — AUROC 비교에서는 보이지 않던 결과.
2. **R-GCN·DistMult는 popularity 통제(N1/N3) 시 전체 후보 기준 거의 완전히 붕괴한다**(Recall@20이 무작위 수준 이하, 0.003~0.007). AUROC로는 "0.5 근처(거의 무작위)"로만 보였던 것이, 실제 순위에서는 훨씬 더 극적이다. `stratify` 분석(=`reports/r5_ranking_strata.csv`)으로 확인한 결과 cold-start 구간만이 아니라 인기도 전 구간에서 동일하게 붕괴한다.
3. **BPR-MF와 DistMult를 "둘 다 취약하다"로 묶었던 AUROC 시절 결론(R5_auroc_N0N3)은 틀렸다.** 전체 후보 랭킹에서는 BPR-MF(N1−N0 = −0.0123, CI [−0.0235,−0.0009])가 DistMult(N1−N0 = −0.0552, CI [−0.0623,−0.0486])보다 훨씬 덜 흔들린다. TransE는 N1−N0 CI가 0을 포함해(−0.0106 [−0.0256,+0.0041]) 통계적으로 뚜렷한 저하라 말하기 어렵다.
4. **LightGCN만 popularity 통제 시 오히려 개선된다**(N1−N0 = +0.0330, CI [+0.0170,+0.0489]) — 대칭 정규화 propagation이 popularity shortcut에 의존하지 않는다는 R3/R5-AUROC 시절 가설이 최종 ranking 지표에서도 재확인됐고, 이번엔 "덜 나빠짐"이 아니라 "더 좋아짐"으로 나타난다.
5. R4의 핵심 발견(시간 분할이 random-split의 popularity-leakage 보너스를 되돌린다, R-GCN−Popularity: 무작위 +0.0582 → 시간 +0.0222)은 평가 지표와 무관하게 여전히 유효하다 — AUROC 기준 결과라 `status=completed`로 별도 표시했다.

## 4. 남은 일

- `scores.parquet`(62개 run, ~871MB)는 git에 커밋하지 않고 팀 Drive로 공유 예정 — 아직 업로드 전(수동 작업 필요)
- `PAPER_RESULTS_NARRATIVE.md` 분기 F를 이 문서 3절 내용으로 갱신
- 찬혁 님에게 R3/R4/R5 표를 이 `R5_ranking_final` 결과로 교체하도록 인계 (`PROGRESS_REPORT_OUTLINE.md` 3단계 작업분담 중 마지막 단계)
- DistMult의 seed별 양봉 수렴 불안정성(N0/N2에서 seed 1개만 수렴) 원인 미해명 — 우선순위는 낮게 유지
