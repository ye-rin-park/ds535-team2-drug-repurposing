# src/ 구성 (2026-10-28 재정리)

파일 이름 앞 `rN_`는 [`PAPER_RESULTS_NARRATIVE.md`](../PAPER_RESULTS_NARRATIVE.md)의 결과 번호(R1~R10)와 대응한다. 새 결과 스크립트를 추가할 때도 이 번호를 그대로 붙일 것.

## 현재 파일

| 파일 | narrative 대응 | 역할 |
|---|---|---|
| `official_data.py` | 공통 (R1~R10 전체가 사용) | 팀 공식 `load_benchmark.py` 로더를 감싸는 공유 유틸. relation vocab, 텐서 변환만 담당 — pool/filtering 재구현 금지 |
| `negative_sampling.py` | 공통 (R2~R9에서 negative가 필요한 모든 곳) | `sample_n0_negatives`/`eval_pairs_with_n0_negatives`(임시 N0, R2~R4용) + `load_fixed_negatives`(R-GCN처럼 pos/neg 독립 BCE용) + `load_fixed_negatives_aligned`(BPR-MF/LightGCN처럼 pairwise BPR loss용, disease 기준 정렬) — 전부 2026-10-29 추가, 동빈 님 공식 N0~N3 샘플러 출력 로드. 다른 파일에서 negative를 직접 샘플링하지 말 것 |
| `models/rgcn.py` | R3 | R-GCN 인코더 + DistMult 디코더 모델 정의 |
| `r2_baselines.py` | R2 | 규칙 기반 baseline (Popularity, Degree-product). `--split_mode {temporal,random_matched}` 지원, 전체 그래프 degree 진단 변형 포함 — temporal 쪽은 최종 확정 |
| `r3_train_rgcn.py` | R3/R5 | R-GCN 학습. `--split_mode {temporal,random_matched} --split_seed`, per-pair 점수 저장(`val_raw`/`test_raw`) 지원 — 임시(N0 기준). 2026-10-29: `--negatives_path`/`--strategy {N0,N1,N2,N3}` 추가 — 주면 매 epoch 재샘플링 대신 동빈 님 고정 negative set을 학습 전체에서 재사용(R5), 안 주면 기존 동적 N0 그대로(하위호환) |
| `r3_train_kge.py` | R3/R5 | KGE(TransE/DistMult, `--model` 인자) 학습. `--split_mode {temporal,random_matched} --split_seed`, 점수 저장 지원 — 임시(N0 기준). 2026-10-30: `--negatives_path`/`--strategy` 추가(R5) — `FixedTargetNegativeSampler`(PyKEEN 커스텀 negative sampler)로 target relation만 고정 negative 적용 |
| `models/bipartite.py` | R3 | BPR-MF / LightGCN 모델 정의 (drug-disease 이분 그래프 전용, 배경 KG 미사용) |
| `r3_train_bprmf.py` | R3/R5 | BPR-MF 학습 — 배경 KG 없이 train positive만으로 잠재 인수 분해. `--split_mode` 지원 — 임시(N0 기준). 2026-10-29: `--negatives_path`/`--strategy` 추가(R5) |
| `r3_train_lightgcn.py` | R3/R5 | LightGCN 학습 — drug-disease 이분 그래프 위 propagation만(배경 KG 미사용). `--split_mode` 지원 — 임시(N0 기준). 2026-10-29: `--negatives_path`/`--strategy` 추가(R5) |
| `r4_matched_split.py` | R4 | 조건 매칭 무작위 분할 — 같은 라벨 풀·크기, N0/마스킹 동일, 분할 방식만 변경 |
| `r4_bootstrap.py` | R4 | 질병 단위 cluster bootstrap + paired bootstrap("모델 − Popularity") |
| `r4_report.py` | R4 | seed {0,1,2} × {temporal,random_matched} 결과를 모아 CI 포함 최종 표 출력 — **완료 2026-10-28**, 결과는 `PAPER_RESULTS_NARRATIVE.md` R4 참고 |
| `r5_report.py` | R5 | seed {0,1,2} × strategy {N0,N1,N2,N3} × 모델(인자로 전달, 기본 rgcn/bprmf/lightgcn) 결과를 모아 CI + paired bootstrap(strategy−N0, N3−N1, 상호작용) 출력 — **R-GCN/BPR-MF/LightGCN 완료 2026-10-29**, 결과는 `PAPER_RESULTS_NARRATIVE.md` R5 참고 |

## 모델 상세

### Popularity (`r2_baselines.py`, mode="popularity")
- **점수**: `score(drug, disease) = drug_degree[drug]` — disease는 무시, 학습 데이터에서 그 약물이 치료제로 쓰인 횟수(`drugs.train_degree`, indication-only)만 본다.
- **학습**: 없음. negative도 랭킹 자체엔 필요 없고 AUROC 계산용으로만 씀.
- **temporal 결과**: val 0.8440 / test 0.8509 (seed0, 단일) · pooled 3-seed test 0.8453 [0.8345, 0.8557]. **최종 확정.**
- **random_matched 결과**: pooled test 0.8352 [0.8173, 0.8517] — train 쪽 라벨 구성이 바뀌어도 거의 안 변함(popularity 신호 자체는 분할 방식에 둔감).

### Degree-product (`r2_baselines.py`, mode="degree_product")
- **점수**: `drug_degree[drug] x disease_degree[disease]` — disease 쪽은 `diseases.n_train_pos`(그 질병에 학습 때 알려진 치료제 수).
- **진단 변형**: `degree_product_fullgraph_diagnostic` — 둘 다 `graph_train`(전체 relation) 기준 degree로 교체. "indication-only degree라 cold-start 질병에서 0으로 붕괴한다"는 가설을 검증하려고 추가했는데, **가설 기각**(2026-10-28): test query 질병 중 n_train_pos=0은 11.6%뿐이고, 전체 그래프 degree로 바꾸면 더 나빠짐(test 0.737→0.590 — 약물의 전체 degree는 "치료제로 쓰였는가"와 상관이 약한 신호). → 원래 정의가 최종.
- **temporal 결과**: val 0.7362 / test 0.7366 (seed0) · pooled test 0.7324 [0.7182, 0.7463]. **최종 확정.** Popularity보다 유의하게 낮음(해석 불안정 아님, 약한 신호라는 게 실제 결론).
- **random_matched 결과**: pooled test 0.7615 [0.7450, 0.7773].

### R-GCN (`r3_train_rgcn.py`, `models/rgcn.py`)
- **구조**: `RGCNEncoder`(노드 임베딩 128,375개 x hidden_channels=64, `RGCNConv` 2층, basis decomposition `num_bases=30`) + `DistMultDecoder`(relation 임베딩, `(z[src] * rel * z[dst]).sum()`). PyG 공식 FB15k-237 링크 예측 예제 구조를 PrimeKG로 교체.
- **메시지 패싱 그래프**: `bm.graph("primary")`(결정7 — drug-disease 직접 관계 3종 전부 제거, 27개 relation, 8,015,236 엣지). **train positive는 메시지 패싱 그래프에 넣지 않음**(결정7 README에서 내 몫으로 위임된 결정, strict 쪽 선택).
- **학습**: train positive를 전부 한 배치로 매 epoch마다 forward, negative는 그 epoch마다 N0로 새로 샘플링(disease 고정, `negative_sampling.sample_n0_negatives`). `binary_cross_entropy_with_logits`, Adam(lr=1e-2), 기본 30 epoch. CPU 기준 30 epoch에 약 100초.
- **평가**: `negative_sampling.eval_pairs_with_n0_negatives`로 뽑은 pos/neg 쌍에 디코더 점수(sigmoid) 적용 후 `roc_auc_score`.
- **temporal 결과**: pooled 3-seed test 0.8676 [0.8578, 0.8771]. Popularity 대비 **+0.0222 [+0.0154, +0.0296]**(CI가 0 제외, 유의하지만 작음). **임시**(N0가 동빈 님 공식 sampler로 교체되기 전).
- **R5 (동빈 님 공식 N0~N3, 2026-10-29 완료)**: negative를 popularity-matched(N1)로 바꾸면 test AUROC가 **0.8500 → 0.6681로 급락**(-0.1819, CI가 0과 크게 떨어짐) — 위 R4 temporal 결과의 "+0.022 우위" 자체가 negative 쪽 popularity 교란 영향을 받고 있었다는 직접 증거. Ambiguity 통제(N2)는 거의 변화 없음(+0.004). 상세는 `PAPER_RESULTS_NARRATIVE.md` R5, `r5_report.py` 참고.
- **random_matched 결과**: pooled test 0.8934 [0.8843, 0.9026], Popularity 대비 +0.0582 [+0.0486, +0.0693] — 시간 분할보다 이득이 2.6배 큼 (R4 핵심 결과, PAPER_RESULTS_NARRATIVE.md 참고).
- **체크포인트에 저장되는 것**: `model_state_dict`, `node_embeddings`(인코딩된 z, 재학습 없이 재사용 가능), `val_raw`/`test_raw`(질병별 pos/neg 점수 — bootstrap용), config, rel2id.

### TransE / DistMult (`r3_train_kge.py`, PyKEEN)
- **구조**: PyKEEN의 `model_resolver.lookup(args.model)`로 TransE 또는 DistMult를 선택(`--model` 인자), embedding_dim=64. 배경 그래프(27 relation) + train positive를 `drug_disease_target`라는 canonical relation 하나로 합쳐 하나의 `TriplesFactory`를 만듦. 고립 노드(다른 relation에 전혀 안 나오고 drug-disease만 있던 노드)가 PyKEEN entity 공간에서 빠지는 버그를 막기 위해 전체 129,375개 노드를 미리 entity로 등록(`build_full_entity_to_id`).
- **학습**: PyKEEN 저수준 API(`SLCWATrainingLoop`, Adam). batch_size=2048. 내장 filtered-ranking 평가는 전체 그래프 규모에서 비현실적으로 느려 제외하고, R-GCN과 같은 방식(N0 pos/neg 쌍 + `score_hrt` + AUROC)으로 직접 평가.
- **구 결과 (5 epoch, temporal, 단일 seed0, N0)**: TransE val 0.6719 / test 0.6709, DistMult val 0.5753 / test 0.5800 — 둘 다 Popularity(0.85)에도 못 미침, 5 epoch 미수렴으로 추정.
- **재튜닝 결과 (30 epoch, pooled 3 seeds, 2026-10-29 완료)**: 여전히 Popularity에 못 미침 — epoch 부족이 원인이 아니라 이 스코어링 방식 자체의 한계로 잠정 결론.
  - TransE: temporal test 0.6848 [0.6751, 0.6943] · random_matched test 0.7057 [0.6959, 0.7165]
  - DistMult: temporal test 0.6251 [0.6156, 0.6341] · random_matched test 0.6271 [0.6176, 0.6373]
- **R5 (동빈 님 공식 N0~N3, 2026-10-30 완료)**: PyKEEN `SLCWATrainingLoop`가 자체 negative sampler를 써서 R-GCN/BPR-MF/LightGCN처럼 바로 꽂을 수 없었음 — `FixedTargetNegativeSampler`(`pykeen.sampling.NegativeSampler` 상속)를 신규 구현해 target relation(drug-disease) triple만 고정 negative로 덮어쓰고 배경 KG triple은 PyKEEN 기본 random corruption 유지. 결과(N0→N1): TransE 0.7874→0.7131(-0.0743), DistMult 0.6986→0.5423(-0.1563, 단 DistMult는 seed 0만 수렴하고 seed 1/2는 N0에서도 거의 random이라 해석 주의). TransE는 R-GCN/BPR-MF/DistMult보다 뚜렷이 덜 흔들려 LightGCN 다음으로 popularity에 강건 — translational distance 스코어링의 특성일 가능성. TransE는 유독 N2(ambiguity)도 유의하게 하락(다른 4개 모델은 효과 미미) — 원인 미해명.
- **아직 없음**: RotatE, ComplEx(문서상 2~3개 계획 중 1개만 구현됨). 추가 재튜닝 우선순위는 낮춤.

### BPR-MF (`r3_train_bprmf.py`, `models/bipartite.py`)
- **구조**: 배경 KG(27 relation)를 전혀 쓰지 않는 순수 잠재 인수 분해. 전역 노드 임베딩(`num_nodes x dim=64`) 하나를 두고 `score(drug, disease) = <emb[drug], emb[disease]>`. drug/disease가 아닌 노드의 임베딩은 gradient를 받지 않아 초기값(random)에 머묾 — 의도된 동작.
- **학습**: train positive edge마다 N0 negative(`negative_sampling.sample_n0_negatives`, 매 epoch 재샘플링)로 BPR loss(`-logsigmoid(pos_score - neg_score)`) 최소화. Adam(lr=1e-2), full-batch, 기본 100 epoch. CPU 기준 1 epoch당 0.5초 수준으로 매우 저렴(R-GCN/KGE 대비 전체 KG 없이 train positive만 쓰기 때문).
- **역할**: "그래프 구조(KG) 자체가 기여하는가"를 보는 대조군 — LightGCN·R-GCN과 같은 조건(N0, split_mode)에서 구조 정보 없이 얼마나 나오는지 분리.
- **결과 (pooled 3 seeds, 95% CI, 2026-10-29 완료)**: temporal test 0.8552 [0.8454, 0.8652] · random_matched test 0.9029 [0.8930, 0.9129]. **R-GCN(temporal 0.8676, random_matched 0.8934)과 CI가 겹침** — 배경 KG 없이도 거의 동등하거나(random_matched에서는 근소 우위) 비슷한 성능.
- **R5 (동빈 님 공식 N0~N3, 2026-10-29 완료)**: N0→N1(popularity-controlled)에서 test AUROC 0.7989→0.6475(-0.1514, CI가 0과 크게 떨어짐) — R-GCN과 비슷한 크기로 급락. 구조가 전혀 없는 모델도 popularity 교란에 똑같이 취약함을 보여줌(아래 LightGCN과 대비).
- **상태**: `--split_mode`/`--negatives_path`/`--strategy` 지원, **임시**(N0 교체 대상).

### LightGCN (`r3_train_lightgcn.py`, `models/bipartite.py`)
- **구조**: 배경 KG 미사용, drug-disease train positive 엣지만으로 이루어진 이분 그래프 위에서 LightGCN propagation(linear, activation·feature transform 없음, 원 논문 그대로). `build_norm_adj`로 대칭 정규화 인접행렬(`D^-1/2 A D^-1/2`)을 한 번 만들고, `num_layers`(기본 3)만큼 전파한 임베딩을 layer-평균해서 최종 표현을 얻음.
- **학습**: BPR-MF와 동일한 N0 negative + BPR loss, 매 epoch마다 propagation을 다시 수행(임베딩이 바뀌므로). Adam(lr=1e-2), 기본 100 epoch. CPU 기준 1 epoch당 약 1.4초.
- **역할**: "이분 그래프 구조만으로 충분한가, KG의 나머지 relation이 추가로 기여하는가"를 R-GCN과 대비해서 본다 (BPR-MF < LightGCN < R-GCN 순으로 구조 정보량이 늘어나는 3단 비교).
- **체크포인트에 저장되는 것**: `model_state_dict`, `node_embeddings`(propagation 후 최종 z), `val_raw`/`test_raw`, config.
- **결과 (pooled 3 seeds, 95% CI, 2026-10-29 완료)**: temporal test 0.8487 [0.8368, 0.8604] · random_matched test 0.8984 [0.8883, 0.9085]. BPR-MF 대비 이분 그래프 구조(propagation)를 추가해도 뚜렷한 개선 없음 — temporal에서는 Popularity 대비 우위가 통계적으로 유의하지 않음(diff CI가 0 포함).
- **R5 (동빈 님 공식 N0~N3, 2026-10-29 완료) — 가장 흥미로운 결과**: N0→N1(popularity-controlled)에서 test AUROC 0.8302→0.7936, **-0.0366만 하락**(CI는 0을 벗어나 유의하지만 효과 크기는 R-GCN -0.182·BPR-MF -0.151의 1/4~1/5 수준). `build_norm_adj`의 대칭 degree 정규화(`D^-1/2 A D^-1/2`)가 propagation에서 고차수(인기) 노드 영향력을 깎아내리는 구조라서, popularity-matched negative에도 상대적으로 덜 흔들리는 것으로 해석 — "정규화된 propagation 자체가 popularity-bias 완화 장치로 작동할 수 있다"는 함의(R9 참고).
- **상태**: `--split_mode`/`--negatives_path`/`--strategy` 지원, **임시**(N0 교체 대상).

## 계획만 있고 코드 없는 모델 (project.md 6.1 참고)
- item-kNN 질병 유사도 voting, DWPC형 path 점수(유전적 근거), HGT, TxGNN, debiasing 경쟁자(Meng et al. 2025) — 전부 미착수. (BPR-MF/LightGCN은 2026-10-29 구현 완료, 위 "모델 상세" 참고)

## 아직 없는 것 (narrative 순서상 다음)

- `r1_*`: 데이터 진단(v1.1 기준 popularity 쏠림 수치) — 예린 님 데이터 + 내 쪽 재산출
- `PAPER_RESULTS_NARRATIVE.md` R3/R4 절을 전체 7개 모델(Popularity/Degree-product/R-GCN/TransE/DistMult/BPR-MF/LightGCN) pooled CI 표로 갱신 — "KG 구조가 협업 필터링 신호를 유의하게 넘어서는가"라는 새 서사 분기 반영 (상세는 `PROGRESS_LOG.md` 2026-10-29 항목)
- `r5_*`: negative 2x2(N0~N3) 비교 — **5개 모델 전부 완료 2026-10-30**(각 모델 섹션, `PAPER_RESULTS_NARRATIVE.md` R5 참고). popularity 교란에 대한 강건성 순위: LightGCN < TransE < BPR-MF ≈ DistMult < R-GCN. random_matched split으로는 아직 미실행
- `r6_*`~`r10_*`: 층별 분석, permutation audit, ablation, debiasing, 임상 검증

## .py vs .ipynb

단일 모델 1회 학습·체크포인트 저장처럼 CLI로 돌리고 끝나는 스크립트(R2, R3)는 `.py`로 유지한다. 반대로 **여러 조건·seed의 결과를 모아 비교·시각화하는 단계**(예: R4의 무작위 vs 시간 분할 패널 A/B, R6의 층별 히트맵)는 섹션별로 출력을 나눠 보여줄 수 있도록 `.ipynb`로 작성하는 걸 기본으로 한다. 학습 자체는 `r3_train_*.py`처럼 .py로 돌려 체크포인트/JSON으로 저장해두고, `.ipynb`는 그 결과물을 불러와 분석·플롯만 담당하게 분리할 것(노트북 안에서 긴 학습을 돌리지 않는다).

## legacy/

`legacy/`는 10/23~10/26에 쓴 구 파이프라인(raw PrimeKG + 임시 무작위 분할, "구 세팅")이다. 그 결과 수치는 이미 `PROGRESS_LOG.md`에 전부 기록되어 있고, 최종 보고서 서사(narrative.md)는 전부 공식 `benchmark_v1.1` 데이터 기준으로 진행하므로 현재 파이프라인에서는 쓰지 않는다. 재현이 필요할 때 참고용으로만 보존.
