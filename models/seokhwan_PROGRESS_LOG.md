# 진행 로그 (윤석환 / Graph Baseline Modeling)

> 본 프로젝트 문서: [`DS535_drug_repurposing_project.md`](DS535_drug_repurposing_project.md)

### 2026-10-23 (목)
- **13:46–14:01** PrimeKG 다운로드(Harvard Dataverse, kg.csv ~980MB + nodes.tab) 백그라운드 시작, 진행 중 (14:01 기준 230MB/980MB)
- **13:46–14:00** 프로젝트 구조 생성 및 R-GCN 골격 구현
  - 디렉토리: `data/raw`, `data/processed`, `src/`, `src/models/`, `outputs/`, `configs/`
  - `torch_geometric` 설치 (기존 torch 2.0.1+cu117과 호환, RGCNConv 정상 import 확인)
  - `src/data_loading.py` — kg.csv 로더, relation vocab, edge tensor 변환, drug-disease indication/off-label/contraindication 엣지 추출 (2절 PrimeKG 처리 규칙 반영)
  - `src/subgraph.py` — 약물·질병·유전자(gene/protein) 서브그래프 추출 + 재인덱싱
  - `src/splits.py` — 임시 무작위 분할 + val/test 쌍을 message passing 그래프에서 제거하는 누수 방지 로직(벡터화)
  - `src/negative_sampling.py` — random negative sampler (동빈 님이 degree-matched/hard negative로 교체 가능하도록 별도 함수로 분리)
  - `src/models/rgcn.py` — R-GCN encoder + DistMult decoder (PyG 공식 FB15k-237 예제 구조 기반, basis decomposition)
  - `src/train_rgcn_skeleton.py` — 위 모듈을 묶는 학습/평가 스크립트
  - 합성 데이터(`data/raw/kg_synthetic_test.csv`)로 로드→서브그래프→분할→누수제거→학습→AUROC 평가까지 **전 구간 에러 없이 동작 확인**
- **참고**: 현재 작업 환경은 `CUDA_VISIBLE_DEVICES=-1`로 GPU가 막혀 있어 CPU로만 테스트함. 실제 R-GCN 본학습(전체 그래프)은 GPU가 보이는 환경(랩 서버)에서 진행 필요.
- **13:46–17:13** PrimeKG kg.csv(981MB) 다운로드. Harvard Dataverse 연결이 중간에 두 번 끊김(curl exit 56) → `-C -` 이어받기 + 재시도 루프로 완주. nodes.tab(129,375개 노드)은 먼저 완료.
- **17:13–17:15** 실제 PrimeKG 데이터로 `train_rgcn_skeleton.py` 실행 (CPU, 30 epoch)
  - 서브그래프(약물/질병/유전자): 3,676,556 엣지, 44,093 노드, relation 8종(역방향 포함 16)
  - drug-disease positive pair(indication+off-label use): 11,831개 → train/val/test = 9,465/1,183/1,183
  - 메시지 패싱 그래프에서 val/test 쌍 제거 후: 7,348,286 엣지 (해당 서브그래프에서도 누수 방지 로직 정상 동작)
  - 학습 시간: 1분 48초 (CPU만 사용, 메모리 문제 없음)
  - **결과: val AUROC 0.9935, test AUROC 0.9932**
  - 해석: 무작위 분할 + 무작위 negative 조합이라 구조 정보가 쉽게 새어나가 AUROC가 비정상적으로 높게 나옴. 시간 분할·popularity 층별·hard negative 적용 시 이 수치가 얼마나 떨어지는지가 6.2절 "무작위 vs 시간 분할 비교" 첫 핵심 결과의 기준선이 될 예정.
- **18:10–18:20** R-GCN을 전체 PrimeKG 그래프로 확장 + 체크포인트 저장/로드(재사용) 기능 추가
  - `src/subgraph.py`에 `use_full_graph()` 추가 — 노드 타입 필터링 없이 전체 그래프 그대로 사용 (x_index가 이미 0..129374 전역 연속 인덱스라 재인덱싱 불필요)
  - `train_rgcn_skeleton.py`에 `--full_graph` 플래그 + 체크포인트 저장 로직 추가: 학습된 node embedding, decoder 가중치, config, rel2id, train/val/test split을 `outputs/checkpoints/rgcn_{scope}_seed{seed}.pt`로 저장
  - `src/load_and_score.py` 신규 — kg.csv를 다시 읽거나 재학습하지 않고 **저장된 체크포인트만으로** 임의 disease에 대한 drug 후보 점수 산출 가능함을 확인
  - **전체 그래프 학습 결과**: 129,375개 노드, relation 30종(역방향 포함 60), 메시지 패싱 엣지 16,196,170개. 학습 시간 3분 35초(CPU). **val AUROC 0.9957, test AUROC 0.9942**. 체크포인트 파일 67.7MB.
  - `load_and_score.py`로 체크포인트 로드 → 재학습 없이 top-10 drug 후보 산출 **성공** → 모델이 "학습해서 나중에 재사용 가능한 구조"임을 실증
  - 주의: top-10 점수가 모두 sigmoid 1.0000으로 포화됨 — 과적합/보정(calibration) 문제로 보이며, 추후 정규화·temperature scaling 등 점검 필요
- **다음 할 일**: Popularity/Degree-product baseline 구현 → KGE 1개(PyKEEN) 추가 → 예린 님 시간 분할 데이터 받는 대로 교체 → 점수 포화 문제 점검(정규화/학습률/epoch 수 조정) → seed 5회 반복
- **참고**: 팀원(예린 님)이 "Team 2 데이터 점검 브리핑" 공유 — G0(데이터 점검) 완료, 결정 7(PrimeKG 직접 관계 그래프 마스킹)·결정 10(seed·예산)은 내가 결정권자. 의견 마감 10/25(일) 23:59 → 10/26(월) 확정. 주요 시사점: 라벨 소스가 Open Targets 임상 근거로 바뀔 예정(내 `extract_drug_disease_positive_edges`는 교체 대상), 그래프는 날짜 없이 고정(Level B), popularity bias 강함(test 쌍 54%가 상위 10% 약물), 누수 위험 실측됨(test 쌍 ~5%가 PrimeKG에 이미 직접 관계 존재)

### 2026-10-26 (월)
- **13:30–13:45** Popularity / Degree-product baseline 구현 및 평가
  - `src/baselines.py` — train split의 drug-disease pair 등장 횟수(degree)로 점수 매기는 규칙 기반 scorer 2종 (학습 불필요)
  - `src/eval_baselines.py` — `train_rgcn_skeleton.py`와 **동일한 `random_split_pairs(seed=0)` 호출**을 재사용해 R-GCN과 정확히 같은 train/val/test 분할(9465/1183/1183)로 평가 → 직접 비교 가능
  - **결과 (전체 PrimeKG 그래프, seed=0)**:

    | 모델 | Val AUROC | Test AUROC |
    |---|---|---|
    | Popularity (학습 없음) | 0.9152 | 0.9194 |
    | Degree-product (학습 없음) | 0.9463 | 0.9497 |
    | R-GCN (학습함) | 0.9957 | 0.9942 |

  - **해석**: 아무 학습도 안 한 Popularity baseline만으로 test AUROC 0.92가 나옴 → R-GCN이 복잡한 그래프 구조를 학습해서 얻은 추가 이득은 0.92→0.99 수준(약 0.07)에 불과. 지금의 무작위 분할+random negative 세팅에서는 성능 대부분이 popularity shortcut에서 나온다는 가설이 숫자로 확인됨. 시간 분할+결정 7(그래프 마스킹 강화)+N1 negative가 적용되면 이 격차가 어떻게 바뀌는지가 핵심 관찰 포인트
- **다음 할 일**: KGE 1개(PyKEEN) 추가 → 팀 결정(10/26 확정분) 반영해서 라벨/그래프 마스킹 로직 교체 → seed 반복
- **13:45–14:05** KGE baseline 2종(PyKEEN) 구현 및 평가
  - `src/train_kge.py` — PyKEEN 저수준 API(`SLCWATrainingLoop`)로 학습만 하고, 평가는 R-GCN·Popularity와 동일한 방식(직접 AUROC 계산)으로 수행. PyKEEN 내장 평가(전체 13만 엔티티 대상 filtered ranking)는 전체 그래프 규모에서 비현실적으로 느려서 제외 (6.6절 지침과 동일한 이유)
  - 원본 indication/off-label 행은 배경 그래프에서 빼고, train split만 정규화된 방향(drug→disease)의 canonical relation 하나로 재구성 (val/test 누수 방지, R-GCN과 동일 원칙)
  - **버그 수정**: 다른 relation엔 전혀 안 나오고 drug-disease 엣지만 있던 고립 노드가 val/test로 빠지면서 PyKEEN entity 공간에 없어 평가 중 `KeyError` 발생 → 전체 노드(129,375개)를 학습 전에 미리 entity_to_id로 등록해서 해결 (학습 안 된 노드는 cold-start로 취급되어 사실상 무작위 임베딩으로 평가됨, 의도된 동작)
  - **결과 (전체 PrimeKG 그래프, seed=0, 5 epoch)**:

    | 모델 | 종류 | Val AUROC | Test AUROC |
    |---|---|---|---|
    | Popularity | 규칙 기반 | 0.9152 | 0.9194 |
    | DistMult (KGE) | 학습 | 0.9079 | 0.8972 |
    | Degree-product | 규칙 기반 | 0.9463 | 0.9497 |
    | TransE (KGE) | 학습 | 0.9512 | 0.9438 |
    | R-GCN | 학습 | 0.9957 | 0.9942 |

  - **관찰**: DistMult(학습 모델)가 오히려 Popularity(규칙 기반)보다 낮음 — 5 epoch으로 덜 수렴했을 가능성이 크지만, "학습했다고 무조건 규칙 기반보다 낫지 않다"를 보여줌. TransE는 Degree-product와 비슷, R-GCN만 확실히 앞섬(+4.5~5점)
- **다음 할 일**: 팀 결정(10/26 확정분) 반영해서 라벨 소스(Open Targets)·그래프 마스킹 로직 교체 → KGE epoch 늘려서 재확인(특히 DistMult) → seed {0,1,2} 반복 → RotatE/ComplEx 등 KGE 추가 검토

### 2026-10-28 (수)
- 예린 님이 공식 데이터 패키지(`benchmark_v1.1_20261027`) 전달. PrimeKG는 원본 그대로 쓰고, Open Targets 임상 근거로 cutoff 분할(t_train 2021-06-30/t_val 2022-12-31/t_test 2026-09-30)하기로 팀이 확정
- **데이터 검증**: `sha256sum -c SHA256SUMS` 전체 OK, `load_benchmark.py` 공식 로더로 verify 통과, graph_train에 drug-disease 엣지 0개(relation명 기준 + node type 기준 둘 다 직접 재확인), node_index가 제 기존 kg.csv와 100% 동일(PrimeKG-Plus와 달리 재정렬 없음) 확인
- `src/official_data.py` 신규 — 공식 `load_benchmark.py`를 그대로 불러와 쓰고, 그 위에 텐서 변환 + 프로토콜 §6 N0 정의(질병 고정, 약물만 unlabeled pool에서 추출)를 구현
- `src/official_baselines.py`, `src/official_train_rgcn.py`, `src/official_train_kge.py` 신규 — 공식 데이터로 train/val/test 전부 수행, 체크포인트 저장
- 결정 7 기본값(train positive도 메시지 패싱 그래프에 넣지 않음)을 primary로 채택해 실행

  | 모델 | 종류 | 상태 | Val AUROC | Test AUROC |
  |---|---|---|---|---|
  | Popularity | 규칙 기반, negative 불필요 | **최종 확정** | 0.8440 | 0.8509 |
  | Degree-product | 규칙 기반, negative 불필요 | **최종 확정** | 0.7362 | 0.7366 |
  | R-GCN | 학습, N0(제가 직접 구현, 공식 sampler 아님) | **임시** | 0.8726 | 0.8703 |
  | TransE | 학습, N0 | **임시** | 0.6719 | 0.6709 |
  | DistMult | 학습, N0 | **임시** | 0.5753 | 0.5800 (거의 random) |

  - R-GCN이 Popularity를 근소하게 앞섬(0.870 vs 0.851) — 무작위 분할 실험 때(0.99 vs 0.92)보다 격차가 훨씬 현실적으로 줄어듦. 시간 분할 + 결정 7(3종 관계 완전 제거)의 효과로 보임
  - Degree-product가 Popularity보다 낮음(0.737) — 대부분 질병의 `n_train_pos`가 0에 가까워 곱셈이 신호를 깎아먹는 것으로 추정
  - TransE/DistMult는 Popularity에도 못 미침 — 5 epoch으로는 KGE가 덜 수렴한 것으로 보이며, "임시" 분류가 타당함을 보여줌
  - 체크포인트 5개 저장: `outputs/checkpoints/{baselines_official_final.json, rgcn_official_N0_seed0.pt, transe_official_N0_seed0.pt, distmult_official_N0_seed0.pt}`
- **담당 미확정이지만 제가 할 수 있다고 정리한 것**: (1) "sampled negative vs 미래 positive 겹침" 사후 진단(protocol §3.4/§9.1-6, 담당 없음), (2) PrimeKG-Plus 사후 진단(§9.2, 제가 이미 데이터 보유), (3) 민감도 분석 중 C1 후보군/contraindication 유지 그래프(제 스크립트에 플래그만 추가하면 됨), (4) seed 예산 재논의용 학습시간 실측치 제공(R-GCN 30epoch ~2분, KGE 5epoch ~5분), (5) N1~N3 sampler 인터페이스 제안 (동빈 님 몫이지만 제 코드가 기대하는 시그니처를 먼저 제안 가능)
- **다음 할 일**: 위 사후 진단 2개 구현 → KGE epoch 늘려서 재검증 → seed {0,1,2} 반복(결정 10) → 동빈 님 공식 N0~N3 sampler 나오면 교체

- **(추가) 문헌 재검토 반영**: 팀원이 KG-Bench/THBKG/Abo-Dahab/"KGE leakage 논문" 원문을 재검토해 보낸 코멘트를 받아 프로젝트 문서(4절, 6절, 7절)에 반영
  - **4절 수정**: "permutation audit·popularity bias 진단 자체가 새롭다"는 주장은 과장 — KG-Bench가 이미 degree-preserving permutation + degree-score Spearman 상관(0.61) 분석을 수행했고, KGE leakage 논문도 degree-preserving 그래프로 degree 의존성을 검증함. 차별점을 "조건들의 동시 적용과 상호작용 분석"으로 재정의. 비교표에 OpenBioLink, "KGE leakage 논문"(서지정보 미확정) 행 추가. Abo-Dahab 행에 "temporal validation"(초록) vs "무작위 분할"(한계 섹션) 모순 가능성 플래그 추가 — 원문 재확인 전까지 인용 보류
  - **6절 모델 리스트 보강**: RotatE/ComplEx, item-kNN 질병 유사도 voting, DWPC형 path 점수, BPR-MF/LightGCN, debiasing 경쟁자(Meng et al. 2025), NBFNet(선택)을 미구현 후보로 추가. 현재 약점 4가지(KGE 미수렴, GNN 1종뿐, 비학습 baseline 빈약, debiasing 비교군 없음) 명시
  - **6.4a 신설 (P0/P1/P2 보강 우선순위)**:
    - P0: 무작위 vs 시간 분할을 동일 라벨·negative·마스킹으로 재정렬 / 평가 지표 확장(Recall@K, NDCG@K, MRR, Hit@K, AUPRC, macro/median/micro) / seed·질병 단위 bootstrap으로 CI 확보(현재 R-GCN vs Popularity 차이 0.019는 유의성 불명) / top-K 평가에서 sigmoid 포화 문제 해결(raw logit + tie 규칙)
    - P1: Degree-product를 전체 그래프 degree로 재정의(현재 indication-only degree가 cold-start 질병에서 0으로 붕괴해 AUROC 0.737의 원인으로 추정) / 평가용 negative·후보집합 파일로 고정 / KGE-R-GCN 튜닝 예산 통일 / seed 수를 문서 목표(5회)에 맞추되 10/29 결정10 논의 시 실측 학습시간(R-GCN ~2분, KGE ~5분) 제시
    - P2: Level B(그래프 날짜 없음) 한계 명시 + PrimeKG-Plus 민감도 진단 / 유전적 근거 신호 확인 파일럿 / cold-start 층 분리
  - **7절 갱신**: cutoff 시점·PrimeKG-Plus 공개 여부 항목 체크 완료로 표시, Abo-Dahab 원문 대조·"KGE leakage 논문"/OpenBioLink 서지정보 확인·중복 유전자 노드 병합 결정을 새 미해결 항목으로 추가
  - 이번 주(10/28~11/3) 우선순위로 KGE 재튜닝, 평가 지표 확장, 무작위 대 시간 분할 정렬, Degree-product 정의 수정 4가지를 먼저 진행하기로 정리

- **(추가) Progress report 양식 매핑 문서 작성**: 팀이 받은 7개 항목 양식([1] Task ~ [7] Future direction)에 맞춰 [`PROGRESS_REPORT_OUTLINE.md`](PROGRESS_REPORT_OUTLINE.md) 신규 작성. [1]~[3]은 팀 공통 서술(연구 질문·난이도·차별점), [4]~[6]은 현재 내 Graph Baseline 결과(무작위 vs 시간 분할 AUROC 비교표, 핵심 관찰 3가지, 명시적 한계), [7]은 기존 P0/P1/P2 우선순위를 "최종 보고서까지 할 일"로 재구성. 다른 팀원 결과 나오면 [5]~[6] 합치기로 메모

- **(추가) Abo-Dahab et al. 원문 검증 결과 반영**: 팀원이 arXiv v1(2026-03-02) 원문의 4.2/4.5절을 직접 대조해 보낸 결과를 4절·7절에 반영
  - **확인됨**: drug–indication 예측은 저자가 4.5 Limitations에서 직접 인정한 무작위 분할(적응증에 타임스탬프 없어 시간 분할 불가). "temporal validation"은 4.2절 기준 drug–protein에만 적용(주 벤치마크) — 이전에 "모순처럼 보임"으로 플래그했던 것은 모순이 아니라 저자가 인정한 한계였음
  - **negative 설계 정정**: 이전 비교표에서 "확인 못함"으로 뒀던 것은 오류 — 실제로는 ChEMBL 임상 실패에서 hard(Phase 3 실패)/medium(Phase 2 이하)/random 3단계를 섞는 방식으로, 우리 negative taxonomy와 직접 비교 가능한 대상. 단, "효능 부족"과 "진행 중/미시도"는 구분하지 않음
  - **cold-start 정정**: "cold-start 분석 없음"도 부분 오류 — cold-start edge를 평가에서 제외하고 학습 쪽으로 되돌리는 명시적 설계. 이게 오히려 우리 cold-start 층 평가의 차별점으로 활용 가능
  - **인용 주의사항 추가**: ① 인용 시 "Sec. 4.5 Limitations에 따르면" 식으로 위치 명시 (초록만 읽은 리뷰어 반박 방지) ② Methods(2.1.1)가 drug–indication에도 승인 연도를 부여했다고 쓰지만 최종 분할에는 미반영된 것으로 추정(확정 아님) ③ 검증은 arXiv v1 기준이며 출판본(Discover AI) DOI 버전 재확인 필요 ④ Table 7의 TxGNN 등과의 SOTA 비교는 분할·데이터가 달라 우리 보고서 근거로 사용 비권장, CS224W 기말 프로젝트 출신·소규모 데이터(5,348 엔티티/20,015 edge)라는 배경도 유의
  - 4절에 "Abo-Dahab 인용 문장(검증 완료)" 신규 추가, 7절 체크리스트에서 "Abo-Dahab 원문 확인" 항목 완료 처리 + "출판본 재확인" 항목 신규 추가, `PROGRESS_REPORT_OUTLINE.md` [3]절도 동기화

- **(추가) Abo-Dahab "출판본 재확인" 항목 수정 + "KGE leakage 논문" 정식 서지정보 확정 반영**
  - Abo-Dahab: arXiv v1(2026-03-02)이 여전히 최신판이며 아직 출판되지 않음(리뷰 진행 중으로 추정) — 7절 항목을 "출판본과 대조"에서 "최종 제출 전 출판 여부만 재확인"으로 수정
  - "KGE leakage 논문" → **Brière, G., Stosskopf, T., Loire, É., & Baudot, A. (2026)**, bioRxiv, DOI 10.1101/2025.01.23.634511로 정식 식별(bioRxiv 전문 검증, 보충자료 미확인). 4절 비교표·차별점 서술·9절 참고문헌에 전부 반영
    - DL1(train-test 중복)/DL2(degree-preserving permutation)/DL3(테스트셋 구성 편향, cold-start split·Orphanet 독립 테스트셋 포함) 세 원인별 진단 논문임을 명시
    - 이전에 "degree 의존성 검증"이라고만 적었던 것을 "decoder-only는 붕괴하지만 GNN은 inconclusive"로 정정 — 이 결과가 우리의 popularity-shortcut 가설과 긴장 관계이므로, permutation audit을 Popularity baseline과 같은 지표로 반드시 함께 보고하도록 6.4 permutation audit 작업 항목에 반영
    - 겹치는 점(cold-start split, degree-preserving permutation)과 차이점(시간 분할 없음·오히려 향후 과제로 제안, negative/popularity baseline 없음), 인용 시 주의사항(Orphanet 한정 독립셋, KG별 규모 차이 큼 — Hetionet 결과는 의미 두지 말 것, 최고 성능이 두 설정 중 선택값)까지 4절에 상세 반영
    - 7절 "KGE leakage 논문 서지정보 확인" 항목 완료 처리
  - `PROGRESS_REPORT_OUTLINE.md`: 맨 위에 "작성자: 윤석환" 추가, "내 파트"/"내가 가진" 표현을 전부 "윤석환 파트"/"윤석환이 가진"으로 변경(팀원 공유용 문서이므로), [3]절의 비교 대상·주의 문구를 Brière et al. 정보로 갱신

- **(추가) `PAPER_RESULTS_NARRATIVE.md`(R1~R10, 통계 규약 포함) 신설에 맞춰 `PROGRESS_REPORT_OUTLINE.md` 동기화**
  - 상단에 narrative.md를 결과 배열의 기준 문서로 참조하도록 안내문 추가
  - [2]: 무작위 분할 AUROC 0.92/0.99 수치에 "구 세팅" 표기 추가 + "시간 분할 효과로 바로 쓰면 안 됨"(조건 비매칭) 경고 추가
  - [4]: negative 설계 서술을 "N0→N1→N2/N3 순차 교체"에서 narrative R5의 **Popularity×Ambiguity 2×2 요인설계**(N0/N1/N2/N3, 가장 깨끗한 비교는 N1→N3)로 교체
  - [5]: narrative.md "공통 통계 규약"(질병 단위 cluster bootstrap, paired bootstrap으로 모델 간 격차 판단, CI가 0 포함 시 "구분 안 됨" 서술 규칙, 미확보 시 "잠정" 캡션) 요약 추가
  - [6]: narrative.md R4의 공식 캡션("현재 수치는 seed 1회 결과이며...잠정적이다") 그대로 삽입, "핵심 관찰 1"을 "뒷받침하는 1차 증거"에서 "가능성이 있는 1차 관찰"로 톤 완화(조건 미매칭·CI 미확보 명시)
  - [7]: P1에 negative sampler 미확정 명세(학습/평가 적용 범위, N1 기준 분포, bin/가중치 파라미터) 추가, permutation audit에 Brière et al. DL2와 상반 가능성 메모 추가, 층별 히트맵의 소표본 생략 규칙 추가. P2에 신호원 ablation·debiasing 전략 재검증 항목 추가. 최종보고서 서사 분기(A/B/C, CI 확보 후 결정) 신규 추가
  - 하단 "작성 시 참고"에 narrative.md를 결과 설계의 기준 문서로 재언급
  - **확인된 불일치**: narrative.md 4번째 줄이 관련 문서로 `PROGRESS_REPORT_GUIDE.md`를 링크하는데 실제 파일명은 `PROGRESS_REPORT_OUTLINE.md`임 — narrative.md 쪽 오타로 추정, 아직 미수정

- **(추가) `src/` 구조를 narrative.md(R1~R10) 기준으로 재정리**
  - **구 파이프라인을 `src/legacy/`로 이동**(삭제 대신 — git 저장소가 아니라 복구 불가능하므로): `data_loading.py`, `subgraph.py`, `splits.py`, `baselines.py`, `eval_baselines.py`, `train_rgcn_skeleton.py`, `train_kge.py`, `load_and_score.py`. 전부 raw PrimeKG + 임시 무작위 분할("구 세팅") 기준이고, 그 결과 수치는 이미 이 로그(10/23·10/26)에 전부 기록되어 있어 narrative가 요구하는 앞으로의 작업(전부 공식 `benchmark_v1.1` 기준)에는 더 이상 필요 없음
  - **negative sampling 통합**: `official_data.py`에 있던 `sample_n0_negatives`, `known_positive_sets`, `eval_pairs_with_n0_negatives`를 `negative_sampling.py`로 전부 이동. 구버전(양쪽 다 무작위인 `sample_random_negatives`, 프로토콜 §6 N0 정의와 다름)은 `legacy/negative_sampling_old.py`로 보존. 이제 negative sampling 구현은 `negative_sampling.py` 단 한 곳이고, 파일 상단에 "동빈 님 공식 sampler로 통째로 교체될 지점, 다른 파일에서 직접 구현 금지" 명시
  - **R-번호 부여**: `official_baselines.py`→`r2_baselines.py`(R2: 규칙 기반 baseline), `official_train_rgcn.py`→`r3_train_rgcn.py`, `official_train_kge.py`→`r3_train_kge.py`(둘 다 R3: 학습 모델). `official_data.py`·`negative_sampling.py`는 R1~R10 전체가 쓰는 공유 인프라라 번호를 붙이지 않고 이름 유지(특히 `negative_sampling.py`는 동빈 님이 같은 파일명으로 교체할 수 있도록 그대로 둠)
  - 세 스크립트의 import를 전부 갱신(`from negative_sampling import ...`)하고 import 스모크 테스트로 정상 동작 확인
  - `src/README.md` 신규 작성 — 번호 규칙, 파일별 narrative 대응표, 아직 없는 R1/R4~R10 스크립트 목록, **.py vs .ipynb 기준**(단발성 학습·체크포인트 저장은 .py 유지, 여러 조건·seed 결과를 모아 비교·시각화하는 단계(R4 패널 A/B, R6 히트맵 등)는 섹션별 출력이 가능한 .ipynb로 작성하고 긴 학습은 노트북 안에서 돌리지 않기로 결정), `legacy/`의 의미 설명
  - `PROGRESS_REPORT_OUTLINE.md`의 `src/subgraph.py` 언급을 `src/legacy/subgraph.py`로 갱신

- **(추가) R4 3단계(Degree-product 재정의 → 조건 매칭 무작위 분할 → seed+CI) 완료**
  - **Degree-product 재검토 — 가설 기각**: "indication-only degree라 cold-start 질병에서 0으로 붕괴한다"는 가설을 검증하려고 전체 그래프(모든 relation, drug-disease는 결정7로 제거된) degree로 다시 계산. 결과: test query 질병 중 n_train_pos=0인 비율은 11.6%뿐(지배적 원인 아님), 전체 그래프 degree로 바꾸면 오히려 더 나빠짐(test AUROC 0.737→0.590 — 약물의 전체 degree는 "치료제로 쓰였는가"보다 훨씬 덜 구체적인 신호). → 원래 정의를 최종 결과로 유지, 전체 그래프 버전은 `degree_product_fullgraph_diagnostic`으로 `r2_baselines.py`에 진단용으로만 남김
  - **`r4_matched_split.py` 신규**: 공식 `pairs.parquet`(train+val+test 전체 32,042쌍)를 cutoff 대신 무작위로, 공식 분할과 같은 크기(train 27,798/val 1,429/test 2,815)로 재배정. candidate pool(C2)·N0 negative·그래프 마스킹(결정7)은 그대로 유지 — 분할 방식만 바뀌도록 설계해 "시간 분할 효과"를 다른 조건과 분리
  - **negative_sampling.py 리팩터링**: `eval_pairs_with_n0_negatives`가 `queries` 인자를 받을 수 있게 수정해, `r4_matched_split.py`의 무작위 분할도 N0 샘플링 로직을 재구현하지 않고 그대로 재사용하게 함 (N0 구현은 여전히 이 파일 한 곳)
  - **`r2_baselines.py`/`r3_train_rgcn.py`에 `--split_mode {temporal,random_matched} --split_seed` 추가**, R-GCN은 추가로 val/test raw 점수(`disease_index`, `pos_scores`, `neg_scores`)를 체크포인트에 저장하도록 확장 (bootstrap용)
  - **`r4_bootstrap.py` 신규**: 질병 단위 cluster bootstrap(`cluster_bootstrap_auc`) + paired bootstrap(`paired_cluster_bootstrap_diff`, 같은 resample에서 "모델 − Popularity" 계산) 구현
  - **실행**: R-GCN을 seed {0,1,2} × {temporal, random_matched} 6회 재학습(배경 실행, 총 ~10분), Popularity/Degree-product도 같은 6개 조건(3 seed × 2 split_mode)으로 평가. `r4_report.py`로 pooled(3 seed) 질병 단위 cluster bootstrap 95% CI + paired bootstrap 계산
  - **결과 (test, pooled 3 seeds, 95% CI)**:

    | | 무작위 분할(조건 매칭) | 시간 분할 |
    |---|---|---|
    | Popularity | 0.8352 [0.8173, 0.8517] | 0.8453 [0.8345, 0.8557] |
    | Degree-product | 0.7615 [0.7450, 0.7773] | 0.7324 [0.7182, 0.7463] |
    | R-GCN | 0.8934 [0.8843, 0.9026] | 0.8676 [0.8578, 0.8771] |
    | **R-GCN − Popularity** | **+0.0582 [+0.0486, +0.0693]** | **+0.0222 [+0.0154, +0.0296]** |

  - **해석**: 두 분할 모두 R-GCN−Popularity의 95% CI가 0을 포함하지 않아 **R-GCN의 우위는 통계적으로 유의**. 하지만 그 크기는 시간 분할에서 뚜렷이 작음(+0.058 vs +0.022, CI 비중첩 — 서로 다른 평가 표본이라 "차이의 차이"에 대한 formal test는 아님). 라벨·negative·마스킹을 전부 고정하고 분할 방식만 바꿨는데도 "시간 분할에서 모델 이득이 줄어든다"는 방향이 재현됨 — 10/26·10/28에 보고했던 조건 비매칭 비교(0.075 vs 0.019)보다 훨씬 단단한 증거. `PAPER_RESULTS_NARRATIVE.md` R4를 "완료"로 갱신하고, "결과에 따른 분기"에 새 분기 D(모델 이득은 유의하게 있으나 시간 분할에서 유의하게 작아짐)를 추가
  - `PROGRESS_REPORT_OUTLINE.md` [6]을 이 결과로 교체(구 세팅 수치는 참고용으로 아래로 이동), [7]의 P0에서 완료된 항목 제거하고 "완료" 블록으로 이동, "최종 서사 분기"에 분기 D 반영
  - `src/README.md`에 `r4_matched_split.py`/`r4_bootstrap.py`/`r4_report.py` 추가, R4를 "완료"로 표시
  - **남은 일**: KGE(TransE/DistMult)를 이 R4 세팅(split_mode)으로 재실행 — 재튜닝(epoch 증가)과 함께 다음 작업으로 미룸. 평가 지표 확장(Recall@K 등)과 Top-K 포화 문제는 아직 미착수

- **2026-10-29: KGE 재튜닝 + BPR-MF/LightGCN 신규 구현**
  - **KGE 재튜닝**: `r3_train_kge.py`에 `--split_mode {temporal,random_matched} --split_seed` 추가, val/test raw 점수 저장 추가(R-GCN과 동일 포맷). epoch 2개 실측 137.7s(68.9s/epoch, 이 머신 128코어 중 약 40코어 상당 활용) 기준으로 기존 5 epoch(미수렴 추정)에서 30 epoch(R-GCN과 동일 학습 예산)로 늘려 재실행. TransE/DistMult × {temporal, random_matched} × seed {0,1,2} = 12개 작업을 스레드 10개로 제한해 배경에서 동시 실행 (총 소요 약 35분)
  - **BPR-MF / LightGCN 신규 구현**: 사용자가 "에폭 늘리는 것보다 다른 모델 구현을 먼저" 하자고 제안 → KGE 재튜닝은 배경 실행 유지한 채 병행 착수. 두 모델 모두 배경 KG(27 relation)를 전혀 쓰지 않고 drug-disease train positive 이분 그래프만 사용 — "그래프 구조(KG) 자체가 기여하는 바가 있는가"를 보는 대조군 역할(BPR-MF: 구조 없는 잠재 인수분해, LightGCN: 이분 그래프 propagation만, R-GCN: 전체 KG propagation — 3단 비교 설계)
    - `src/models/bipartite.py` 신규: `BPRMF`(전역 노드 임베딩 1개, 내적 점수), `LightGCN`(`build_norm_adj`로 대칭 정규화 이분 인접행렬 구성 후 layer-평균 propagation, linear/no-activation 원 논문 그대로)
    - `src/r3_train_bprmf.py`, `src/r3_train_lightgcn.py` 신규: R-GCN과 같은 N0 negative(`negative_sampling.sample_n0_negatives`) + BPR loss로 학습, `--split_mode` 지원, val_raw/test_raw 저장
    - drug_index/disease_index가 R-GCN과 같은 전역 노드 인덱스 공간(0~129,374)을 공유하는 것을 확인하고 그대로 재사용 — 별도 로컬 인덱스 매핑 불필요
    - 스모크 테스트(4 epoch, 양쪽 split_mode)로 버그 확인 후 본 실행: epochs=100(BPR-MF)/100(LightGCN), seed {0,1,2} × split_mode 2종 = 12개 작업, 스레드 2개로 제한해 KGE 스윕과 동시 실행(저비용: BPR-MF ~0.5초/epoch, LightGCN ~1.4초/epoch — KGE의 69초/epoch 대비 훨씬 가벼움, 배경 KG를 안 쓰기 때문)
    - **결과 (단일 seed별 test AUROC, CI 미확보)**:

      | | temporal | random_matched |
      |---|---|---|
      | BPR-MF | 0.851–0.862 (seed 0,1,2) | 0.901–0.904 |
      | LightGCN | 0.842–0.856 | 0.897–0.900 |

    - **관찰(잠정, CI 확보 전)**: 배경 KG를 전혀 안 쓰는 BPR-MF가 R-GCN(temporal 0.868, random_matched 0.893)과 거의 같거나 random_matched에서는 오히려 더 높게 나옴. LightGCN(이분 그래프 구조 추가)도 BPR-MF 대비 뚜렷한 개선이 없음 — "R-GCN이 전체 KG에서 얻는 추가 이득이 이분 그래프 협업 필터링 신호를 넘어서는가"에 의문을 제기하는 결과. CI로 확정 짓기 전까지는 "구분되지 않을 가능성"으로만 서술
    - `r4_report.py`에 `load_bipartite_raw` 추가해 BPR-MF/LightGCN도 pooled CI 표에 포함되도록 확장
    - `src/README.md`에 두 모델 상세 설명 추가, "계획만 있고 코드 없는 모델" 목록에서 제거
  - **다음 할 일**: 두 스윕(KGE 12개, BPR-MF/LightGCN 12개) 완료 후 `r4_report.py`로 전체 7개 모델(Popularity/Degree-product/R-GCN/TransE/DistMult/BPR-MF/LightGCN) pooled CI 산출 → `PAPER_RESULTS_NARRATIVE.md` R3 갱신(현재 stale한 "구 세팅" 서술 교체) 및 R4 표에 반영

- **(추가) 두 스윕 완료 — 전체 7개 모델 pooled CI 확정**
  - KGE 재튜닝(30 epoch) 12개, BPR-MF/LightGCN 12개 작업 모두 배경에서 정상 완료(각 ~2시간, ~15분). `r4_report.py`로 전체 7개 모델 pooled(3 seed) cluster bootstrap 95% CI 산출
  - **결과 (test, pooled 3 seeds, 95% CI)**:

    | | 시간 분할 | 무작위 분할(조건 매칭) |
    |---|---|---|
    | Popularity | 0.8453 [0.8345, 0.8557] | 0.8352 [0.8173, 0.8517] |
    | Degree-product | 0.7324 [0.7182, 0.7463] | 0.7615 [0.7450, 0.7773] |
    | R-GCN | 0.8676 [0.8578, 0.8771] | 0.8934 [0.8843, 0.9026] |
    | TransE | 0.6848 [0.6751, 0.6943] | 0.7057 [0.6959, 0.7165] |
    | DistMult | 0.6251 [0.6156, 0.6341] | 0.6271 [0.6176, 0.6373] |
    | **BPR-MF** | **0.8552 [0.8454, 0.8652]** | **0.9029 [0.8930, 0.9129]** |
    | **LightGCN** | **0.8487 [0.8368, 0.8604]** | **0.8984 [0.8883, 0.9085]** |

  - **paired bootstrap (모델 − Popularity)**:

    | | 시간 분할 | 무작위 분할 |
    |---|---|---|
    | R-GCN − Popularity | +0.0222 [+0.0154, +0.0296] (A 우위) | +0.0582 [+0.0486, +0.0693] (A 우위) |
    | BPR-MF − Popularity | +0.0099 [+0.0002, +0.0200] (A 우위, 경계값) | +0.0677 [+0.0593, +0.0765] (A 우위) |
    | LightGCN − Popularity | +0.0034 [-0.0089, +0.0149] (**구분 안 됨**) | +0.0632 [+0.0546, +0.0724] (A 우위) |

  - **KGE(TransE/DistMult) 재튜닝 결론**: 30 epoch로 늘려도 두 split_mode 모두 Popularity보다 뚜렷이 낮음(TransE 0.68–0.71, DistMult 0.62–0.63 vs Popularity 0.84 내외) — epoch 부족이 원인이 아니라 이 스코어링 방식(순수 구조적 translational/bilinear embedding, N0 negative, 이 태스크 규모) 자체의 한계로 잠정 결론. 추가 재튜닝은 우선순위 낮춤
  - **BPR-MF/LightGCN − R-GCN 비교(CI로 확정)**: **CI가 확보되자 "잠정 관찰"이 재확인됨.** 무작위 분할에서는 BPR-MF(0.9029)·LightGCN(0.8984)이 R-GCN(0.8934)과 CI가 겹치며 사실상 동등하거나 근소 우위 — 배경 KG(27 relation) 없이 drug-disease 이분 그래프 협업 필터링만으로 전체 KG propagation과 같은 성능에 도달. 시간 분할에서는 R-GCN(0.8676)이 BPR-MF(0.8552)·LightGCN(0.8487)보다 다소 높지만 CI가 상당히 겹침. 특히 LightGCN은 시간 분할에서 Popularity 대비 우위가 통계적으로 유의하지 않음(CI가 0 포함)인 반면 BPR-MF는 경계적으로 유의(+0.0099, CI 하한 0.0002) — 이분 그래프 구조를 추가(LightGCN)해도 순수 잠재 인수분해(BPR-MF) 대비 이득이 없다는 뜻이기도 함
  - **해석**: R-GCN이 쓰는 배경 KG의 추가 정보가 drug-disease 협업 필터링 신호를 유의하게 넘어서는 정도는, 적어도 이 벤치마크·N0 negative·C2 candidate 조건에서는 작거나 분할 방식에 따라 사라짐. "그래프(KG) 구조가 정말 기여하는가"라는 질문에 대해 긍정 답을 당연시할 수 없다는 근거 — R4의 "시간 분할에서 모델 이득이 줄어든다"는 발견과 함께 보고서 핵심 서사에 포함할 가치가 있음
  - **남은 일**: `PAPER_RESULTS_NARRATIVE.md` R3/R4 절을 이 7개 모델 표로 갱신, "모델 이득" 서사에 BPR-MF/LightGCN vs R-GCN 비교를 새 분기로 추가. 아직 N0 negative 한 조건만 사용 — N1/N2(동빈 님 sampler)가 나오면 이 순위가 유지되는지 재확인 필요(R5)

- **2026-10-29: R5 1차 결과 — 동빈 님 공식 N0~N3 sampler, R-GCN**
  - **동빈 님이 공식 N0~N3 sampler(`sampling/dongbeen_sampler_benchmark_v11.py`) 전달**: 2×2 요인설계(N0 random / N1 popularity-controlled / N2 ambiguity-aware / N3 둘 다), candidate universe C2, unlabeled pool = C2 − train positive, 전부 동일 negative 수(`neg_per_positive`). `bm.train_positives()`/`bm.unlabeled_pool()`만 사용해 미래 라벨 미사용 확인. 전달 즉시 실제 benchmark_v1.1 패키지로 smoke test(전체 27,798 train positive × 4조건, 94초, 정상 완료) — N1의 `mean_train_degree`(25.7)가 train positive 약물 degree 분포(median 25, g1_options.md)와 잘 맞아 popularity-matching 정상 동작 확인
  - **협의 사항 확정** (카톡/슬랙으로 받은 질문 3개에 답변):
    1. `neg_per_positive=1` — 기존 모든 모델(R-GCN/KGE/BPR-MF/LightGCN) loss가 1:1 가정이라 기존 결과와 비교 가능하게 유지
    2. **고정 negative set 방식 채택**: 동빈 님 샘플러가 seed 하나당 N0~N3를 한 번에 생성하는 구조라, 매 epoch 재샘플링하면 (특히 KGE 기준 epoch당 수십 초) 샘플링 비용이 학습 비용의 10~100배가 되어 비현실적 — seed별로 한 번만 생성해 그 seed의 학습 전체에서 재사용하는 방식으로 합의 (동빈 님도 동일하게 제안)
    3. loss 로그(`model, strategy, seed, epoch, loss` long-format CSV)와 negative set 원본(`disease_index, drug_index, strategy, train_degree, pop_bin, ambiguity_score, is_negative`)을 전부 `teamrepo/reports/`, `teamrepo/runs/negatives/seed{N}/`에 저장해 동빈 님이 직접 분포 검증 가능하게 함
  - **구현**: `negative_sampling.py`에 `load_fixed_negatives(path, strategy)` 추가(동빈 님 parquet에서 strategy 하나만 추출). `r3_train_rgcn.py`에 `--negatives_path`/`--strategy` 추가 — epoch 루프 **밖에서** 고정 negative edge를 한 번만 만들고 루프 안에서는 재사용(기존 "매 epoch `sample_n0_negatives` 재호출" 동적 방식은 `--negatives_path` 안 줄 때 그대로 유지, 하위호환). 평가(val/test) negative는 strategy와 무관하게 `args.seed`로만 고정 — paired bootstrap 성립 조건(같은 seed면 N0~N3 전부 같은 평가 표본) 충족
  - **실행**: seed {0,1,2} negative set 생성(각 94초) → R-GCN 12개 run(N0~N3 × seed{0,1,2}, 30 epoch, temporal split) 순차 실행 완료, 전부 정상 종료
  - **결과 (pooled 3 seeds, test, 질병 단위 cluster bootstrap 95% CI)**:

    | 조건 | AUROC | vs N0 (paired bootstrap) |
    |---|---|---|
    | N0 (random) | 0.8500 [0.8401, 0.8597] | — |
    | N1 (popularity-controlled) | 0.6681 [0.6554, 0.6814] | **-0.1819 [-0.1956, -0.1677]** |
    | N2 (ambiguity-aware) | 0.8541 [0.8442, 0.8635] | +0.0040 [+0.0002, +0.0079] (경계적 유의, 효과 미미) |
    | N3 (popularity + ambiguity) | 0.6705 [0.6567, 0.6847] | **-0.1796 [-0.1930, -0.1650]** |
    | N3 − N1 (popularity 고정 후 ambiguity 추가 효과) | +0.0024 [-0.0051, +0.0101] | 구분 안 됨 |
    | 상호작용 (N3−N2) − (N1−N0) | -0.0017 [-0.0106, +0.0072] | 구분 안 됨 |

  - **핵심 해석**: negative를 popularity-matched로 바꾸면(N1) R-GCN의 test AUROC가 **0.85 → 0.67로 급락**(-0.18, CI가 0과 멀리 떨어져 확실히 유의) — R2/R4에서 봐온 R-GCN 성능의 상당 부분이 "약물 popularity로 쉽게 구분되는 negative" 덕분이었다는 뜻. Ambiguity 통제(N2)는 popularity를 안 건드려서 거의 변화 없음(+0.004, 효과 크기 무시 가능한 수준). N1→N3(popularity 고정한 뒤 ambiguity 추가)도 유의한 차이 없음(CI가 0 포함) — 상호작용도 없음. 즉 **지금까지 관측된 R-GCN의 우위는 거의 전부 popularity 교란으로 설명되고, ambiguity 축은 (적어도 이 proxy로는) 독립적인 기여가 거의 없다.**
  - **R4와의 관계**: R4는 "시간 분할이 random split의 popularity-leakage 보너스를 되돌린다"는 것을 보였고(+0.058→+0.022), 이번 R5는 "negative 쪽 popularity 교란"이라는 **다른 경로**로도 같은 결론(모델 이득 상당 부분이 popularity 때문)에 도달함 — 두 독립적인 진단이 같은 방향을 가리키는 것은 가설을 뒷받침하는 강한 증거
  - **산출물**: `teamrepo/reports/n0n3_training_log.csv`(360행, loss 로그), `teamrepo/reports/r5_results.csv`(24행, seed×strategy×split AUROC), `teamrepo/reports/run_registry.csv`(12행 추가), `teamrepo/runs/negatives/seed{0,1,2}/`(동빈 님 검증용 negative set 원본). `src/r5_report.py` 신규(r4_bootstrap.py 재사용)
  - **범위 한정**: 이번 라운드는 **R-GCN 1개만** — 내일 미팅 공유용으로 먼저 확정. TransE/DistMult/BPR-MF/LightGCN의 N0~N3 비교와, RotatE/ComplEx/item-kNN/DWPC 등 미착수 모델 구현은 다음 라운드로 이어감
  - **미확정 명세 해소**: narrative.md R5 "미확정 명세"의 "N0~N3를 학습/평가 중 어디에 적용"은 **학습에만 적용, 평가는 N0 고정**으로 확정(위 구현 참고)

- **2026-10-29: R5 2차 — BPR-MF/LightGCN 추가, "구조가 popularity 의존도를 낮춘다" 발견**
  - R-GCN과 같은 방식(`negative_sampling.load_fixed_negatives_aligned` 신규 — pairwise BPR loss는 pos[i]/neg[i]가 같은 disease를 가리켜야 해서 R-GCN의 `load_fixed_negatives`와 다르게 disease 기준 정렬 후 위치 매칭이 필요)으로 `r3_train_bprmf.py`/`r3_train_lightgcn.py`에 `--negatives_path`/`--strategy` 추가, N0~N3 × seed{0,1,2} × 2모델 = 24개 run 완료(스모크 테스트 통과 후 배경 실행, 전부 정상 종료)
  - `r5_report.py`를 모델 인자를 받게 일반화(`load_r5_raw(model, strategy, seed)`)
  - **결과 (pooled 3 seeds, test AUROC, 95% CI) — N1(popularity-controlled) − N0**:

    | 모델 | N0 | N1 | N1−N0 |
    |---|---|---|---|
    | R-GCN (전체 KG) | 0.8500 [0.8401, 0.8597] | 0.6681 [0.6554, 0.6814] | **-0.1819 [-0.1956, -0.1677]** |
    | BPR-MF (구조 없음) | 0.7989 [0.7875, 0.8103] | 0.6475 [0.6329, 0.6622] | **-0.1514 [-0.1660, -0.1359]** |
    | LightGCN (이분 그래프 propagation) | 0.8302 [0.8185, 0.8416] | 0.7936 [0.7798, 0.8080] | **-0.0366 [-0.0479, -0.0255]** |

  - **핵심 발견**: LightGCN은 N1에서도 다른 두 모델보다 훨씬 적게 떨어진다(-0.037 vs R-GCN -0.182, BPR-MF -0.151) — CI는 여전히 0을 벗어나 통계적으로는 유의하지만, 효과 크기가 한 자릿수 작다. **LightGCN의 대칭 정규화 인접행렬(`D^-1/2 A D^-1/2`)이 propagation 과정에서 고차수(인기) 노드의 영향력을 명시적으로 깎아내리는 구조**라서, popularity-matched negative에서도 상대적으로 덜 흔들리는 것으로 해석됨 — BPR-MF(순수 내적, 정규화 없음)와 R-GCN(DistMult 디코더, 정규화 없음)은 둘 다 이 보정이 없어서 크게 흔들림. N2(ambiguity)·N3·상호작용은 BPR-MF/LightGCN 둘 다 R-GCN과 같은 패턴(구분 안 됨 또는 효과 미미) 재현
  - **함의**: popularity-bias를 줄이는 데 "degree로 정규화된 propagation" 자체가 하나의 구조적 완화 장치로 작동할 수 있음을 시사 — R9(처방적 전략) 설계 시 참고할 만한 단서 (Popularity-aware 학습 전략 없이도 특정 아키텍처 선택만으로 일부 완화됨)
  - **범위**: TransE/DistMult는 PyKEEN `SLCWATrainingLoop`가 자체 내장 negative sampler를 써서(R-GCN/BPR-MF/LightGCN처럼 `negative_sampling.py`를 거치지 않음) 고정 negative set을 끼워 넣으려면 학습 루프 자체를 커스터마이징해야 함 — 작업량이 더 커서 우선순위 재검토 필요, 아직 미착수
  - **산출물 갱신**: `teamrepo/reports/n0n3_training_log.csv`(2,760행), `teamrepo/reports/r5_results.csv`(73행), `teamrepo/reports/run_registry.csv`(+24행)

- **2026-10-30: R5 3차 — TransE/DistMult 완료, 전체 5개 모델 비교 완성**
  - PyKEEN `SLCWATrainingLoop`가 자체 negative sampler를 쓰는 문제를 `FixedTargetNegativeSampler`(`pykeen.sampling.NegativeSampler` 상속) 신규 구현으로 해결 — target relation(drug-disease) triple만 동빈 님 고정 negative로 덮어쓰고, 배경 KG triple은 PyKEEN 기본 random corruption 그대로 둠. 유닛 테스트로 정확성 확인(target 행은 정확히 고정 negative로, 배경 행은 기존 방식대로 동작) 후 24개 run(2모델×4조건×3seed, 30 epoch, 5 threads/job 동시 실행) 완료
  - **결과 (pooled 3 seeds, test AUROC, 95% CI)**:

    | 모델 | N0 | N1 | N1−N0 |
    |---|---|---|---|
    | TransE | 0.7874 [0.7775, 0.7968] | 0.7131 [0.7007, 0.7251] | -0.0743 [-0.0852, -0.0627] |
    | DistMult | 0.6986 [0.6900, 0.7066]* | 0.5423 [0.5341, 0.5496] | -0.1563 [-0.1642, -0.1485]* |

    (*DistMult는 seed 0만 수렴(N0 test 0.848)하고 seed 1/2는 N0에서도 거의 random(0.58~0.59)에 가까움 — N0 자체의 pooled 값이 수렴 실패로 낮게 눌려 있어 N1−N0 격차 해석에 주의. TransE는 3 seed 모두 안정적으로 수렴.)

  - **5개 모델 전체 비교 (N1−N0, popularity 통제 효과 크기순)**:

    | 모델 | 구조 | N1 − N0 |
    |---|---|---|
    | LightGCN | 이분 그래프 propagation | **-0.0366** |
    | TransE | 전체 KG(translational) | -0.0743 |
    | BPR-MF | 구조 없음 | -0.1514 |
    | DistMult | 전체 KG(bilinear)* | -0.1563* |
    | R-GCN | 전체 KG(propagation+bilinear decoder) | **-0.1819** |

  - **핵심 해석**: LightGCN이 여전히 가장 덜 흔들리고, TransE도 R-GCN/BPR-MF/DistMult보다 뚜렷이 덜 흔들림 — translational distance 기반 스코어링(TransE)이 bilinear(DistMult)·내적(BPR-MF)·관계형 decoder(R-GCN)보다 popularity 신호에 덜 의존할 가능성을 시사하지만, 단일 모델 비교라 과도한 일반화는 금물. TransE N2도 N0보다 유의하게 낮음(-0.0161)인데, 다른 네 모델은 N2 효과가 미미했던 것과 다른 패턴 — ambiguity proxy가 TransE에서는 다르게 작용할 수 있음을 시사(원인 미해명, 추가 분석 필요).
  - **DistMult 수렴 불안정성**: 이번 R5 run뿐 아니라 R3/R4에서도 DistMult가 Popularity보다 뚜렷이 낮았던 전례와 일치 — "구 결과"에서 제기된 "스코어링 방식 자체의 한계" 가설에 "seed별 수렴 불안정성"이라는 추가 설명이 생김. 추가 재튜닝(초기화, lr 스케줄)으로 해소될지는 미확인, 우선순위는 낮게 유지.
  - **산출물 갱신**: `teamrepo/reports/n0n3_training_log.csv`(3,480행), `teamrepo/reports/r5_results.csv`(121행), `teamrepo/reports/run_registry.csv`(+24행, 총 66행)
  - **세션 연속성 메모**: 이 스윕은 중간에 한 번(세션 종료로) 죽어서 `setsid nohup`으로 완전히 분리해 재시작 — 서버 재부팅(계획 정전)에도 체크포인트는 전부 살아남음(outputs/checkpoints는 영구 저장소, /tmp 스크래치만 날아감)

### 2026-11-02 (월) — 개인 코드 팀 레포 이관, val-NDCG@20 선택 구현, 평가기 PR 반영
- `src/`의 개인 모델링 코드 전체를 `teamrepo/models/`로 이관(27개 파일): `models/encoders/`(R-GCN·bipartite 모델 클래스), `models/legacy/`, 학습·리포트 스크립트 전체. 하드코딩된 절대경로를 스크립트 자신의 위치 기준으로 정리. 이관 후 전체 `--help`/report 스크립트 재실행으로 회귀 없음 확인
- `models/val_selection.py` 신규 — validation macro NDCG@20 기준 checkpoint 선택(`evaluation_protocol_20261101.md` §2) 구현. R-GCN/BPR-MF/LightGCN은 epoch 루프에 직접 연결, TransE/DistMult는 PyKEEN `TrainingCallback`(`post_epoch` 훅)으로 연결. 이제부터의 신규 학습은 전부 이 기준으로 best epoch 선택, 기존 체크포인트는 재선택하지 않고 `selection_criterion="unknown (pre-NDCG20-selection code)"`로 표시
- 찬혁 님이 작성한 공용 `evaluation/` 패키지(전체 C2 후보×질병 순위 Recall@K/NDCG@K/MRR 평가기, `all-positive-index` 프로파일 확정)가 PR로 merge됨 — `origin/main` pull해서 내 모델 코드와 연결. `models/export_scores.py` 전면 재작성: `disease_index`/`drug_index`(전역 PrimeKG index) 직접 출력, `candidate_version="C2_benchmark_v1.1"`로 통일, PyKEEN 모델(TransE/DistMult)은 체크포인트에서 `score_hrt`로 재구성해 스코어링
- **산출물**: `teamrepo/models/`(이관 완료), `teamrepo/models/val_selection.py`, `teamrepo/models/export_scores.py`(재작성)

### 2026-11-03 (화) — R5 전체 모델 실제 Recall@K/NDCG@K 평가 (AUROC 대체)
- `export_scores.py` + `evaluation evaluate-run`을 5개 모델(R-GCN/BPR-MF/LightGCN/TransE/DistMult) × N0~N3 × seed{0,1,2} = 60개 + baseline(Popularity, Degree-product) 2개 = **62개 run 전체**에 대해 실행(전체 C2 후보 2,852개 × 평가 대상 질병 1,026개 전수 순위 평가, 약 95분)
- 이어서 평가기의 `summarize`(seed 완결성 확인, 20개 그룹 전부 누락 없음) → `analyze`(disease-cluster bootstrap CI + N1-N0/N2-N0/N3-N1/N3-N2/상호작용 paired contrast, 62개 run이 동일 evaluation contract로 하나로 통합됨) → `stratify`(인기도×인기도 warm/cold 교차 heatmap, model×strategy당 대표 seed 1개 + baseline 2개 = 22개 run) 전체 실행
- **핵심 결과 (test, Recall@20, mean±std 3 seeds)**: Popularity baseline=0.1618, Degree-product=0.1340
  | 모델 | N0 | N1 | N2 | N3 |
  |---|---|---|---|---|
  | LightGCN | 0.1942±0.0038 | **0.2272±0.0065** | 0.1887±0.0024 | **0.2217±0.0113** |
  | R-GCN | 0.1289±0.0078 | **0.0053±0.0049** | 0.1350±0.0089 | **0.0065±0.0041** |
  | DistMult | 0.0579±0.0672(양봉) | **0.0027±0.0001** | 0.0482±0.0581(양봉) | **0.0064±0.0015** |
  | BPR-MF | 0.0949±0.0095 | 0.0826±0.0056 | 0.0956±0.0040 | 0.0795±0.0036 |
  | TransE | 0.0950±0.0041 | 0.0844±0.0102 | 0.0872±0.0044 | 0.0830±0.0084 |
- **AUROC 기반 결론 대비 수정**: `analyze`의 bootstrap CI로 확인한 결과, N1−N0가 R-GCN −0.1236[−0.1386,−0.1094]·DistMult −0.0552[−0.0623,−0.0486]로 popularity 통제 시 **사실상 완전 붕괴**(전체 2,852개 후보 기준 무작위 수준 이하)하는 반면, BPR-MF −0.0123[−0.0235,−0.0009]·TransE −0.0106[−0.0256,+0.0041, 0 포함]는 완만한 저하에 그침 — 기존 AUROC 서술("BPR-MF ≈ DistMult로 둘 다 취약")은 전체 후보 순위 기준에서는 **성립하지 않음**. LightGCN은 N1−N0 +0.0330[+0.0170,+0.0489]로 유일하게 popularity 통제 시 오히려 개선되며, N0 조건에서도 Popularity baseline(0.1618)을 이기는 유일한 모델
- `stratify` 결과: R-GCN N1의 recall@20은 cold~q4 전체 인기도 구간에서 거의 0 — 특정 cold-start 구간만의 문제가 아니라 전 구간에 걸친 붕괴로 확인(n_tied_candidates도 낮아 동점 아티팩트 배제)
- **scores.parquet 공유 방식 변경**: 62개 run의 `scores.parquet`(약 871MB)는 git 커밋에서 제외(`git reset --soft`로 되돌림)하고 팀 Drive로 공유하기로 변경 — `runs/*/scores.parquet`를 git 추적에서 뺀다고 기존 `.gitignore`의 `!runs/*/scores.parquet`(10/29 팀 합의) 자체를 되돌린 것은 아니며, 이번 62개 batch에 한해 용량 문제로 로컬 보관 + Drive 업로드로 처리. 업로드는 아직 미완료(이 세션에는 Drive 업로드 도구가 없어 수동 공유 필요) — `runs/<run_id>/scores.parquet` 경로에 로컬로 남아 있음. `config.yaml`·`reports/run_registry.csv`는 그대로 git에 커밋
- **산출물**: `teamrepo/reports/r5_ranking_metrics.csv`(disease-bootstrap CI, 62 run), `r5_ranking_paired_contrasts.csv`(N-조건 contrast), `r5_ranking_seed_summary.csv`(20개 그룹 seed 완결성), `r5_ranking_strata.csv`(22개 run 전체 warm/cold×인기도 교차표), `r5_ranking_heatmaps/`(대표 9장 SVG), `r5_ranking_report.md`
- **남은 일**: scores.parquet 62개 Drive 업로드(수동), `PAPER_RESULTS_NARRATIVE.md` 분기 F를 이번 전체 후보 Recall/NDCG 결과로 갱신, 찬혁 님에게 R3/R4/R5 표 교체 인계
