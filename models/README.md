# models/ — Graph baseline & 학습 루프

**담당:** Seok Hwan Yoon · 리뷰: Dongbeen (sampler 연결), Ye Rin (데이터 입력)

## 입력 (실제 파일명은 `artifacts/benchmark_v1/handoff.md` 3절 대응표 참고 — `candidates.parquet`/`splits.parquet`라는 별도 파일은 없음)
- `graph_train.parquet`: 학습 그래프 (`x_index, y_index, relation, display_relation`). drug-disease 직접 관계 3종은 이미 제거되어 있음
- `pairs.parquet`의 `split == "train"` 행만 positive pair로 사용 (`load_benchmark.train_positives()`)
- negative는 직접 만들지 않고 `sampling/`의 sampler를 호출 (N0/N1/N2 비교를 위해) — `sampling/` 미구현 시점에는 로컬 placeholder(N0만) 사용 가능, run의 `config.yaml`에 명시할 것

held-out(validation/test) outcome이 들어 있는 파일은 학습 코드에서 읽지 않는다.

## 출력
- `runs/<run_id>/scores.parquet`: `disease_id, drug_id, score` (+ `candidate_version`)
  - `drugs.parquet`의 `in_C2`(주 후보집합) 또는 `in_C1` 기준 후보 약물 전체 × 평가 대상 질병(`diseases.parquet`의 `val_query`/`test_query`) 모든 쌍에 대해 점수를 낸다
  - 10/29 카톡의 `disease_index, drug_index, score` 형식도 evaluator에서 지원한다. 이 형식은 전역 PrimeKG node index로 해석한다. `_id` 열을 쓰는 기존 export는 index인지 원본 ID인지 명시한다. [입력 정규화](../evaluation/README.md) 참고
- `runs/<run_id>/config.yaml`: encoder, sampler 조건, seed, 예산, data/code hash
- 실행 1건마다 `reports/run_registry.csv`에 한 줄 추가. `runs/*/scores.parquet`와 config는 공유 대상이며, 원본 benchmark와 로컬 synthetic 출력은 git 제외다

## 비교 원칙
N0/N1/N2 사이에서 encoder, train positive, 후보집합, negative 수, seed 집합, 학습 예산을 동일하게 유지한다.

## 코드 구조 (2026-11-02 이관 완료)

개인 작업 폴더 `src/`에 있던 구현 코드를 이 디렉터리로 옮겼다.
- `official_data.py`, `negative_sampling.py`, `r4_matched_split.py`: 공용 데이터/분할/negative 유틸
- `r2_baselines.py`, `r3_train_{rgcn,bprmf,lightgcn,kge}.py`: 모델별 학습 스크립트
- `r4_bootstrap.py`, `r4_report.py`, `r5_report.py`: 통계·리포트 스크립트
- `export_scores.py`: 저장된 체크포인트에서 `evaluation/`으로 넘길 전체 후보 score 생성
- `encoders/`: R-GCN·BPR-MF·LightGCN 모델 클래스 정의
- `legacy/`: 이전 버전 구현 (참고용, 활성 코드에서 참조하지 않음)
- `IMPLEMENTATION_NOTES.md`: 모델별 구현 세부사항 (구 `src/README.md`)

체크포인트(`outputs/checkpoints/`)는 용량 때문에 레포 밖(`/data/user_home/ysk6491/DS535/outputs/`)에 그대로 둔다 — 각 스크립트의 `--ckpt_dir` 기본값이 그 절대경로를 가리킨다.

## 현재 모델 목록 (2026-10-29 기준, `PROGRESS_REPORT_OUTLINE.md` [4]/[5] 분류 기준)

수치는 pooled 3-seed test AUROC, 질병 단위 cluster bootstrap 95% CI. (아래는 N0 placeholder 기준 수치이며, R5의 N0~N3 공식 sampler 결과는 `PAPER_RESULTS_NARRATIVE.md` 참고.)

| 모델 | 구분 | 상태 | temporal | random_matched |
| --- | --- | --- | --- | --- |
| Popularity | 규칙 기반 | **최종 확정** | 0.8453 [0.8345, 0.8557] | 0.8352 [0.8173, 0.8517] |
| Degree-product | 규칙 기반 | **최종 확정** (전체 그래프 degree 재정의 가설 기각, 원 정의 유지) | 0.7324 [0.7182, 0.7463] | 0.7615 [0.7450, 0.7773] |
| R-GCN + DistMult decoder | 그래프 인코더 (전체 KG, 27 relation) | 임시 (N0 교체 대기) | 0.8676 [0.8578, 0.8771] | 0.8934 [0.8843, 0.9026] |
| BPR-MF | 이분 그래프 CF, 구조 없음 (대조군) | 임시 (N0 교체 대기) — R-GCN과 CI 겹침 | 0.8552 [0.8454, 0.8652] | 0.9029 [0.8930, 0.9129] |
| LightGCN | 이분 그래프 CF, propagation만 (대조군) | 임시 (N0 교체 대기) — R-GCN과 CI 겹침 | 0.8487 [0.8368, 0.8604] | 0.8984 [0.8883, 0.9085] |
| TransE (KGE, PyKEEN) | 그래프 인코더 (전체 KG, 단일 relation) | 재튜닝 완료(30 epoch) — Popularity 미만 | 0.6848 [0.6751, 0.6943] | 0.7057 [0.6959, 0.7165] |
| DistMult (KGE, PyKEEN) | 그래프 인코더 (전체 KG, 단일 relation) | 재튜닝 완료(30 epoch) — Popularity 미만 | 0.6251 [0.6156, 0.6341] | 0.6271 [0.6176, 0.6373] |
| RotatE, ComplEx | KGE | 미착수 | — | — |
| item-kNN disease-similarity voting | 규칙 기반 | 미착수 | — | — |
| DWPC형 path 점수 (유전적 근거) | 경로 기반 | 미착수 | — | — |
| HGT, TxGNN | 그래프 인코더 | 미착수 (11/8 이후) | — | — |
| Popularity-aware debiasing 경쟁자 (Meng et al. 2025) | 처방적 전략 | 미착수 | — | — |

**핵심 발견 (BPR-MF/LightGCN vs R-GCN)**: 배경 KG(27 relation)를 전혀 쓰지 않는 BPR-MF/LightGCN이 전체 KG를 쓰는 R-GCN과 CI가 겹칠 만큼 동등하거나(random_matched에서는 근소 우위) 비슷하다 — "모델 이득이 KG 구조 자체보다 단순 drug-disease 협업 필터링에서 온다"는 잠정 결론. 상세는 `PAPER_RESULTS_NARRATIVE.md` R3 및 분기 E, `PROGRESS_LOG.md` 2026-10-29 항목 참고.
