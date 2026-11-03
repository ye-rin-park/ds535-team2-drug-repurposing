# sampling/ — 학습 Negative Sampling / Control (N0/N1/N2/N3)

**담당:** Dongbeen Kim  
**리뷰:** Seok Hwan (학습 통합), Jihyeon (ambiguity proxy 타당성), Ye Rin (benchmark / train-only 특성)

## 목적

학습 시 사용하는 unlabeled drug–disease pair를 negative로 취급하되,  
**drug popularity**와 **negative-pair ambiguity**가 모델 성능에 미치는 영향을 분리하기 위해 N0–N3의 2×2 negative-sampling 조건을 사용한다.

> sampled negatives는 임상적으로 확인된 true negative가 아니라  
> **“unlabeled pairs treated as negatives during training”**으로 해석한다.

---

## 조건

| 조건 | Popularity control | Ambiguity control | 내용 |
| --- | :---: | :---: | --- |
| **N0 Random** | X | X | disease별 unlabeled pool에서 균등하게 random sampling |
| **N1 Popularity** | O | X | train-positive drug의 popularity-bin 분포를 맞추어 sampling |
| **N2 Ambiguity** | X | O | popularity는 통제하지 않고 ambiguity가 높은 pair의 sampling probability를 낮춤 |
| **N3 Popularity + Ambiguity** | O | O | N1의 popularity-bin 분포를 유지하면서 같은 bin 내부에서 ambiguity downweighting 적용 |

### 주요 비교

- **N1 − N0**: popularity control 효과
- **N2 − N0**: ambiguity control 효과  
  - 단, popularity가 통제되지 않으므로 degree/popularity 변화가 함께 섞일 수 있음
- **N3 − N1**: popularity를 통제한 상태에서의 ambiguity control 효과  
  - **primary controlled comparison**
- **N3 − N2**: ambiguity control이 적용된 상태에서의 popularity control 효과

2×2 interaction은 다음과 같이 정의할 수 있다.

```text
(N3 - N1) - (N2 - N0)
```

---

## Negative Pool

Benchmark **v1.1**의 primary candidate universe인 **C2**를 사용한다.

Disease `d`에 대한 unlabeled pool은:

```text
C2 drugs - train positives for disease d
```

로 정의한다.

### Leakage 방지 원칙

- sampler는 **train positive만 사용**한다.
- validation/test에서 미래에 positive가 되는 pair를 사전에 제외하지 않는다.
- future positive 여부는 negative sampling에 사용하지 않는다.
- sampled negative와 future positive의 overlap은 sampling 완료 이후 post-hoc diagnostic으로만 확인한다.
- 모든 popularity / ambiguity feature는 cutoff 이전 정보만 사용한다.

---

## Sampling Budget

현재 primary 설정은 다음과 같다.

```text
positive : negative = 1 : 1
```

즉 각 train positive마다 negative 1개를 생성한다.

모든 N0–N3 조건에서:

- 동일한 positive set
- 동일한 candidate universe
- 동일한 negative 수
- 동일한 seed set
- 동일한 학습 budget

을 사용한다.

Primary seeds:

```text
{0, 1, 2}
```

따라서 기본 실험은:

```text
3 seeds × 4 conditions = 12 runs
```

이다.

---

## Fixed Negative Set

Negative set은 **매 epoch마다 새로 sampling하지 않는다.**

각 seed × strategy 조합별로 negative set을 한 번 생성한 후, 해당 training run의 모든 epoch에서 동일한 negative set을 사용한다.

예:

```text
seed0/
  N0
  N1
  N2
  N3

seed1/
  N0
  N1
  N2
  N3

seed2/
  N0
  N1
  N2
  N3
```

이를 통해:

- 조건 간 비교의 재현성 확보
- epoch별 sampling variability 제거
- sampling 비용 감소

를 목표로 한다.

---

## N0 — Random Sampling

각 disease의 unlabeled pool에서 균등하게 negative를 추출한다.

```text
P(r | d) = uniform
```

N0는 popularity 및 ambiguity control을 적용하지 않는 baseline이다.

---

## N1 — Popularity-Controlled Sampling

Drug popularity는 cutoff 이전 train positive를 기준으로 한:

```text
drugs.train_degree
```

를 사용한다.

`train_degree`를 quantile-based popularity bin으로 나누고, 각 disease에서 train-positive drug의 popularity-bin 분포를 계산한다.

Negative sampling 시 동일한 bin count를 맞추도록 negative를 추출한다.

예:

```text
train-positive target:
degQ1 = 1
degQ3 = 2
degQ4 = 7

N1 negatives:
degQ1 = 1
degQ3 = 2
degQ4 = 7
```

현재 설정은 `n_pop_bins = 5`를 요청하지만, train-degree tie로 인해 quantile boundary가 중복되는 경우 실제 형성되는 bin 수는 줄어들 수 있다.

현재 audit에서는 실제 bin이:

```text
degQ1
degQ2
degQ3
degQ4
```

의 4개로 형성되었다.

---

## N2 — Ambiguity-Aware Sampling

N2는 popularity distribution을 강제로 맞추지 않는다.

대신 biological plausibility가 높은 unlabeled pair를 지나치게 확신해서 negative로 사용하는 문제를 줄이기 위해, ambiguity가 높은 pair의 sampling probability를 낮춘다.

### Primary ambiguity proxy

Drug target set과 disease gene set의 normalized overlap을 사용한다.

```text
drug_targets.parquet
disease_genes.parquet
```

모두 PrimeKG의 cutoff 이전 snapshot으로부터 구성한다.

개념적으로:

```text
ambiguity(drug, disease)
    ∝ normalized overlap(
        drug targets,
        disease-associated genes
      )
```

이다.

Drug target과 disease-associated gene 사이의 overlap이 클수록 해당 pair를 생물학적으로 plausible한 unlabeled pair로 보고, negative로 뽑힐 확률을 낮춘다.

### Soft downweighting

Ambiguous pair를 완전히 제거하지 않고 sampling weight를 감소시키는 방식으로 적용한다.

현재 sampler configuration:

```text
ambiguity_weight_floor = 0.1
```

즉 ambiguity가 높더라도 sampling probability가 완전히 0이 되지 않도록 한다.

---

## N3 — Popularity + Ambiguity

N3는 N1의 popularity control과 N2의 ambiguity control을 함께 적용한다.

순서는:

1. N1과 동일하게 target popularity-bin count를 결정
2. 각 popularity bin 안에서 후보를 제한
3. 같은 bin 내부에서 ambiguity가 높은 pair의 sampling probability를 낮춤
4. N1과 동일한 bin count만큼 negative 생성

따라서 N1과 N3는:

```text
동일한 popularity-bin distribution
```

을 유지해야 한다.

N1과 N3의 차이는 ambiguity control 적용 여부뿐이어야 하므로:

```text
N3 vs N1
```

이 ambiguity-aware sampling의 primary controlled comparison이다.

---

## 입력 데이터

Benchmark v1.1에서 다음 정보를 사용한다.

```text
pairs.parquet
drugs.parquet
diseases.parquet
drug_targets.parquet
disease_genes.parquet
```

주요 역할:

```text
pairs.parquet
  → train positive 정의

drugs.parquet
  → train_degree
  → C2 candidate 여부

diseases.parquet
  → train disease statistics

drug_targets.parquet
  → drug target proteins

disease_genes.parquet
  → disease-associated proteins
```

Sampler에서는 validation/test label을 feature나 negative-pool 구성에 사용하지 않는다.

---

## 출력

Negative set은 seed × strategy 단위로 저장한다.

예:

```text
runs/negatives/
├── seed0/
├── seed1/
└── seed2/
```

각 negative row에는 최소한 다음 정보가 포함되어야 한다.

```text
strategy
seed
disease_index
drug_index
```

QC 및 분석을 위해 가능하면 다음도 함께 기록한다.

```text
train_degree
pop_bin
ambiguity_score
```

---

## Sampling QC

각 seed에 대해 N0–N3 생성 후 다음 항목을 검증한다.

### 1. Negative budget

```text
|N0| = |N1| = |N2| = |N3|
```

또한 각 disease별 negative 수도 동일해야 한다.

### 2. Duplicate

각 strategy 내부에서:

```text
duplicate (disease, drug) pair = 0
```

이어야 한다.

### 3. Train-positive overlap

```text
sampled negatives ∩ train positives = ∅
```

이어야 한다.

### 4. Popularity control

N1과 N3가 동일한 popularity-bin count를 가져야 한다.

```text
PopularityDist(N1) = PopularityDist(N3)
```

각 disease 단위에서도 동일한지 확인한다.

### 5. Ambiguity control

기대 방향:

```text
mean ambiguity(N2) < mean ambiguity(N0)
mean ambiguity(N3) < mean ambiguity(N1)
```

이다.

### 6. Degree confounding

N2는 popularity를 직접 통제하지 않으므로:

```text
DegreeDist(N0) vs DegreeDist(N2)
```

도 함께 확인한다.

N0–N2 degree distribution 차이가 큰 경우 N2 성능 변화에는 ambiguity와 popularity 효과가 섞여 있을 수 있다.

따라서 ambiguity 효과의 주요 해석은 N1–N3 비교를 우선한다.

---

## 현재 Sampling Audit 결과

Seeds `{0,1,2}`에서 모두 동일한 구조로 negative set이 생성되었다.

각 seed에서:

```text
N0 = 27,798
N1 = 27,798
N2 = 27,798
N3 = 27,798
```

이며 duplicate sampled pair는 발견되지 않았다.

또한 1,925개 train disease 모두에서 N0–N3의 negative 수가 동일했다.

### Popularity control

세 seed 모두 N1과 N3의 popularity-bin 분포는 정확히 동일했다.

```text
degQ1   ≈  6.30%
degQ2   ≈  5.42%
degQ3   ≈ 15.08%
degQ4   ≈ 73.20%
```

Disease 단위에서도 N1과 N3의 target bin count가 동일하게 유지되었다.

### Ambiguity control

N0 → N2 평균 ambiguity 감소:

```text
seed 0: 약 65.1%
seed 1: 약 65.0%
seed 2: 약 68.3%
```

N1 → N3 평균 ambiguity 감소:

```text
seed 0: 약 57.3%
seed 1: 약 55.1%
seed 2: 약 55.3%
```

따라서 ambiguity-aware sampling은 세 seed에서 일관되게 의도한 방향으로 작동한다.

---

## 해석 시 주의사항

1. Sampled negative는 clinically confirmed negative가 아니다.
2. N2의 효과는 popularity 변화와 일부 섞일 수 있으므로 N2−N0만으로 ambiguity 효과를 단정하지 않는다.
3. Ambiguity 효과의 primary comparison은 **N3−N1**이다.
4. Evaluation 결과를 본 뒤 sampler 규칙이나 hyperparameter를 변경하지 않는다.
5. Negative sampling은 cutoff 이전 정보만 사용하고 future label을 사용하지 않는다.
