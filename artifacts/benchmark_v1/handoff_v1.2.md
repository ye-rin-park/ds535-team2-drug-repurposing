# Benchmark v1.2 — handoff

> **상태: 동결 (2026-11-09, Ye Rin).** 최종 보고서의 주 데이터는 v1.2다. 중간보고(11/8) 결과는 v1.1 기준이므로 **v1.1 결과와 v1.2 결과를 섞지 않는다.**
> 규칙 문서: `Protocol/protocol_v1.2.md` (zip 안에 포함). v1.1 handoff: [`handoff.md`](handoff.md).

## 0. v1.1 사용자가 먼저 볼 것

| 바뀐 것 | 영향 | 해야 할 일 |
| --- | --- | --- |
| known 정의(결정 4): 날짜 없는 쌍은 쌍 단위 근거가 있을 때만 known. 근거가 없으면 `unknown`(보류) | train 라벨 27,798 → 26,919. val/test 중 2021-06 snapshot에 이미 있던 448쌍(val 172, test 276)이 train으로 이동 | 학습·튜닝 다시 실행 |
| `pairs.split`에 `unknown` 값 추가 | `split ∈ {train, val, test}`를 가정한 코드 | `split == "train"` 필터는 그대로 동작. v1.1 split은 `split_v11` 열에 보존 |
| `train_positives(include_undated=)` → `include_unknown=` | 기존 인자 | `include_undated`는 deprecated 별칭으로 동작(경고만 출력) |
| `eval_queries(split, filter=)` 추가, 기본값 `"known+unknown"` | 같은 호출이라도 v1.1과 결과가 다름 | 실행 기록에 `data_version`과 zip sha256을 남김 |
| `unlabeled_pool(d)` = C2 − d의 (known ∪ unknown ∪ snapshot 쌍) | negative pool 변경 | negative set 다시 생성 |
| C2 2,852 → **2,649** | 후보 수 변화, `train_degree` 변경 | `candidates("C2")` 그대로 사용. popularity bin 재계산 |
| **중복 노드 63쌍 병합** | `graph_train` 514행, `disease_genes` 224행의 노드 번호 변경 (행 수 동일) | graph 전처리·임베딩 캐시 재생성, N2/N3 gene overlap 재계산 |

## 1. 배포본과 경로

Git에는 올리지 않는다(`CONTRIBUTING.md` 데이터 규칙).

- **zip:** `benchmark_v1.2_20261109.zip` (20개 파일, 압축 해제 약 20 MB)
- **sha256:** `8535627ef4657e3826800648833c458cecc60d7dcadf5b1a4a9d631b6cacd8c1`
- **서버 경로:** `/data/user_home/yrpark/PYR/Graph/261105/benchmark_v1.2_20261109.zip` (압축 풀린 패키지: `/data/user_home/yrpark/PYR/Graph/261105/Benchmark_v1.2/`)
- 공유 Drive에도 같은 zip을 올린다. 받은 사람은 sha256을 확인하고, 본인 쪽 경로를 이 파일에 추가로 적는다.

```text
Protocol/protocol_v1.2.md          # 규칙 (동결본)
Benchmark_v1.2/
  README.md, load_benchmark.py, build_benchmark.py
  manifest.csv, SHA256SUMS          # 파일별 행 수·sha256 (sha256sum -c SHA256SUMS)
  stats.json, leakage_checks.json
  dup_node_merge_map.csv            # 중복 노드 대응표 (v1.2 추가)
  data/
    nodes, pairs, drugs, diseases, graph_train, graph_masked_edges,
    drug_targets, disease_genes      # v1.1과 같은 파일
    ot2106_pairs, primekg_treat_pairs  # v1.2 추가: known 판정 근거 snapshot
```

수령 확인: `python -c "import load_benchmark as bm; bm.verify()"`가 `True`이면 data 10개 파일의 sha256이 manifest와 일치한다.

## 2. Schema version / 생성 정보

```json
{
  "version": "benchmark_v1.2",
  "built_at": "2026-11-05T15:31:57+09:00",
  "cutoffs": {"t_train": "2021-06-30", "t_val": "2022-12-31", "t_test": "2026-09-30"}
}
```

- cutoff는 v1.1과 같다. 바뀐 것은 known 판정 규칙(protocol §3.1a)과 중복 노드 병합(§2)이다.
- 데이터 파일은 11/05 빌드 그대로이고, 11/09 동결 때는 문서(README, protocol)만 갱신했다.
- v1.1은 비교·민감도 분석용으로 `Benchmark_v1.1/`(`benchmark_v1.1_20261027.zip`)에 그대로 보존한다.

## 3. 파일·열 변경 (v1.1 대비)

기존 열 이름과 타입은 바꾸지 않았다. 아래는 모두 추가된 것이다.

| 파일 | 추가 열 / 변경 |
| --- | --- |
| `pairs` | `split`에 `unknown` 값 추가. 새 열: `status`(known / unknown / future), `split_v11`, `primekg_treat`, `ot2106`, `extra_known`, `known_source`(`ot_dated` / `primekg` / `ot2106` / `ctgov_reg` / `pmda_year`, 여러 개면 `;`), `label_evidence`(test 22쌍 표시) |
| `drugs` | `train_degree`는 known 쌍만으로 계산. 새 열 `train_degree_incl_unknown`, `in_C2_incl_unknown` |
| `diseases` | 새 열 `n_unknown`, `n_primekg_treat`, `n_ot2106` |
| `nodes` | 새 열 `canonical_index` (63행이 자기 index와 다름) |
| `graph_train`, `disease_genes` | 병합 반영 (514행, 224행의 노드 번호 변경). 행 수 동일 |
| `ot2106_pairs`, `primekg_treat_pairs` | 새 파일. snapshot 판정 근거 |

## 4. 사용 가능한 범위

| | v1.1 | **v1.2** |
| --- | ---: | ---: |
| train (known) | 27,798 | **26,919** |
| unknown (라벨·negative 모두 아님, 평가에서 filter) | — | **1,327** |
| val 신규 (질의 질병) | 1,429 (561) | **1,257 (520)** |
| test 신규 (질의 질병 / warm) | 2,815 (838 / 741) | **2,539 (790 / 699)** |
| C2 / C1 | 2,852 / 7,957 | **2,649** / 7,957 |
| C2로 맞힐 수 있는 val / test 쌍 | 1,416 / 2,789 | 1,245 / 2,516 |
| Phase 2+ train / val / test | 16,759 / 904 / 1,908 | 17,189 / 750 / 1,632 |

- train 26,919 = 날짜 ≤ t_train 24,393 + 날짜 없음·snapshot 확인 1,907 + 날짜 없음·추가 근거 171(`ctgov_reg` 130, `pmda_year` 41) + snapshot으로 val에서 옮긴 172 + test에서 옮긴 276.
- **평가 규칙** (evaluator PR #3, CH 11/01 확정, protocol §7)
  - filter: primary `known+unknown`, 필수 민감도 `known`, 보조 `none`. test는 val 정답도 filter한다.
  - 동점은 숫자 `drug_index` 오름차순. Recall 분모는 C2 밖 정답을 포함한 전체 정답.
  - 정답이 모두 C2 밖인 질병은 **0점으로 포함**한다 (val 3개, test 1개).
  - `label_evidence` test 22쌍은 빼지 않고 표시만 한다.
- popularity baseline test NDCG@20: known+unknown 0.0855 / known 0.0855 / none 0.0752.
- `leakage_checks.json`: `negative_sampling_no_future_positives`만 `skipped`(sampler가 패키지 밖), 나머지 12개 항목 pass. v1.2에서 `duplicate_nodes_merged`, `reproducible_rebuild` 항목이 추가되었다.

## 5. 중복 노드 병합

- **대상:** 같은 (node_id, node_type)이 두 `node_index`로 등록된 63쌍 (gene/protein 61, anatomy 2). 미토콘드리아 유전자의 옛/새 이름(MT-ND5/ND5 등)과 통합되지 않은 개명 유전자(TAZ/TAFAZZIN 등). 석환님 요청(11/3)으로 데이터 쪽에서 반영했다.
- **규칙:** `graph_train` edge가 많은 노드를 대표로 남긴다(동점이면 작은 index). `node_index`는 다시 매기지 않는다. 병합된 63개 노드는 `nodes`에 행으로 남지만 edge가 0개다.
- **영향 범위:** `graph_train` 514행, `disease_genes` 224행. `drug_targets`, `graph_masked_edges`, 라벨, split, C2, 평가 질병은 바뀌지 않는다.
- 같은 (x, y, relation)인데 `display_relation`만 다른 drug–protein edge 370쌍은 원래 PrimeKG에 있는 것이라 그대로 두었다.

## 6. 미해결 제한

- **unknown 1,327쌍**은 2021-06 이전 여부를 확인할 수 없다. 대부분 TTD, DailyMed, EMA처럼 OT 21.06에 없던 출처다. 데이터에서 지우지 않고 보류로 두며, 민감도 분석에서는 `train_positives(include_unknown=True)`, `candidates("C2_incl_unknown")`로 v1.1식 규칙을 재현한다.
- **아직 끝나지 않은 검증** (결과가 규칙 변경을 요구하면 v1.2.1로 재빌드하고 이 문서에 공지한다)
  - 지현님 표본 검증: unknown 60쌍, snapshot으로 옮긴 쌍 40쌍(448쌍 중 306쌍은 옛 EFO ID 변경을 거친 매핑), `label_evidence` 22쌍
  - PMDA `year` 의미 수작업 확인(약 5건). 2020년 이하만 인정하므로 6개월 여유가 있다.
  - TTD 802쌍: 옛 TTD release 확보 가능 여부
- 결과는 "retrospective temporal-label evaluation"이다(시간 계약 B). "strict prospective"라고 쓰지 않는다.
- 승인 시점 endpoint는 사용하지 않는다(v1.1과 같음).

## 7. 수신 담당자

| 담당자 | 할 일 | 확인 |
| --- | --- | --- |
| Seok Hwan Yoon | v1.2로 재학습. graph 전처리·임베딩 캐시 재생성(노드 번호 514행 변경) | `[ ]` |
| Chanhyeok Park | v1.2 adapter를 실제 패키지로 검증, filter 3종 보고 | `[ ]` |
| Dongbeen Kim | pool·popularity bin 재계산(`train_degree` 변경), negative set 재생성, N2/N3 proxy 재계산(`disease_genes` 변경), N0~N3 QC 재실행 | `[ ]` |
| Jihyeon Ohk | 표본 검증 결과 공유 | `[ ]` |
| Ye Rin Park | 동결·배포·이 문서 작성 (11/09) | `[x]` |
