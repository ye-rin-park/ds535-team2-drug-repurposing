# Test label audit (Benchmark v1.2.1) — 2026-12-07, 지현

test 정답 1,837쌍의 근거 시험 기록을 점검한 결과. Final report Section 6 "Sensitivity to test labels", Appendix E (Table 11).

## Table 11 다시 계산

```bash
python artifacts/benchmark_v1/v1.2.1_diagnostics/label_audit/table11_label_sensitivity.py
```

저장된 top-50 목록(`../topk_test/`)에서 제외 쌍을 빼고 다시 채점한다. 재학습은 없다.

| Test labels | Diseases (all / warm / cold) | All | Warm | Cold |
| --- | --- | --- | --- | --- |
| Original | 660 / 590 / 70 | +0.0394 [+0.018, +0.062] | +0.0728 [+0.054, +0.093] | −0.2421 [−0.334, −0.154] |
| −262 (`X1`) | 612 / 547 / 65 | +0.0306 [+0.009, +0.053] | +0.0635 [+0.043, +0.085] | −0.2462 [−0.344, −0.151] |
| −606 (`X2`) | 533 / 478 / 55 | +0.0287 [+0.005, +0.053] | +0.0544 [+0.032, +0.077] | −0.1950 [−0.298, −0.098] |

LightGCN − Popularity, Recall@20, paired bootstrap 5,000회. Original 행은 리포트에서 Table 7 값(2,000회)을 썼기 때문에 구간 끝자리가 0.001 다르다. 다른 모델과 `X1c`/`X2c`는 `table11_paired_bootstrap.csv`.

## 제외 목록

| 파일 | 쌍 | 정의 |
| --- | ---: | --- |
| `exclusion_test_X1.csv` | 262 | 근거 시험이 그 약을 그 질병에 시험한 것이 아님 (자동 판정 + 표본 판정) |
| `exclusion_test_X2.csv` | 606 | X1 + 시작 안 한 시험만 근거(`flag_planned_only`) + 현재 WITHDRAWN |
| `exclusion_test_X1c.csv`, `X2c.csv` | 235 / 586 | 비교군으로만 쓰인 27쌍(`comparator_only_27_test.csv`)을 정답으로 둔 경우 |
| `exclusion_test_X3.csv` | 904 | X2 + cutoff 이전에 이미 알려진 쌍 후보 (상한 쪽 민감도용) |

모델 결과를 보지 않고 라벨과 근거 기록만으로 만들었다.

## 나머지 파일

| 파일 | 내용 |
| --- | --- |
| `pair_verdicts_test.csv` | test 1,837쌍 쌍별 판정 |
| `trial_codes_test_val.csv` | 쌍 × 근거 시험 단위 문제 코드 (test 2,000행, val 1,049행) |
| `type_counts_test.csv`, `type_pairs_test.csv` | 문제 유형별 쌍 수와 목록 |
| `sample_test_verdicts.csv`, `estimates_test.csv` | 층화 표본 125쌍 판정, 비율 추정 |
| `impact_test.csv` | 제외 목록별 Recall@20 |
| `manual/*.csv` | 기록을 읽고 판정한 표 8개 |
| `criteria/RUBRIC_deep_review.md` | 표본 판정 기준 |
| `cases/case_notes_test.md` | 표본 125쌍 건별 근거 (NCT, 판정 이유) |
| `rescore_with_exclusion.py` | 다른 모델의 top-k 파일로 재채점 |
| `audit_pipeline/` | 점검에 쓴 코드 (s01–s18) |

## 문제 코드

근거 시험 하나(약 × 질병 노드 × NCT)마다 붙인다. 근거 시험 전부에 hard 코드가 있으면 그 쌍은 오류.

| 코드 | 뜻 |
| --- | --- |
| `A_ot`, `A_trial`, `A_comorbid` | 질병이 다름 (Open Targets ID 오류 / 시험 대상이 노드와 다름 / 동반 질환에 쓴 약) |
| `C_mixed` | PrimeKG 묶음 노드에 다른 질병이 섞임 |
| `D_zero`, `D_cross` | basket 시험에서 투약 0명 / 다른 cohort의 약 |
| `E_periop` | 수술 마취·진통·진정 |
| `F_comp`, `F_bg`, `F_cond`, `F_role` | 비교군 / 공통 배경 치료 / 전처치 / 그 밖의 비치료 역할 |
| `G_drug` | 약 매핑 오류 |
| `H_withdrawn` | WITHDRAWN |
| `A_narrow`, `A_weak`, `D_multi`, `E_weak`, `G_weak`, `H_planned` | soft (근거가 약함) |

## 한계

- 표본 125쌍과 `manual/` 표는 한 사람이 한 번 판정했다. 일부만 다시 확인했다.
- CT.gov 기록은 2026-12-04 수집본이다.
- val은 자동 점검 일부만 했고 train은 점검하지 않았다.
- `audit_pipeline/`은 CT.gov, Open Targets, Drugs@FDA 자료를 따로 받아야 돌아간다. 응답 캐시(70 MB)는 넣지 않았다.
