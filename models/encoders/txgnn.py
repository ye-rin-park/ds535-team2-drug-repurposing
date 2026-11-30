"""TxGNN(Huang et al., "A foundation model for clinician-centered drug
repurposing", Nature Medicine 2024 / arXiv 2306.09942) 간이 재구현.

공식 TxGNN 코드(https://github.com/mims-harvard/TxGNN)를 그대로 포팅한 것이
아니다 — 사전학습된 임상 텍스트 인코더, 다수의 downstream task head, 공식
disease-area 분류 등은 범위 밖이다. 이 프로젝트 인프라(R-GCN 기반 encoder,
N0~N3 고정 negative, val NDCG@20 checkpoint 선택)에 맞춰 원 논문의 핵심
아이디어 두 가지만 재현한다.

1. **전체 그래프 사전학습(pretraining)**: R-GCN은 배경 KG(27 relation)로
   메시지 패싱은 하지만 loss는 target relation(drug-disease)에만 준다.
   TxGNN은 그 전에 그래프의 "모든" relation에 대한 self-supervised link
   prediction으로 encoder를 먼저 학습해서(논문 3.2절) 특정 downstream task에
   치우치지 않은 범용 표현을 얻는다 — `pretrain_encoder()`가 이 단계.
2. **disease signature 모듈**: train positive가 적은(cold-start) 질병을 위해
   원 논문은 "질병이 신약후보를 추천할 때, 자기 자신의 임베딩뿐 아니라
   비슷한 질병들의 임베딩도 함께 참고"하게 하는 외부 모듈을 쓴다(논문 3.3절).
   여기서는 비슷한 질병을 phenotype similarity 대신 **유전자 집합의 Jaccard
   유사도**로 정의한다(`disease_genes.parquet`이 train-cutoff 이전 snapshot이라
   val/test label 누수 없음). `DiseaseSignatureModule`이 이 역할을 한다.
"""

import numpy as np
import scipy.sparse as sp
import torch
import torch.nn as nn

from encoders.rgcn import DistMultDecoder, RGCNEncoder

__all__ = [
    "build_disease_similarity_topk",
    "DiseaseSignatureModule",
    "TxGNNModel",
    "pretrain_encoder",
]


def build_disease_similarity_topk(disease_genes_df, k=10):
    """질병별 유전자 집합의 Jaccard 유사도 top-k 이웃.

    scipy sparse 행렬곱으로 교집합 크기를 한 번에 계산한다(질병 x 질병 전체
    조합을 python 루프로 돌지 않음) — disease_genes 행 수(~8만)에서도 수 초면
    끝난다.

    반환: {disease_index: [(neighbor_disease_index, similarity), ...]} (자기
    자신 제외, 유사도 내림차순, 최대 k개). 유전자 정보가 없는 질병은 빈 리스트.
    """
    diseases = np.sort(disease_genes_df["disease_index"].unique())
    genes = np.sort(disease_genes_df["gene_index"].unique())
    d_pos = {d: i for i, d in enumerate(diseases)}
    g_pos = {g: i for i, g in enumerate(genes)}

    rows = disease_genes_df["disease_index"].map(d_pos).to_numpy()
    cols = disease_genes_df["gene_index"].map(g_pos).to_numpy()
    data = np.ones(len(rows), dtype=np.float32)
    M = sp.csr_matrix((data, (rows, cols)), shape=(len(diseases), len(genes)))

    inter = (M @ M.T).tocsr()  # [n_disease, n_disease], 교집합 크기
    gene_counts = np.asarray(M.sum(axis=1)).ravel()  # 질병별 유전자 수

    topk = {}
    inter_coo = inter.tocoo()
    per_disease = {}
    for i, j, v in zip(inter_coo.row, inter_coo.col, inter_coo.data):
        if i == j:
            continue
        union = gene_counts[i] + gene_counts[j] - v
        sim = float(v / union) if union > 0 else 0.0
        per_disease.setdefault(i, []).append((j, sim))

    for i, d in enumerate(diseases):
        sims = sorted(per_disease.get(i, []), key=lambda x: -x[1])[:k]
        topk[int(d)] = [(int(diseases[j]), s) for j, s in sims]
    return topk


class DiseaseSignatureModule(nn.Module):
    """mixed[d] = gate[d] * z[d] + (1-gate[d]) * weighted_mean(z[neighbors of d]).

    neighbor 가중치는 고정(유전자 Jaccard 유사도로 정규화), gate만 학습한다.
    이웃이 없는 노드(질병이 아니거나 유전자 정보 없는 질병)는 자기 자신만 쓴다
    (neighbor_adj 행이 전부 0이라 neighbor_mean=0이 되는데, has_neighbor 마스크로
    그 경우 own 그대로 반환하도록 강제한다).
    """

    def __init__(self, num_nodes, neighbor_topk, init_gate_logit=2.0):
        super().__init__()
        rows, cols, vals = [], [], []
        has_neighbor = torch.zeros(num_nodes, dtype=torch.bool)
        for d, nbrs in neighbor_topk.items():
            if not nbrs:
                continue
            w = np.array([s for _, s in nbrs], dtype=np.float32)
            w_sum = w.sum()
            if w_sum <= 0:
                continue
            w = w / w_sum
            for (n, _), wi in zip(nbrs, w):
                rows.append(d)
                cols.append(n)
                vals.append(float(wi))
            has_neighbor[d] = True

        if rows:
            idx = torch.tensor([rows, cols], dtype=torch.long)
            val = torch.tensor(vals, dtype=torch.float32)
            adj = torch.sparse_coo_tensor(idx, val, size=(num_nodes, num_nodes)).coalesce()
        else:
            adj = torch.sparse_coo_tensor(size=(num_nodes, num_nodes))
        self.register_buffer("neighbor_adj", adj)
        self.register_buffer("has_neighbor", has_neighbor)
        # 초기 gate=sigmoid(2.0)=0.88 -> 학습 초반엔 own 위주, 필요하면 학습 중 내려감
        self.gate_logit = nn.Parameter(torch.full((num_nodes,), init_gate_logit))

    def forward(self, z):
        """z: [num_nodes, hidden] -> mixed: [num_nodes, hidden]. 질병이 아닌
        노드(drug 등)는 neighbor_adj에 행이 없어 neighbor_mean=0이 되고
        has_neighbor=False라 own(z) 그대로 나간다 — 호출부는 질병 행만 쓴다."""
        neighbor_mean = torch.sparse.mm(self.neighbor_adj, z)
        gate = torch.sigmoid(self.gate_logit).unsqueeze(-1)
        mixed = gate * z + (1 - gate) * neighbor_mean
        return torch.where(self.has_neighbor.unsqueeze(-1), mixed, z)


class TxGNNModel(nn.Module):
    """RGCNEncoder(공유) + DistMultDecoder(전체 relation, 사전학습/미세조정 공용)
    + DiseaseSignatureModule(미세조정에서만 사용).

    export_scores.py와의 호환을 위해 서브모듈 이름을 RGCNLinkPredictor와
    동일하게(`encoder`, `decoder`) 유지한다 — 체크포인트 포맷이 같아서
    `score_rgcn()`을 그대로 재사용할 수 있다(`node_embeddings`에는 signature
    적용 후 최종 z를 저장)."""

    def __init__(self, num_nodes, num_relations, neighbor_topk, hidden_channels=64, num_bases=30, num_layers=2):
        super().__init__()
        self.encoder = RGCNEncoder(num_nodes, hidden_channels, num_relations, num_bases, num_layers)
        self.decoder = DistMultDecoder(num_relations, hidden_channels)
        self.signature = DiseaseSignatureModule(num_nodes, neighbor_topk)

    def encode(self, edge_index, edge_type):
        return self.encoder(edge_index, edge_type)

    def encode_signed(self, edge_index, edge_type):
        return self.signature(self.encode(edge_index, edge_type))

    def decode(self, z, query_edge_index, query_edge_type):
        return self.decoder(z, query_edge_index, query_edge_type)


def pretrain_encoder(
    model, mp_edge_index, mp_edge_type, num_nodes, num_relations, device,
    epochs, batch_edges, lr, seed, log_every=5,
):
    """배경 KG 전체 relation에 대한 self-supervised link prediction 사전학습.

    매 epoch 전체 배경 edge(~800만) 중 batch_edges개를 무작위 추출해 head 또는
    tail을 균등 무작위 노드로 교체한 negative와 BCE loss를 준다 — PyKEEN의
    기본 `BasicNegativeSampler`와 같은 방식(동일 relation 유지, 한쪽 끝만 교체).
    target relation(drug-disease)은 `graph("primary")`에 애초에 없으므로
    val/test 라벨 누수는 없다.
    """
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    rng = np.random.default_rng(seed)
    n_edges = mp_edge_index.size(1)
    losses = []
    for epoch in range(1, epochs + 1):
        model.train()
        optimizer.zero_grad()

        batch_idx = rng.integers(0, n_edges, size=min(batch_edges, n_edges))
        pos_edge = mp_edge_index[:, batch_idx]
        pos_type = mp_edge_type[batch_idx]

        corrupt_head = torch.from_numpy(rng.integers(0, 2, size=len(batch_idx)).astype(bool))
        rand_nodes = torch.from_numpy(rng.integers(0, num_nodes, size=len(batch_idx))).to(device)
        neg_edge = pos_edge.clone()
        neg_edge[0, corrupt_head] = rand_nodes[corrupt_head]
        neg_edge[1, ~corrupt_head] = rand_nodes[~corrupt_head]

        z = model.encode(mp_edge_index, mp_edge_type)
        pos_score = model.decode(z, pos_edge, pos_type)
        neg_score = model.decode(z, neg_edge, pos_type)

        scores = torch.cat([pos_score, neg_score])
        labels = torch.cat([torch.ones_like(pos_score), torch.zeros_like(neg_score)])
        loss = torch.nn.functional.binary_cross_entropy_with_logits(scores, labels)
        loss.backward()
        optimizer.step()
        losses.append(loss.item())

        if epoch % log_every == 0 or epoch == epochs:
            print(f"  [pretrain] epoch {epoch:3d} | loss {loss.item():.4f}")
    return losses
