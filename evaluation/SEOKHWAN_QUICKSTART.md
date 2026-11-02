# Seok Hwan — 모델 score 평가 실행 안내

평가기는 모델을 재학습하지 않는다. 저장된 모델이 낸 score를 읽어서 validation/test의
Recall/NDCG@10/20/50, MRR, warm/cold, coverage, 질병별 결과와 Top-K를 생성한다.
Benchmark v1.1에서 실제 popularity/random 실행 완료. **학습 모델의 score 파일은 아직 받지 못했으므로 그 결과를 검증했다고 주장하지 않는다.**

## 1. 코드와 환경

저장소 루트에서 실행한다. 이미 같은 이름의 브랜치를 사용 중이면 새로 만들지 말고 그 브랜치를 갱신한다.

```bash
git fetch origin
git switch --track origin/chanhyeok/evaluator
python3.11 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pytest -q
```

Python 3.10 이상이면 된다. 모델 환경의 torch/PyG/DGL은 필요 없다.

## 2. 필요한 파일

- 예린님 제공 `Benchmark_v1.1/` 폴더: `load_benchmark.py`, `manifest.csv`, `SHA256SUMS`, `stats.json`, `data/` 포함.
- 실행 1건의 **전체 후보** `scores.parquet`.
- 같은 실행의 `config.yaml`: 최소 `run_id`, `encoder` 또는 `model`, `seed`, `data_version`, `candidate_version`, `code_hash` 필요.

권장 score 열은 `disease_index, drug_index, score`다. 인덱스는 전체 PrimeKG node index이며 모델 내부의
연속 번호/local embedding index가 아니다. `disease_id, drug_id` 열이라면 전역 index인지 원래 ID인지 명시한다.
두 종류의 ID 열을 한 파일에 동시에 넣지 않는다. 큰 score가 높은 순위이며 확률로 정규화할 필요는 없다.
**sigmoid 적용 전 raw logit을 권장한다.** 포화 때문에 동점으로 바뀐 점수는 evaluator가 복원할 수 없다.

기본 C2는 **2,852 약물 × 1,026 질병(val_query OR test_query) = 2,926,152행**이다.
알려진 positive도 점수를 포함한다. evaluator가 split에 맞춰 필터한다.
Top-K만 저장한 파일, sampled-negative 평가용 파일, 누락·중복·NaN/무한 score는 받지 않는다.

예: 모델 출력의 원래 global index와 점수를 다음 형식으로 저장한다.

```python
import pandas as pd

pd.DataFrame({
    "disease_index": disease_global_indices,
    "drug_index": drug_global_indices,
    "score": predicted_scores,
}).to_parquet("runs/<run_id>/scores.parquet", index=False)
```

위 세 배열은 길이가 같아야 하며 전체 후보의 각 쌍을 정확히 한 번씩 포함해야 한다.
현재 evaluator가 모델의 forward pass나 score export를 대신 구현하는 것은 아니다.

## 3. 한 명령으로 validation/test 평가

아래는 Git에 이미 있는 **임시 N0 config**를 사용하는 예다. 첫 번째 경로는 handoff에 기록된 서버 경로이며
패키지를 다른 위치에 두었다면 바꾼다. `scores.parquet`는 모델 담당 환경에서 생성한 파일이어야 한다.

```bash
.venv/bin/python -m evaluation evaluate-run \
  --benchmark-dir /data/user_home/ysk6491/DS535/data/processed/benchmark_v1.1_20261027/Benchmark_v1.1 \
  --scores runs/rgcn_N0_temporal_seed0/scores.parquet \
  --run-config runs/rgcn_N0_temporal_seed0/config.yaml \
  --condition N0_temporary \
  --score-id-space index \
  --protocol-profile all-positive-index \
  --out-dir outputs/rgcn_N0_temporal_seed0_eval
```

정식 sampler 실행은 해당 run의 scores/config 경로로 바꾸고 `--condition N0`, `N1`, `N2`, `N3` 중 실제 조건을 쓴다.
임시 N0를 정식 N0로 표시하면 중단한다. `config.condition`이 있으면 명령과 같아야 한다.
원본 drug_id/disease_id를 사용한 export는 `--score-id-space source-id`로 바꾼다.
validation만 우선 연결하려면 `--splits validation`을 추가한다. 기본값은 validation과 test 둘 다다.
위 예제는 v1.1 temporal용이다. v1.2 세 필터, `--prepared-dir`을 쓰는 random_matched,
여러 run 일괄 실행·CI·결과표·히트맵은 [추가 실행 안내](EXTENDED_QUICKSTART.md)에 있다.

후보 version 문자열은 config의 값을 그대로 사용한다. `C2_local_v1.1 ...`와 `C2_benchmark_v1.1`을 자동으로
같다고 간주하지 않는다. 모델 간 비교표를 합치기 전에 실제 후보 hash와 version 계약을 대조한다.
score 파일에 candidate_version 열이 있으면 config와 완전히 같아야 한다.

## 4. 성공 결과와 전달할 것

```text
outputs/<평가 폴더>/
  run_manifest.json       # completed/failed, 원본 config·score hash, 실패 사유
  model_config.yaml       # 전달받은 학습 config 원본 복사
  inputs/preparation.json # provider checksum·공용 로더 대조 근거
  inputs/*.parquet        # ID를 정규화한 evaluator 입력
  validation/
    summary.json, per_disease.csv, topk.parquet, positive_ranks.parquet
  test/
    summary.json, per_disease.csv, topk.parquet, positive_ranks.parquet
```

실패 시 종료 코드 2와 오류 메시지를 확인한다. 결과 폴더가 이미 있으면 덮어쓰지 않으므로 새 폴더 이름을 쓴다.
metadata 오류는 평가 폴더를 만들기 전에 거부하고, 변환/평가 중 실패는 `run_manifest.json`에 남긴다.

찬혁에게 **scores.parquet + config.yaml**을 전달하거나, 직접 평가한 경우 원본 config와 provenance를 포함한 **평가 출력 폴더**를 공유하면 된다.
`runs/*/scores.parquet`는 이제 Git 추적 가능하다. 원본 benchmark와 `outputs/`는 git 제외이므로
Drive 파일 또는 접근 가능한 경로로 전달해도 된다. 실제 공유 전에 `git status`에서 score가 포함됐는지 확인한다.

## 5. 해석·남은 확인

- [11/01 확정 규칙](../docs/evaluation_protocol_20261101.md)의 `all-positive-index`가 기본값이다. 후보 밖 positive를 분모에 포함하고 숫자 index로 동점을 처리하며, 정답이 전부 후보 밖인 질병도 0점으로 포함한다.
- `v1.1-rc`는 같은 수학의 과거 재현용, `chanhyeok-draft`는 이전 제안의 민감도 분석용이다. 다른 프로필/코드 버전 결과는 섞지 않는다.
- 향후 checkpoint 선택은 validation macro NDCG@20 최대화, 동률이면 더 이른 epoch로 고정한다. 기존 checkpoint는 실제 선택 기준을 config/인계에 기록하며 소급 변경했다고 주장하지 않는다.
- 평가용 popularity 그림은 train 양의 degree 4분위 + cold, 질병 10개 미만 셀 숨김을 사용한다. 이는 동빈님 학습 sampler bin을 변경하지 않는다.
- [실제 기준선 결과](../reports/baseline_v11_summary.csv), [평가 규칙 상세](README.md), [보고서 초안](../reports/chanhyeok_progress_report_draft.md).
