"""Negative sampler (placeholder: uniform random).

동빈 님이 degree-matched / hard negative(임상 실패 기반) sampler로 교체할 수 있도록
입출력 형태를 고정한 별도 함수로 분리해둔다.

입력: drug_ids, disease_ids (둘 다 현재 그래프의 로컬 node-id 배열),
     positive_pairs (제외할 (drug_id, disease_id) 쌍의 set/iterable)
출력: LongTensor [2, num_neg] (row0=drug_id, row1=disease_id)
"""

import numpy as np
import torch


def sample_random_negatives(drug_ids, disease_ids, positive_pairs, num_neg, seed=0):
    rng = np.random.default_rng(seed)
    drug_ids = np.asarray(drug_ids)
    disease_ids = np.asarray(disease_ids)

    max_node_id = int(max(drug_ids.max(), disease_ids.max())) + 1
    pos_codes = np.array(
        sorted(int(d) * max_node_id + int(s) for d, s in positive_pairs), dtype=np.int64
    )

    collected_d, collected_s = [], []
    remaining = num_neg
    while remaining > 0:
        cand_d = rng.choice(drug_ids, size=remaining * 2)
        cand_s = rng.choice(disease_ids, size=remaining * 2)
        codes = cand_d.astype(np.int64) * max_node_id + cand_s.astype(np.int64)
        keep = ~np.isin(codes, pos_codes)
        cand_d, cand_s = cand_d[keep], cand_s[keep]
        take = min(remaining, len(cand_d))
        collected_d.append(cand_d[:take])
        collected_s.append(cand_s[:take])
        remaining -= take

    d = np.concatenate(collected_d)[:num_neg]
    s = np.concatenate(collected_s)[:num_neg]
    return torch.tensor(np.stack([d, s]), dtype=torch.long)
