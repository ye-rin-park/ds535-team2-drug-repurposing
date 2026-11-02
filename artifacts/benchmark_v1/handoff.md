# Benchmark v1.1 — handoff

> **11/01 수신 확인 (Chanhyeok):** 10/27 공유 Drive의 실제 v1.1 ZIP을 수령했다.
> Parquet 8개 SHA256SUMS 및 manifest 일치, 공용 loader의 후보·train·val/test 정답/필터 집합 일치를 확인했다.
> 로컬 패키지: `data/received/benchmark_v1.1_20261027/benchmark_v1.1_20261027/Benchmark_v1.1/` (git 제외).
> [수령 검증 기록](../../reports/benchmark_v11_receipt.json), [평가 현황](../../reports/status/2026-11-01_chanhyeok.md) 참고.
> 아래 §5의 sampler 미구현 상태는 작성 당시 기록이다. 10/29 공유 sampler와 R5 N0~N3 실행 기록이 이후 생겼다.
> 10/30 회의에서 v1.2 작업 중이라고 안내했으나, 이번에 받은 패키지는 v1.1이다.

> **작성 경위**: 이 파일은 원래 Ye Rin 담당(`docs/01_Ye_Rin_Claude_Code_Execution_Brief_KO.md` G2 체크리스트)이지만 git에는 아직 올라오지 않았었다. 아래 내용은 Ye Rin이 2026-10-27에 전달한 `Benchmark_v1.1/` 패키지를 **받아서 쓰고 있는 Seok Hwan 쪽에서, 그 패키지 자체의 README/manifest/stats.json을 근거로** 채워 넣었다. Ye Rin의 확인·서명이 아직 필요하다 — 틀린 부분 있으면 직접 고쳐줘.

> **11/02 Ye Rin 확인:** 실제 `Benchmark_v1.1/` 패키지(stats.json, leakage_checks.json, parquet 스키마, `load_benchmark.py`)와 대조했다. 스키마·수치·로더 설명은 일치하며, 아래 항목만 정정했다: §2 v1 보존 위치, §3·§4 C2 정의, §4 leakage 검사 결과, §5 중복 노드 구성, §5·§6 sampler 현황.

## 1. 실제 생성 경로

Git에는 올리지 않는다(`CONTRIBUTING.md` 데이터 규칙). 현재 이 서버에서의 실제 경로:

```text
/data/user_home/ysk6491/DS535/data/processed/benchmark_v1.1_20261027/Benchmark_v1.1/
  README.md            # 패키지 설명 (아래 내용 대부분의 출처)
  load_benchmark.py     # 공용 로더 — 각자 다시 구현하지 말고 이걸 import
  build_benchmark.py    # 재현용 (원본 데이터 + 261022/scripts 필요, 팀원이 재실행할 필요는 없음)
  manifest.csv          # 파일별 row 수 + sha256
  SHA256SUMS            # sha256sum -c 로 검증
  stats.json            # 버전, cutoff, 카운트 요약
  leakage_checks.json   # 누수 검사 결과 (아래 4절)
  data/
    nodes.parquet, pairs.parquet, drugs.parquet, diseases.parquet,
    graph_train.parquet, graph_masked_edges.parquet,
    drug_targets.parquet, disease_genes.parquet
```

원본 zip: `/data/user_home/ysk6491/DS535/data/processed/benchmark_v1.1_20261027.zip`

**`T2_DATA_DIR` 관련 주의**: 이 서버에는 `T2_DATA_DIR`이 설정돼 있지 않고, `README.md`의 기본 경로(`저장소 상위 폴더/Data`)에도 파일이 없다. `T2_DATA_DIR`/`scripts/download_sources.sh`는 **원본 소스**(`primekg/kg.csv`, OpenTargets zip)용 경로이고, 이 벤치마크 v1.1 패키지는 그와 별개로 Ye Rin이 직접 전달한 **파생 산출물**이라 위 절대경로가 현재로선 유일한 위치다. 다른 사람 환경에서 쓰려면 이 디렉터리를 복사하거나, 받은 사람이 본인 쪽 경로를 이 파일에 추가로 기록할 것.

## 2. Schema version / 생성 정보

`stats.json` 그대로:

```json
{
  "version": "benchmark_v1.1",
  "built_at": "2026-10-27T18:01:00+09:00",
  "cutoffs": {"t_train": "2021-06-30", "t_val": "2022-12-31", "t_test": "2026-09-30"}
}
```

v1 → v1.1 변경점은 `t_train` 하나뿐: 2020-12-31 → 2021-06-30 (PrimeKG 소스 수집 종료일, Chandak et al. 2023 Methods 기준 — graph snapshot이 `t_train`보다 미래가 아니게 맞춤). **test 집합은 v1과 동일**(2,815쌍). v1은 민감도 분석용으로 `Benchmark_v1/` 패키지(`benchmark_v1_20261027.zip`)에 보존돼 있다.

## 3. 권장 구조 ↔ 실제 파일 대응표

`docs/01_Ye_Rin_Claude_Code_Execution_Brief_KO.md` §7의 권장 파일명과 실제 패키지가 다르다. **새로 만들지 말고 아래 대응으로 그대로 쓴다.**

| 권장 이름 | 실제 파일 / 컬럼 | 비고 |
| --- | --- | --- |
| `graph_train.parquet` | `data/graph_train.parquet` (`x_index, y_index, relation, display_relation`, 8,015,236행) | 이름 동일. 모든 관계 양방향, drug-disease 직접 관계 3종은 제거됨(결정7) |
| `pairs.parquet` | `data/pairs.parquet` (`drug_index, disease_index, drug_id, disease_id, split, undated, first_date, split_ph2p, first_date_ph2p, stages, n_ot_pairs, primekg_direct_relations, n_trials_pre, n_stopped_pre, all_stopped_pre, efficacy_stop_pre, safety_stop_pre`, 32,042행) | 이름 동일. `pair_id` 별도 컬럼은 없고 `(drug_index, disease_index)`가 키 |
| `splits.parquet` | `data/pairs.parquet`의 `split` 컬럼 (`train`/`val`/`test`) | 별도 파일 아님 — pairs.parquet에 통합됨. `load_benchmark.train_positives()` / `eval_queries()`로 접근 |
| `candidates.parquet` | `data/drugs.parquet`의 `in_C1`/`in_C2` 컬럼 (`drug_index, drug_id, drug_name, train_degree, train_degree_dated, in_C1, in_C2`, 7,957행) | 별도 파일 아님 — `load_benchmark.candidates("C2")`가 `in_C2` 기준 `drug_index` 배열 반환. C2 = train positive가 1개 이상인 약물(`train_degree > 0`, 날짜 없는 train 쌍 포함; 결정6, 주 후보집합), C1 = PrimeKG 약물 전체(민감도) |
| (평가 대상 질병) | `data/diseases.parquet`의 `val_query`/`test_query` 컬럼 (`disease_index, disease_id, disease_name, n_train_pos, n_val_new, n_test_new, val_query, test_query, warm`, 17,080행) | 권장 구조엔 없던 파일이지만 evaluator가 "어떤 질병을 평가 대상으로 볼지" 판단할 때 필요 |
| `entity_map.parquet` | `data/nodes.parquet` (`node_index, node_id, node_type, node_name, node_source`, 129,375행) | PrimeKG `x_index`를 그대로 전역 node index로 씀. `drug_index`/`disease_index`도 이 공간을 공유 |
| `train_pair_features.parquet` | 해당 없음 (아직 미생성) | `drugs.train_degree`/`train_degree_dated`, `diseases.n_train_pos` 정도만 존재. ambiguity proxy용 feature는 `drug_targets.parquet`/`disease_genes.parquet`(PrimeKG 2021-06 snapshot, t_train 이전 정보) 활용 가능하나 아직 가공 안 됨 — N2 설계 시 Dongbeen 확인 필요 |
| `evidence.parquet`, `label_resolution_log.csv`, `schema_contract.md` | 해당 없음 | 미생성. 필요해지면 Ye Rin과 상의 |
| `checksums.sha256` | `manifest.csv` + `SHA256SUMS` | 역할 동일, 형식만 다름(둘 다 패키지 안에 있음) |
| `leakage_checks.json` | `leakage_checks.json` | 이름 동일, 그대로 사용 |
| `dataset_stats.json` | `stats.json` | 이름만 다름 |

## 4. 사용 가능한 범위

- 전체 PrimeKG drug–disease 쌍(Open Targets 매핑 기준) 32,042쌍: train 27,798(날짜 있음 24,393 + 날짜 없음 3,405) / val 신규 1,429(질의 질병 561) / test 신규 2,815(질의 질병 838, warm 741)
- 후보집합: C2(주, train positive가 1개 이상인 약물) 2,852개, C1(민감도, PrimeKG 약물 전체) 7,957개. C2로 커버되는 test 쌍 2,789/2,815
- 보조 endpoint(Phase 2+): train 16,759 / val 904 / test 1,908
- `leakage_checks.json`: `negative_sampling_no_future_positives`만 `skipped`(sampler가 패키지 밖에 있어 패키지 안에서 검사 불가), 나머지 전 항목 `status: pass` (graph에 drug-disease 직접 엣지 없음, pair당 split 1개, train 날짜 전부 `t_train` 이전, train-only feature 등)
- `load_benchmark.py`가 unlabeled pool/filtered ranking/그래프 변형(`primary`, `keep_contraindication`)을 전부 구현해두었으므로 **각자 다시 구현하지 않고 이걸로 import**

## 5. 미해결 제한

- **같은 (id, type) 중복 노드 63쌍 미병합** (gene/protein 61쌍, anatomy 2쌍) — `nodes.parquet`에 중복이 남아있음. 병합 여부는 `docs/protocol_v1.md` §2 "노드 키"(현재 line 52)에서 **Seok Hwan 결정 사항으로 위임**되어 있고 아직 결정 안 됨
- undated 쌍(3,405개, label 출처만 있고 날짜 없음)은 전부 train의 known positive로 포함(Protocol v1 규칙) — sensitivity 분석(`include_undated=False`)은 train 라벨에서만 제외하고 negative pool로는 옮기지 않음
- `train_pair_features.parquet`(N1/N2용 degree/exposure/ambiguity feature 가공본) 아직 미생성 — 작성 당시(10/29) 기록. 이후 Dongbeen의 N0~N3 sampler가 공유되어 R5 N0~N3 실행에 사용됨(`seokhwan/r5-rgcn-n0n3` 브랜치)
- `candidates.parquet`/`splits.parquet`라는 이름의 **별도 파일은 존재하지 않음** — 3절 대응표대로 `pairs.parquet`+`drugs.parquet` 조합으로 재구성해서 써야 함 (evaluator가 직접 그 파일을 열면 실패함)
- 승인(approval) 시점 기준 endpoint는 유효 날짜 있는 레코드가 10건뿐이라 사용 불가(`g1_options.md` Q1 참고)

## 6. 수신 담당자

| 담당자 | 사용처 | 확인 상태 |
| --- | --- | --- |
| Seok Hwan Yoon | `models/` 학습 루프 입력 | 사용 중 (R2~R4 전부 이 패키지 기준) |
| Chanhyeok Park | `evaluation/` evaluator 입력 | 11/01 실제 수령·checksum·공용 로더 대조 및 popularity/random 평가 완료. 모델 score 인계 대기 |
| Dongbeen Kim | `sampling/` N0~N3 구현 | 10/29 N0~N3 sampler 공유(R5에서 사용). `sampling/README.md`의 N0~N3 갱신 필요 |
| Ye Rin Park | 원 작성자 | 11/02 v1.1 패키지와 대조·정정 완료 |
