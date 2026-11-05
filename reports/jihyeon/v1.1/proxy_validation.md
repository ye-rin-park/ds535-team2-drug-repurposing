# N2 proxy 시간 검증 (t_train 2021-06-30, validation 종료 2022-12-31)

- 데이터: benchmark (Benchmark_v1.1), t_train 2021-06-30
- 후보 약물 C2 2,852개 × 평가 질병 561개, unlabeled pair 1,580,565개
- 그중 validation 구간에 실제로 positive가 된 pair: 1,416개 (0.090%)
- overlap > 0 인 unlabeled pair: 35,101개 (2.22%). N2에서 sampling weight가 달라지는 후보 비율이다.

## 1. overlap 유무별 positive 전환율

| 그룹 | unlabeled pair | positive 전환 | 전환율 |
| --- | ---: | ---: | ---: |
| overlap > 0 | 35,101 | 144 | 0.410% |
| overlap = 0 | 1,545,464 | 1,272 | 0.082% |

전환율 비(overlap>0 ÷ overlap=0)는 5.0배이고, overlap 점수의 전환 예측 AUC는 0.540이다.

## 2. 인기도 구간별 전환율 (N1 통제와 같은 조건)

인기도는 약물의 t_train 이전 positive 질병 수이다. 약물 인기도의 영향을 줄이기 위해 구간별로 비교했다. overlap>0 쌍에서 전환이 없는 구간은 비를 계산하지 않았다.

| 인기도 구간 | pair | overlap>0 비율 | 전환율 (overlap>0) | 전환율 (overlap=0) | 비 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Q1 (낮음) (인기도 1–1) | 395,142 | 1.45% | 0.000% | 0.006% | 판단 불가 |
| Q2 (인기도 1–3) | 395,141 | 1.85% | 0.041% | 0.017% | 2.4배 |
| Q3 (인기도 3–8) | 395,141 | 2.42% | 0.178% | 0.043% | 4.1배 |
| Q4 (높음) (인기도 8–280) | 395,141 | 3.17% | 0.990% | 0.266% | 3.7배 |

## 해석 시 주의
- 날짜는 CT.gov 시험 시작일(공개일 아님).
- benchmark v1.1: PrimeKG snapshot(2021-06-29) ≤ t_train 이라 drug target·disease gene은 t_train 이전 정보다 (edge별 날짜는 없음).
- test 구간(2023~)은 보지 않았다.