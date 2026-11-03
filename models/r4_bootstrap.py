"""R4 전제조건 2: 질병 단위 cluster bootstrap + paired bootstrap (narrative.md 공통 통계 규약).

불확실성은 질병 단위 cluster bootstrap 95% CI로 본다 (Top-K/pair 평가가 질병별로
계산되고, 같은 질병에서 나온 positive/negative 쌍은 서로 독립이 아니기 때문).
모델 간 격차("모델 − Popularity")는 개별 CI의 겹침이 아니라, 같은 resample에서
둘의 차이를 계산하는 paired bootstrap으로 판단한다 (narrative.md 공통 통계 규약).

입력 형식: 하나의 평가(split, seed)에서 나온 (disease_index, pos_scores, neg_scores)는
model 간에 반드시 같은 길이·같은 순서여야 paired bootstrap이 성립한다. 이는
`eval_pairs_with_n0_negatives(split, candidates, seed, queries=...)`를 **같은 seed로
호출**하면 자동으로 보장된다 (negative_sampling.py가 유일한 N0 구현이므로 동일 조건
재현이 보장됨).
"""

import numpy as np
from sklearn.metrics import roc_auc_score


def _group_by_disease(disease_index, pos_scores, neg_scores):
    groups = {}
    for d, p, n in zip(disease_index, pos_scores, neg_scores):
        groups.setdefault(int(d), []).append((p, n))
    return groups


def _auc_from_groups(groups, disease_sample):
    pos, neg = [], []
    for d in disease_sample:
        for p, n in groups[d]:
            pos.append(p)
            neg.append(n)
    labels = np.concatenate([np.ones(len(pos)), np.zeros(len(neg))])
    scores = np.concatenate([pos, neg])
    return roc_auc_score(labels, scores)


def cluster_bootstrap_auc(disease_index, pos_scores, neg_scores, n_boot=2000, seed=0, ci=0.95):
    """질병 단위 cluster bootstrap AUROC 95% CI. 반환: (point_auc, lo, hi, boot_aucs)."""
    groups = _group_by_disease(disease_index, pos_scores, neg_scores)
    diseases = np.array(sorted(groups.keys()))
    point = _auc_from_groups(groups, diseases)

    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot)
    for b in range(n_boot):
        sample = rng.choice(diseases, size=len(diseases), replace=True)
        boots[b] = _auc_from_groups(groups, sample)

    alpha = (1 - ci) / 2
    lo, hi = np.percentile(boots, [100 * alpha, 100 * (1 - alpha)])
    return point, lo, hi, boots


def paired_cluster_bootstrap_diff(
    disease_index, pos_a, neg_a, pos_b, neg_b, n_boot=2000, seed=0, ci=0.95
):
    """같은 평가 샘플(같은 disease_index) 위에서 모델A − 모델B의 질병 단위 paired
    bootstrap CI. 매 resample마다 같은 disease 표본을 두 모델 모두에 적용한다
    (narrative.md: "같은 resample에서 모델 − Popularity를 계산"). 반환: (point_diff, lo, hi, boot_diffs).
    """
    groups_a = _group_by_disease(disease_index, pos_a, neg_a)
    groups_b = _group_by_disease(disease_index, pos_b, neg_b)
    diseases = np.array(sorted(groups_a.keys()))
    assert diseases.tolist() == sorted(groups_b.keys()), "두 모델의 평가 샘플(disease 집합)이 다름 — 같은 seed로 평가했는지 확인"

    point = _auc_from_groups(groups_a, diseases) - _auc_from_groups(groups_b, diseases)

    rng = np.random.default_rng(seed)
    boots = np.empty(n_boot)
    for b in range(n_boot):
        sample = rng.choice(diseases, size=len(diseases), replace=True)
        boots[b] = _auc_from_groups(groups_a, sample) - _auc_from_groups(groups_b, sample)

    alpha = (1 - ci) / 2
    lo, hi = np.percentile(boots, [100 * alpha, 100 * (1 - alpha)])
    return point, lo, hi, boots


def describe_diff(label, point, lo, hi):
    verdict = "구분되지 않음 (CI가 0 포함)" if lo <= 0 <= hi else ("A가 우위" if point > 0 else "B가 우위")
    print(f"  {label:40s} diff={point:+.4f}  95% CI=[{lo:+.4f}, {hi:+.4f}]  -> {verdict}")
