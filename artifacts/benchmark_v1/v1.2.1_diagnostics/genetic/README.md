# R6 약 표적–질병 유전자 연결 태그 (유전적 근거 축, Benchmark v1.2.1) — 2026-11-30, 지현

**목적:** R6 "유전적 근거 유무" 축의 팀 공통 기준. val·test 정답 쌍마다 "약의 단백질이 그 질병의 관련 유전자와 겹치는가"를 표시한다. 라벨은 그대로이고 재학습 없이 기존 평가 결과(`positive_ranks.parquet`)에 붙여 계산한다. 형식과 계산 방법은 예린님 head/tail 기준(`../head_tail/`)과 같다.

**이 태그가 실제로 뜻하는 것 [확인]:** `drug_targets`와 `disease_genes`는 학습 그래프 `graph_train`의 drug_protein(25,468쌍)·disease_protein(80,411쌍) 관계와 정확히 같다. 따라서 `yes`는 **"학습 그래프 안에 약 → 단백질 → 질병의 2단계 경로가 있다"**는 뜻이다. 사람 유전학(OMIM, GWAS) 같은 외부 근거가 아니다. 그래서 이 태그로 답할 수 있는 질문은 "모델이 이 2단계 경로를 쓰는가"이고, "유전적으로 뒷받침되는 쌍을 더 잘 맞히는가"(Minikel et al. 2024의 의미)는 아니다. 이름은 팀 R6 계획의 "유전적 근거"를 따랐다.

확인 수준: **[확인]** 원본을 직접 열어 대조함 · **[자동]** 스크립트로 센 숫자

## 정의
- 약의 단백질: `drug_targets.parquet` (PrimeKG drug_protein, 25,653행 = 약–단백질 25,468쌍 + 같은 쌍이 두 종류로 적힌 185행). 질병의 유전자: `disease_genes.parquet` (PrimeKG disease_protein, 80,411행. PrimeKG 논문에 따르면 DisGeNET curated v7.0에서 가져옴).
- 두 정의를 나란히 제공한다. 하나를 고르지 않는다.
  - **`genetic_target` (기본)**: PrimeKG `kind == "target"`인 단백질만. Santos et al. 2017 Box 1(2쪽)은 약이 결합하거나 대사되지만 약효를 낸다고 알려지지 않은 단백질을 target으로 보지 않는데, enzyme 등을 빼는 이 정의는 그와 같은 방향이다.
  - **`genetic_any` (민감도)**: target, enzyme, transporter, carrier 모두.
- 태그 값. **정보가 없는 경우를 "겹침 없음"과 따로 둔다.**

| 값 | 뜻 |
| --- | --- |
| `yes` | 겹치는 유전자가 1개 이상 |
| `no` | 약 단백질과 질병 유전자가 모두 있는데 겹침 0 |
| `no_gene_info` | 질병의 유전자가 `disease_genes`에 0개 |
| `no_target_info` | 약의 단백질이 그 정의로 0개 (질병 유전자는 있음) |
| `no_info_both` | 둘 다 0개 |

- 쌍 목록, `disease_cohort`(warm/cold), `drug_group`(head/tail)은 head/tail 파일의 `eval_pairs_head_tail.csv`를 그대로 쓴다.
- `overlap_score_*` = |겹침| / √(|약 단백질| × |질병 유전자|) (동빈님이 10/29 카톡에서 제안한 N2 proxy 식과 같다. 실제 sampler 코드는 레포에 없어 대조하지 못함). `disease_grouped_node`: PrimeKG가 여러 MONDO 질병을 한 노드로 묶은 경우(`disease_id`에 `_`).

## 검증 [확인]
1. v1.2.1 zip의 `SHA256SUMS`로 데이터 파일 11개 모두 일치.
2. 예린님 `make_head_tail.py`를 다시 실행해 `drug_head_tail.csv`, `eval_pairs_head_tail.csv`, `head_tail_counts.csv`가 저장소본과 같음(줄바꿈 문자만 다름). Popularity test Recall@20이 head/tail README 값과 같음: 전체 0.1385, head 0.2286, tail 0.0, cold 0.3116, cold head 0.4607, warm 0.1180.
3. v1.2 중복 노드 병합 후에도 두 파일 모두 대표 번호만 씀(병합된 63개 노드를 가리키는 행 0). 모든 유전자 노드는 `gene/protein`.
4. 예시를 PrimeKG 원본 `kg.csv`로 따로 대조: Gemcitabine–adrenal cortex carcinoma (target 겹침 RRM1. `any`에서는 ABCB1 transporter도 겹침), Atorvastatin–chronic obstructive pulmonary disease (HDAC2, target), Niacin–substance abuse/dependence (`any`에서만 yes, 겹침이 CYP2D6·CYP2E1 enzyme뿐), Rifaximin–acute leukemia (disease) (질병 유전자 0개).
5. 태그를 붙인 뒤에도 그룹 전체(`(all)`) Popularity 값이 위 2번과 같음.
6. 독립 재계산: PrimeKG 원본 `kg.csv`(병합 전 번호)를 `nodes.canonical_index`로 바꾼 뒤 표 병합 방식으로 2,717쌍 전체를 다시 계산함. 두 정의 모두 태그·겹침 수·단백질 수·유전자 수 불일치 0.
7. Popularity 순위를 스크립트와 다른 방식으로 직접 다시 매김(C2, 점수 = train_degree, 동점은 drug_index 오름차순, known+unknown filter). 2,717개 순위 모두 일치. test 정답 중 C2 밖 25쌍은 순위가 없어 맞히지 못한 것으로 셈.
8. 쌍 목록이 `pairs.parquet`의 val·test와 같음(중복 0), warm/cold가 "train 정답 있는 질병" 정의와 같음, `disease_grouped_node`가 `nodes.node_source == "MONDO_grouped"`와 같음.

2번(`make_head_tail.py`)과 5번(`popularity_by_genetic.py`)을 뺀 나머지 대조용 코드는 이 폴더에 넣지 않았다. 이 폴더의 두 스크립트를 다시 실행하면 같은 csv 3개가 나온다(확인함).

## 결과

### test 정답 1,837쌍 (`genetic_target`) [자동]
| cohort | yes | no | no_gene_info | no_target_info | no_info_both | 합계 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| all | 167 (9.1%) | 1,003 | 353 | 236 | 78 | 1,837 |
| warm | 165 | 971 | 286 | 231 | 70 | 1,723 |
| cold | **2** | 32 | 67 | 5 | 8 | 114 |

- head/tail: yes는 head 68쌍, tail 99쌍.
- `genetic_any`로 넓히면 test yes는 309쌍(16.8%). 늘어난 142쌍은 모두 target이 아닌 단백질로만 겹친다: enzyme 51, transporter 47, carrier 21, 두 종류 이상 23. 예: Niacin은 target(HCAR2, HCAR3, NNMT, QPRT)이 있지만 질병 유전자와 겹치는 것은 CYP2D6·CYP2E1 enzyme뿐이다. 142쌍 중 12쌍은 약에 target이 아예 없다.
- val 880쌍: yes 90, no 500, no_gene_info 162, no_target_info 95, no_info_both 33.

### 질병 쪽 유전자 정보 [자동]
- **test cold 질병 70개 중 42개(60%)는 질병 유전자가 0개다.** warm은 590개 중 171개(29%).
- test 정답 중 질병 유전자가 없는 쌍(`no_gene_info` + `no_info_both`)은 431쌍(23.5%), cold에서는 114쌍 중 75쌍(66%).
- test 정답 369쌍(20%)은 묶음 질병 노드에 있다.
- item-kNN은 같은 질병 유전자 집합을 쓰므로 유전자가 없는 질병에는 점수가 없다. cold Recall@20은 유전자가 있는 28개에서 0.167, 없는 42개에서 0.039다 (`item_knn_by_gene_info.py`).

### Popularity test Recall@20 (`genetic_target`) [자동]
| 태그 | 정답 쌍 | 질병 | Recall@20 |
| --- | ---: | ---: | ---: |
| (전체) | 1,837 | 660 | 0.1385 |
| yes | 167 | 84 | **0.0788** |
| no | 1,003 | 404 | 0.1374 |
| no_gene_info | 353 | 177 | 0.2381 |
| no_target_info | 236 | 151 | 0.0083 |
| no_info_both | 78 | 69 | 0.0000 |

K = 10/50, warm/cold, `genetic_any` 값은 `popularity_recall_by_genetic.csv`.

### 태그별 약 인기도 (test, `genetic_target`) [자동]
| 태그 | 정답 쌍 | 약 train_degree 중앙값 | head 약 비율 |
| --- | ---: | ---: | ---: |
| yes | 167 | 18 | 40.7% |
| no | 1,003 | 26 | 55.1% |
| no_gene_info | 353 | 35 | 62.3% |
| no_target_info | 236 | 13 | 31.8% |
| no_info_both | 78 | 14 | 35.9% |

## 읽을 때 알아둘 것
- **yes 쌍에서 Popularity 점수(0.079)가 no 쌍(0.137), no_gene_info 쌍(0.238)보다 낮다.** 하지만 이 숫자끼리 비교해서 "yes 쌍이 원래 더 어렵다"고 읽으면 안 된다. 이유는 두 가지다.
  - 그룹마다 평균을 낸 질병이 다르다(yes 84개, no 404개, no_gene_info 177개). 같은 질병끼리의 비교가 아니다.
  - yes 쌍은 덜 인기 있는 약이 많다(head 비율 40.7% vs 55.1%, 62.3%). 약 인기도와 섞여 있다.
- **그래서 비교는 같은 태그 안에서만 한다.** 같은 태그 안에서는 모델과 Popularity가 같은 질병, 같은 정답 쌍으로 평가되므로 공정하다.
- **KG를 쓰지 않는 모델을 대조군으로 쓰면 해석이 깔끔해진다.** LightGCN·BPR-MF는 drug_protein·disease_protein 관계를 보지 않는다(석환님 결과 서사 v1.2.1, 카톡 공유본, R3 모델 표: LightGCN "배경 KG 미사용", BPR-MF "drug-disease 쌍만 쓰는 순수 잠재 인수분해"). 그래서 이 모델들이 yes와 no에서 보이는 차이는 2단계 경로 때문이 아니다(인기도·질병 구성 등 다른 요인). "KG 모델 − LightGCN"의 차이가 yes에서 no보다 크면, 그 초과분은 KG 정보를 쓴 몫으로 볼 수 있다. 다만 KG 모델은 단백질–단백질 등 다른 관계도 쓰므로, 초과분이 2단계 경로 자체 때문인지는 이 비교만으로 알 수 없다. 그건 질병–유전자 관계를 섞는 실험(아래)으로 확인한다.
- **N2·N3 run에는 주의가 필요하다.** N2·N3는 학습 negative를 고를 때 같은 두 파일의 겹침 점수를 썼다(`sampling/README.md` "Primary ambiguity proxy"). 그래서 N2·N3 결과를 이 태그로 나누면, 학습 과정이 이미 이 정보를 쓴 상태다. enzyme 등을 빼고 계산했는지는 sampling README에 적혀 있지 않다. `runs/negatives_v121/seed0/sampling_audit.json`에는 `"protein_kinds": null`로만 적혀 있어 뜻을 확인하지 못했다(확인 안 됨).
- 약 단백질 정보가 없는 쌍(no_target_info)은 Popularity가 0.008로, no_info_both(0.000) 다음으로 낮다. 이 쌍들은 head 약 비율이 31.8%로 다섯 그룹 중 가장 낮다.
- **cold에서는 이 축으로 판단할 수 없다.** cold의 yes 정답은 2쌍뿐이다.
- **질병–유전자 관계를 섞는 실험과의 관계:** 연결 수를 보존하고 상대만 바꾸는 방식이면, 질병 유전자가 0개인 질병(test cold 70개 중 42개)은 섞은 뒤에도 질병–유전자 직접 연결이 0개 그대로다. 다만 메시지 패싱 모델에서는 이웃 질병(disease_disease)의 유전자 연결이 바뀌면 이 질병들의 표현도 간접적으로 바뀔 수 있다. 그래서 "이 질병들은 영향이 없다"고 단정할 수는 없고, "직접 연결은 바뀌지 않는다"까지만 말할 수 있다. 이 42개 질병의 `graph_train` 직접 연결은 disease_phenotype_positive 546개, disease_disease 322개, exposure_disease 14개다.
- 위 실험의 예측: 원래 그래프에서 2단계 경로가 있는 것은 정의상 yes 쌍뿐이므로, 섞어서 끊기는 경로도 yes 쌍의 것이다(no 쌍은 섞은 뒤 우연히 새 경로가 생길 수 있다). 모델이 이 경로를 쓴다면 yes 쌍에서 성능이 더 떨어져야 한다. 이 태그는 섞기 전 원래 그래프 기준으로 만든 것이라 그대로 쓸 수 있다.
- `no_gene_info`는 "유전적 근거 없음"이 아니라 "PrimeKG에 정보 없음"이다. `no`와 합치지 않는다.

## 한계
- 시점: PrimeKG 논문 Methods(Chandak et al. 2023)에 따르면 질병–유전자는 DisGeNET curated(version 7.0), 약–단백질은 DrugBank 5.1.8의 target·enzyme·carrier·transporter 목록이고, 둘 다 2021-05-31에 받은 자료다. cutoff(2021-06-30) 이전이다. PrimeKG 파일은 2022-05 공개본(Dataverse v2, `docs/protocol_v1.md`)이지만 공개가 늦었을 뿐이고, 이 두 자료의 수집일은 cutoff 전이다.
- 질병–유전자는 "연관"이라 원인 유전자보다 넓다(Plenge et al. 2013의 causal vs reactive). 겹침은 효능이 아니라 생물학적 관련성의 표시다.
- 묶음 노드는 여러 질병의 유전자를 합쳐서 겹침이 부풀 수 있다. `disease_grouped_node` 열로 빼고 볼 수 있다.
- 직접 겹침만 본다. 약 표적과 질병 유전자가 단백질 상호작용(PPI)으로 가까운 경우(Guney et al. 2016의 proximity)는 `no`로 들어간다.
- `yes`의 기준은 겹침 1개 이상이다. 질병 유전자가 아주 많은 질병은 우연히 겹칠 가능성도 커진다. 더 엄격하게 보려면 `overlap_score_*`로 기준을 높일 수 있다.
- test yes 그룹의 질병 84개 중 51개는 yes 정답이 1개, 18개는 2개뿐이다. 질병별 Recall이 0 아니면 1, 0.5로 크게 흔들리므로, 모델 비교에는 질병 단위 paired bootstrap 신뢰구간이 꼭 필요하다.
- 라벨 자체의 오류(규칙이 바꾸지 않은 정답의 표본 오류율 33%, `artifacts/benchmark_v1/handoff_v1.2.1.md`)는 이 태그와 무관하게 남아 있다.

## 모델별 계산 방법 (head/tail과 같음)
1. 모델 평가 폴더의 `positive_ranks.parquet`를 읽는다.
2. `eval_pairs_genetic.csv`와 (split, disease_index, drug_index)로 합친다.
3. 질병마다 그 태그 정답의 Recall@K = (rank ≤ K인 수) / (그 태그 정답 수). 그 태그 정답이 1개 이상인 질병끼리 평균한다.
4. 비교는 같은 질병 집합에서 질병 단위 paired bootstrap.
- `popularity_by_genetic.py`의 계산을 모델 결과에도 쓸 수 있다. 이 스크립트는 열 `split, disease_index, drug_index, rank`를 받는다. 공식 `evaluate-run`의 `positive_ranks.parquet`는 split별 폴더에 있고 열이 `disease_id, drug_id, rank`이므로(`evaluation/ranking.py`), `split` 열을 붙이고 두 ID를 `disease_index`, `drug_index`(int)로 바꾼 뒤 넣는다.

## 파일
| 파일 | 내용 |
| --- | --- |
| `eval_pairs_genetic.csv` | val·test 정답 2,717쌍 + 태그·겹침 수·점수·묶음 노드 표시 |
| `genetic_counts.csv` | 정의 × split × cohort × head/tail × 태그 쌍 수 |
| `popularity_recall_by_genetic.csv` | Popularity Recall@10/20/50, 태그별 |
| `make_genetic_tags.py` | `eval_pairs_genetic.csv`·`genetic_counts.csv` 생성 (이 폴더에서 실행): `python make_genetic_tags.py <Benchmark_v1.2.1 폴더> ../head_tail/eval_pairs_head_tail.csv .` |
| `popularity_by_genetic.py` | 태그별 Popularity 계산: `python popularity_by_genetic.py <popularity_positive_ranks.parquet> eval_pairs_genetic.csv popularity_recall_by_genetic.csv` |

`popularity_positive_ranks.parquet`는 레포에 없다(parquet는 gitignore). `../head_tail/make_head_tail.py`를 실행하면 생성된다.
