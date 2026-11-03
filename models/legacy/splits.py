"""임시 무작위 분할 (예린 님의 시간 분할 데이터가 오기 전까지 사용).

주의: 이건 placeholder다. 최종본은 cutoff T 기준 시간 분할로 교체해야 한다
(project md 6.5 일정 참고).
"""

import numpy as np
import torch


def random_split_pairs(num_pairs, val_frac=0.1, test_frac=0.1, seed=0):
    """(drug_index, disease_index) positive pair 배열의 행 인덱스를
    train/val/test로 무작위 분할. 반환: dict of index arrays."""
    rng = np.random.default_rng(seed)
    perm = rng.permutation(num_pairs)

    n_val = int(num_pairs * val_frac)
    n_test = int(num_pairs * test_frac)

    val_idx = perm[:n_val]
    test_idx = perm[n_val : n_val + n_test]
    train_idx = perm[n_val + n_test :]

    return {"train": train_idx, "val": val_idx, "test": test_idx}


def pairs_to_edge_index(pos_df, idx):
    """positive pair DataFrame(drug_index, disease_index)에서 idx로 골라
    PyG edge_index 텐서([2, E])로 변환."""
    sub = pos_df.iloc[idx]
    arr = np.stack([sub["drug_index"].to_numpy(), sub["disease_index"].to_numpy()])
    return torch.tensor(
        arr, dtype=torch.long
    )


def mask_out_edges_from_graph(edge_index, edge_type, remove_pairs, num_relations_half):
    """message passing용 전체 그래프에서 val/test positive 쌍과 겹치는 엣지를 제거.

    remove_pairs: LongTensor [2, K] (정방향 drug->disease 기준).
    edge_type < num_relations_half 인 것은 정방향, 그 이상이면 역방향 관계이므로
    (dst, src)를 비교해야 한다 — add_inverse=True로 만든 그래프 가정.

    테스트/검증 쌍이 message passing 그래프에 남아 있으면 모델이 정답을
    그대로 흘려받는 데이터 누수가 생긴다 (project md 6.6 "누수" 항목).
    """
    if remove_pairs.numel() == 0:
        return edge_index, edge_type

    # 벡터화를 위해 (src, dst) 쌍을 하나의 정수로 인코딩해서 비교한다
    # (수백만 엣지에 대해 파이썬 루프를 돌리면 너무 느림).
    num_nodes = int(edge_index.max().item()) + 1

    src, dst = edge_index[0], edge_index[1]
    is_fwd = edge_type < num_relations_half
    norm_src = torch.where(is_fwd, src, dst)
    norm_dst = torch.where(is_fwd, dst, src)
    edge_codes = norm_src * num_nodes + norm_dst

    remove_codes = remove_pairs[0] * num_nodes + remove_pairs[1]
    keep_mask = ~torch.isin(edge_codes, remove_codes)

    return edge_index[:, keep_mask], edge_type[keep_mask]
