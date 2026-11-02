"""BPR-MF / LightGCN — drug-disease 이분 그래프 전용 추천 모델.

R-GCN/KGE와 달리 배경 KG(27개 relation)를 전혀 쓰지 않고 drug-disease train
positive 엣지만으로 학습한다. drug_index/disease_index는 R-GCN과 동일하게
전역 노드 인덱스 공간(0..num_nodes-1)을 그대로 쓴다 — 다른 노드는 이 두
모델에서 참조되지 않으므로 임베딩이 갱신되지 않고 초기값에 머문다.
"""

import torch
import torch.nn as nn


class BPRMF(nn.Module):
    """잠재 인수 분해: score(drug, disease) = <emb[drug], emb[disease]>."""

    def __init__(self, num_nodes, dim):
        super().__init__()
        self.emb = nn.Embedding(num_nodes, dim)
        nn.init.normal_(self.emb.weight, std=0.1)

    def score(self, drug_idx, disease_idx):
        return (self.emb(drug_idx) * self.emb(disease_idx)).sum(-1)


class LightGCN(nn.Module):
    """drug-disease 이분 그래프 위에서 LightGCN propagation(선형, activation 없음)."""

    def __init__(self, num_nodes, dim, num_layers):
        super().__init__()
        self.emb = nn.Embedding(num_nodes, dim)
        nn.init.normal_(self.emb.weight, std=0.1)
        self.num_layers = num_layers

    def propagate(self, norm_adj):
        x = self.emb.weight
        outs = [x]
        for _ in range(self.num_layers):
            x = torch.sparse.mm(norm_adj, x)
            outs.append(x)
        return torch.stack(outs, dim=0).mean(0)

    def score(self, z, drug_idx, disease_idx):
        return (z[drug_idx] * z[disease_idx]).sum(-1)


def build_norm_adj(drug_idx, disease_idx, num_nodes):
    """train positive 엣지로 대칭 정규화된 이분 인접행렬(D^-1/2 A D^-1/2)을 만든다.

    drug_idx, disease_idx: 같은 길이의 1D LongTensor (전역 노드 인덱스).
    반환: (num_nodes, num_nodes) sparse COO, drug<->disease 양방향 엣지만 non-zero.
    """
    deg = torch.zeros(num_nodes)
    deg.scatter_add_(0, drug_idx, torch.ones_like(drug_idx, dtype=torch.float))
    deg.scatter_add_(0, disease_idx, torch.ones_like(disease_idx, dtype=torch.float))
    deg_inv_sqrt = deg.pow(-0.5)
    deg_inv_sqrt[torch.isinf(deg_inv_sqrt)] = 0.0

    row = torch.cat([drug_idx, disease_idx])
    col = torch.cat([disease_idx, drug_idx])
    values = deg_inv_sqrt[row] * deg_inv_sqrt[col]

    indices = torch.stack([row, col])
    return torch.sparse_coo_tensor(indices, values, size=(num_nodes, num_nodes)).coalesce()
