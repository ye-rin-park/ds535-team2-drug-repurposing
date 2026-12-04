"""R-GCN encoder + DistMult decoder (link prediction).

PyG 공식 예제(examples/rgcn_link_pred.py, FB15k-237)의 구조를 따르되
데이터를 PrimeKG로 교체한 버전. basis decomposition으로 relation별
파라미터 수를 줄인다 (project md 6.6 메모리 항목).
"""

import torch
import torch.nn as nn
from torch_geometric.nn import RGCNConv


class RGCNEncoder(nn.Module):
    def __init__(self, num_nodes, hidden_channels, num_relations, num_bases=30, num_layers=2,
                 ablate_graph=False):
        super().__init__()
        self.node_emb = nn.Parameter(torch.empty(num_nodes, hidden_channels))
        nn.init.xavier_uniform_(self.node_emb)

        # R8: "배경 KG 유무" ablation. True면 메시지 패싱(RGCNConv)을 전혀 돌리지
        # 않고 학습된 노드 임베딩을 그대로 디코더에 넘긴다 — 같은 학습 루프/목적함수/
        # negative/체크포인트 선택 기준을 유지한 채 "그래프가 있고 없고"만 바꾼다.
        self.ablate_graph = ablate_graph
        self.convs = nn.ModuleList(
            [
                RGCNConv(hidden_channels, hidden_channels, num_relations, num_bases=num_bases)
                for _ in range(num_layers)
            ]
        )

    def forward(self, edge_index, edge_type):
        if self.ablate_graph:
            return self.node_emb
        x = self.node_emb
        for i, conv in enumerate(self.convs):
            x = conv(x, edge_index, edge_type)
            if i < len(self.convs) - 1:
                x = x.relu()
        return x


class DistMultDecoder(nn.Module):
    def __init__(self, num_relations, hidden_channels):
        super().__init__()
        self.rel_emb = nn.Parameter(torch.empty(num_relations, hidden_channels))
        nn.init.xavier_uniform_(self.rel_emb)

    def forward(self, z, edge_index, edge_type):
        src, dst = edge_index
        rel = self.rel_emb[edge_type]
        return (z[src] * rel * z[dst]).sum(dim=-1)


class RGCNLinkPredictor(nn.Module):
    """encoder로 전체 그래프를 1회 인코딩한 뒤, query edge들에 대해
    DistMult 점수를 계산한다. query_edge_type은 보통 target relation
    (예: drug-disease indication) id 하나로 고정해서 쓴다."""

    def __init__(self, num_nodes, num_relations, hidden_channels=64, num_bases=30, num_layers=2,
                 ablate_graph=False):
        super().__init__()
        self.encoder = RGCNEncoder(num_nodes, hidden_channels, num_relations, num_bases, num_layers,
                                    ablate_graph=ablate_graph)
        self.decoder = DistMultDecoder(num_relations, hidden_channels)

    def encode(self, edge_index, edge_type):
        return self.encoder(edge_index, edge_type)

    def decode(self, z, query_edge_index, query_edge_type):
        return self.decoder(z, query_edge_index, query_edge_type)

    def forward(self, edge_index, edge_type, query_edge_index, query_edge_type):
        z = self.encode(edge_index, edge_type)
        return self.decode(z, query_edge_index, query_edge_type)
