# Benchmark v1.2.1 — 데이터 패키지

작성: Ye Rin Park · **동결 2026-11-13** (rc 2026-11-11 → rc2 2026-11-13: 지현님 11/12 검토 반영 → 동결) · 기반: 동결 Benchmark v1.2 (2026-11-09)
규칙 문서: `../Protocol/protocol_v1.2.1.md` (zip 안에 포함)
근거 문서: `261111/JH_review_20261113/README.md`(지현님 검토), `261111/decision_agenda_v1.2.1_261111.md`, `261111/data_integrity_summary_261111.md`, `261111/data_integrity_final_261111.md`

> **상태: v1.2.1 동결 (2026-11-13). 재학습은 이 버전으로 한다.**
> 라벨 규칙 R1~R9 권장안과 지현님 11/12 검토를 반영한 rc2와 같은 규칙·같은 수치다. 버전 이름만 바꿔 다시 빌드했다.
> 지현님 rc2 최종 확인은 동결 후 진행한다. 규칙 변경이 필요하면 v1.2.2로 관리한다. v1.2 결과와 섞지 않는다.

## 1. v1.2와 무엇이 다른가

- **graph, 노드, drug_targets, disease_genes, snapshot 파일:** v1.2와 같다. sha256으로 확인했다.
- **새로 계산한 것:** `pairs`, `drugs`, `diseases`
- **새 파일:** `trial_evidence` (쌍 × CT.gov 시험 단위의 근거표, 감사용)

### 적용한 규칙

| 구분 | 규칙 | 내용 |
| --- | --- | --- |
| R1 (방향 확정) | 쌍 날짜 | **min(CT.gov 등록일, 실제 시작일).** 예정 시작일은 쓰지 않는다 |
| R1 | cutoff 전 공개 | cutoff 전에 등록(공개)됐지만 cutoff까지 시작하지 않은 근거만 있으면 보류 |
| R1 | 철회·중단 | 철회됐거나, 시작 기록 없이 갱신이 끊긴(UNKNOWN·SUSPENDED + 예정일) 시험만 근거면 제외 |
| R1 | 계획 시험 | 구간 안에 등록됐지만 아직 시작 안 한 시험은 정답으로 유지하고 `flag_planned_only` 표시 |
| 명백한 오류 (Level 1) | C1 계열명 확장, C2 위약 arm | 그 시험은 근거에서 뺀다. 근거가 이것뿐이면 제외 |
| rc2: C1 수정 | 요법·정해진 복합제 이름 | FOLFIRI, S-1, GP 같은 요법·복합제 이름은 계열명이 아니므로 성분 근거로 인정 (`c1_text_decisions.csv`). cannabis·장 세척제·omega-3 같은 혼합물은 계속 제외 |
| rc2: C2 수정 | 위약 단어 확인 | arm 종류가 PLACEBO·SHAM이어도 그 arm·중재 설명에 위약 단어(placebo, sham, saline, vehicle 등)가 없으면 위약으로 보지 않는다 |
| 추가 제안 | QT 양성 대조약 | 제외. rc2: 관찰 연구는 QT 규칙에서 뺐다 (관찰 연구 규칙으로 처리) |
| rc2: 건강인 시험 | 제목이 건강인 대상이고 환자를 함께 모집하지 않는 시험 | 그 시험은 근거에서 뺀다. 근거가 이것뿐이면 제외 (D2를 규칙으로 확장) |
| R4 (지현님 의견) | Supportive Care 시험 | 시험 목적이 Supportive Care인 시험은 근거에서 뺀다. 나머지 후보는 `flag_r4_candidate` 표시만 |
| R5 | 관찰 연구 | 관찰 연구만 근거면 보류 |
| R6 | 이식 전처치 | 비악성 질환에서 전처치 약으로만 쓰인 시험은 근거에서 뺀다. **rc2: 악성 질환(암)의 이식 전처치는 그 암의 근거로 인정 (K9).** 악성 여부는 질병 이름으로 판정. CAR-T·TIL 전 림프구 제거는 질병과 관계없이 근거에서 뺀다 |
| 수동 목록 | `manual_overrides.csv` 108행 | rc 21행 + 지현님 11/12 검토 45행(known 22, 제외 23) + 확실한 매핑 오류 26행(제외) + 지현님 표본 판정에서 확정한 16쌍(known 5, 제외 11). 규칙보다 우선 적용 |
| known 쪽 | 위 규칙을 train에도 적용 | OT 21.06 snapshot 근거 시험이 cutoff까지 시작하지 않았으면 보류 |

시험 상태의 정의:
- **시작함:** 시작일 종류가 ACTUAL이다. 또는 예전 기록이라 종류가 없지만 시작일이 있다(모집 전 제외). 또는 COMPLETED·TERMINATED다.
- **계획:** 모집 전, 또는 모집 중인데 시작일이 예정일이다.
- **철회·중단:** WITHDRAWN이다. 또는 SUSPENDED·UNKNOWN·TERMINATED인데 실제 시작 기록이 없다.

### 적용하지 않은 것 (v1.2.1 한계)

- **R7 염 형태의 parent 연결:** 쌍 목록 자체가 바뀌므로 따로 빌드·검증한다.
- **R4:** 설명문에서만 판단되는 경우는 표시만 했다. Supportive Care로 등록된 진짜 치료 시험이 같이 빠지는 손실은 감수한다 (확인한 2쌍만 수동 복구).
- **K2 B1(하위 질병 근거를 상위 쌍에 인정), K10(OT가 연결하지 않은 cutoff 전 시험·지침·라벨):** 규칙으로 넣지 않고 확인한 쌍만 수동 목록에 넣었다.
- **등록일:** CT.gov 제출일(studyFirstSubmitDate)을 쓴다. 첫 공개일로 보면 split이 바뀌는 쌍이 65쌍 있다 (지현님 K1, 참고).
- **배경 치료(R6):** 전처치 외의 배경 치료는 반영하지 않았다.
- **A1a:** 연결에서 빠진 Phase 4 보고서 219쌍은 반영하지 않았다.
- **snapshot 근거 시험의 내용 검사:** 시작 여부만 확인했다.
- **B3 소아 → 성인 노드 7쌍, 약 이름 없음 26쌍:** 확인 후 수동 목록에 넣는다.

## 2. 수치

| | v1.2 | v1.2.1-rc (11/11) | **v1.2.1 (= rc2, 11/13)** |
| --- | ---: | ---: | ---: |
| train (known) | 26,919 | 25,220 | **25,272** |
| unknown (보류 + 제외) | 1,327 | 4,057 (2,823 / 1,234) | **4,053** (보류 2,833 / 제외 1,220) |
| val 정답 (질의 질병) | 1,257 (520) | 894 (427) | **880 (423)** |
| test 정답 (질의 질병 / warm) | 2,539 (790 / 699) | 1,871 (671 / 601) | **1,837 (660 / 590)** |
| test 중 시작 안 한 시험만 근거 (`flag_planned_only`) | — | 396 | 388 |
| test, 실제 시작한 시험만 (민감도) | — | 1,475 (587) | 1,449 (576) |
| C2 후보 약물 | 2,649 | 2,631 | 2,632 |
| C2로 맞힐 수 있는 val / test | 1,245 / 2,516 | 885 / 1,845 | 870 / 1,812 |
| Popularity test Recall@20 / AUC | 0.160 / 0.848 | 0.150 / 0.844 | **0.139 / 0.842** |
| KG 공통 이웃 test Recall@20 / AUC | 0.034 / 0.562 | 0.033 / 0.557 | **0.033 / 0.557** |
| 지현님 표본 259쌍 판정과 다른 쌍 | — | 47 (18%) | **0** |

- 점수는 `261111/scripts/kg_integrity_rc.py`로 계산했다(C2 후보, train·unknown filter, 질병별 평균).
- rc → rc2에서 Popularity만 0.150 → 0.139로 내려갔고 KG 공통 이웃은 그대로다. 빠진 매핑 오류·수동 제외 쌍이 주로 많이 쓰이는 약의 가짜 정답이었다는 뜻으로 읽힌다.
- 표본 판정 0건 불일치는 표본 쌍 일부를 수동 목록으로 직접 고친 결과를 포함한다. 표본 밖 오류율의 추정치가 아니다.

### v1.2 split → v1.2.1 split

| v1.2 \ v1.2.1 | train | unknown | val | test |
| --- | ---: | ---: | ---: | ---: |
| train 26,919 | 24,962 | **1,926** | 13 | 18 |
| unknown 1,327 | 1 | 1,296 | 2 | 28 |
| val 1,257 | **240** | **344** | 654 | 19 |
| test 2,539 | 69 | **487** | **211** | 1,772 |

- **val → train 240:** cutoff 전에 시작한 시험이 있는 쌍 232, 수동(FDA 라벨·R9·연결 안 된 시험) 8
- **val → unknown 344:** 철회·중단 101, 관찰 연구 99, cutoff 전 공개 50, 계열명 34, 수동 제외 28, Supportive Care 23, 위약 4, 건강인 2, 기타 3
- **test → unknown 487:** 철회·중단 186, 관찰 연구 91, 계열명 78, cutoff 전 공개 32, Supportive Care 30, 전처치·림프구 제거 30, 수동 제외 24, 위약 10, 기타 6
- **test → val 211:** val 구간에 등록하고 test 구간에 시작한 시험이다.
- **test → train 69:** cutoff 전에 시작한 시험 45, 수동(FDA 라벨, B3, R9, 지침, 연결 안 된 시험 등) 24
- **train → unknown 1,926:** cutoff 전 공개만 되고 시작 안 함 736, 관찰 연구로만 공개 541, 계열명 327, Supportive Care 151, 전처치 99, 위약 22, 건강인 시험 20, snapshot 시험 미시작 19, 기타 11

### rc → rc2에서 바뀐 것

| 변경 | 쌍 이동 (rc → rc2) |
| --- | --- |
| C1 요법·복합제 인정, C2 위약 단어 확인, R6 악성 질환 이식 전처치 예외 | unknown → train 84, → val 6, → test 12 |
| CAR-T·TIL 전 림프구 제거는 질병과 관계없이 제외 (rc는 이 경우를 놓쳤음, 지현님 S10) | train → unknown 20, test → unknown 19 |
| 건강인 시험 규칙 | train → unknown 19, val → unknown 1 |
| 수동 목록 87행 추가 (지현님 45 + 확실한 매핑 오류 26 + 표본 판정 16) | → unknown: test 21, val 16, train 18 / → train: unknown 20, test 4, val 3 |
| 관찰 연구로만 공개된 쌍 | 이유 열만 `R1_observational_public_before_cutoff`로 분리 (보류로 처리 같음) |
| 기타 (위 변경의 연쇄) | 9 |

## 3. 파일

| 파일 | 내용 |
| --- | --- |
| `data/pairs.parquet` | 32,042쌍. 새 열: `status`, `unknown_kind`(hold / exclude), `v121_reason`, `first_date`(R1 날짜), `split_v12`, `first_date_v12`, `flag_planned_only`, `flag_comparator_only`, `flag_r4_candidate`, `flag_r4_text_only_any`, `flag_level3`, `split_ph2p_v121` |
| `data/trial_evidence.parquet` | 쌍 × CT.gov 시험. 시험 분류(`cls`), 등록일, 시작일, 상태, 역할(arm), 계열명·위약·QT·전처치·Supportive Care·건강인 판정 |
| `data/drugs.parquet`, `data/diseases.parquet` | v1.2와 같은 정의로 다시 계산 |
| 나머지 `data/*.parquet` | v1.2와 같은 파일 |
| `manual_overrides.csv` | 사람이 확인한 108쌍 (근거 포함, 규칙보다 우선) |
| `c1_text_decisions.csv` | C1에서 계열명이 아니라고 본 OT 원문(요법·복합제)과 계속 제외할 혼합물 31개 |
| `work/ctgov_*.jsonl.gz` | CT.gov API v2 수집본 (2026-11-11 07:25~07:54 UTC, rc2에서 새 정답 근거 시험 29건 텍스트 2026-11-13 추가) |
| `work/evidence_links.parquet`, `work/ot2106_refs.parquet` | 쌍 → OT 보고서 연결, OT 21.06 근거 id (`scripts/step1*.py`로 다시 만들 수 있음) |
| `manifest.csv`, `SHA256SUMS`, `stats.json`, `leakage_checks.json` | 검증 |

## 4. 사용법

v1.2와 API가 같다. 추가된 것은 민감도 분석용 `exclude_flags=` 하나다.

```python
import load_benchmark as bm
bm.verify()
q = bm.eval_queries("test")                                          # primary
q = bm.eval_queries("test", exclude_flags=("flag_planned_only",))    # 민감도: 실제 시작한 시험만
q = bm.eval_queries("test", exclude_flags=("flag_level3",))          # 민감도: R4 후보 + 비교군만 근거인 쌍 제외
```

`unknown`은 보류와 제외를 모두 포함한다. 둘 다 정답과 negative에 쓰지 않고 평가에서 filter한다. 이유는 `v121_reason`에 있다.

## 5. 검사 (`leakage_checks.json`)

전 항목 pass. 예외는 하나다.
- `negative_sampling_no_future_positives`: skipped (sampler가 패키지 밖에 있음)
- rc의 `r4_text_coverage` warn은 rc2에서 텍스트를 받아 pass가 됐다.

새로 추가한 검사:
- `val_test_not_public_before_cutoff`: cutoff 전에 공개된 시험이 있는 val/test 쌍이 0이다.
- `graph_unchanged_from_v12`: graph 파일이 v1.2와 같다.
- `ctgov_coverage`: 시험 66k건 중 기록 누락 0
- `reproducible_rebuild`: 같은 입력으로 두 번 빌드해 sha256이 일치한다.

## 6. 다시 빌드하기

```bash
python scripts/step1_evidence.py work            # OT 연결 (약 1분)
python scripts/step1b_ot2106_refs.py work        # OT 21.06 근거 id
# CT.gov 수집본은 work/에 고정되어 있다. 다시 받으려면 scripts/fetch_ctgov.py (수집일이 바뀐다)
python build_benchmark_v121.py                   # 약 10분
```

## 7. 동결 후 남은 것

- 지현님: 최종 확인 (규칙 수정분, 표본 판정으로 추가한 수동 16행, 림프구 제거·건강인 규칙). 변경이 필요하면 v1.2.2
- R1·R4·R5·R6(악성 예외 포함)과 primary 평가 방식은 권장안을 동결 규칙에 따라 채택했다 (protocol 변경 기록). R7·A1a·K2 B1 규칙·K10은 한계로 기록
- 재학습 담당: negative pool 재생성(unknown 4,053쌍 제외), 같은 early stopping·HP sweep 예산, KG 유무 ablation

### 알려진 한계
- 변경하지 않은 정답에도 오류가 남아 있다. 표본 S14(변경 없는 val/test 정답 15쌍)의 rc 오류율 33%: 근거 내용 오류, OT가 연결하지 않은 cutoff 전 시험·지침, B4·B5. 표본 쌍만 고쳤다.
- R4는 Supportive Care로 등록된 진짜 치료 시험도 뺀다 (S09 표본 기준 209쌍 중 대략 5~65쌍).
- 등록일은 CT.gov 제출일이다. 첫 공개일로 보면 split이 바뀌는 쌍이 65쌍이다.
- 악성 여부와 건강인 시험은 이름·제목 글자로 판정했다.
