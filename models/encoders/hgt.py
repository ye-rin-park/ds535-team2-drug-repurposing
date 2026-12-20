"""HGT(Heterogeneous Graph Transformer; Hu et al., WWW 2020) encoder.

R-GCN은 모든 노드 타입(drug/disease/gene/... 10종)을 하나의 임베딩 공간에서
relation-id 하나로만 구분해 메시지를 섞는다. HGT는 (출발 타입, relation,
도착 타입) 조합마다 별도의 attention/message 가중치를 쓰는 heterogeneous
attention이라 타입별 이질성을 더 세밀하게 반영한다 — PyG 공식 `HGTConv`
(Hu et al. 2020을 그대로 구현)를 그대로 쓰고, 이 프로젝트 데이터 형식(global
node_index 기반 flat graph_train)을 PyG의 타입별 local-index 입력으로
변환하는 어댑터만 작성한다.

체크포인트 호환을 위해 encode() 출력은 R-GCN과 동일한 [num_nodes, hidden]
global 텐서로 scatter해서 반환한다 — `export_scores.py`의 `score_rgcn()`을
그대로 재사용한다(SCORERS에 "hgt": score_rgcn).
"""

import numpy as np
import torch
import torch.nn as nn
from torch_geometric.nn import HGTConv

from encoders.rgcn import DistMultDecoder

__all__ = ["build_hetero_graph", "HGTEncoder", "HGTLinkPredictor"]


def build_hetero_graph(nodes_df, graph_df):
    """flat graph_train(global node_index 기반) -> PyG HGTConv 입력 형식.

    반환:
      node_types: list[str]
      metadata: (node_types, edge_types) — HGTConv 생성자에 그대로 전달
      type_sizes: {node_type: 개수}
      type_global_idx: {node_type: LongTensor[그 타입의 global index, 오름차순]}
        (로컬 인덱스 i는 정확히 이 텐서의 i번째 원소에 대응 — 즉 로컬 임베딩
        테이블의 i번째 행 = global node_index type_global_idx[t][i]의 노드)
      edge_index_dict: {(src_type, relation, dst_type): LongTensor[2, E]} (로컬 인덱스)
    """
    nodes_sorted = nodes_df.sort_values("node_index").reset_index(drop=True)
    num_nodes = len(nodes_sorted)
    assert np.array_equal(nodes_sorted["node_index"].to_numpy(), np.arange(num_nodes)), (
        "nodes.node_index가 0..N-1 연속이라고 가정 — RGCNEncoder 등 기존 코드와 동일 가정"
    )
    type_of_global = nodes_sorted["node_type"].to_numpy()
    node_types = sorted(nodes_sorted["node_type"].unique().tolist())

    type_global_idx = {}
    local_index_global = np.empty(num_nodes, dtype=np.int64)
    for t in node_types:
        idx = np.nonzero(type_of_global == t)[0]
        type_global_idx[t] = torch.tensor(idx, dtype=torch.long)
        local_index_global[idx] = np.arange(len(idx))
    type_sizes = {t: len(type_global_idx[t]) for t in node_types}

    x_glob = graph_df["x_index"].to_numpy()
    y_glob = graph_df["y_index"].to_numpy()
    src_type = type_of_global[x_glob]
    dst_type = type_of_global[y_glob]
    rel = graph_df["relation"].to_numpy()

    edge_index_dict = {}
    keys = np.array(list(zip(src_type, rel, dst_type)), dtype=object)
    for key in {tuple(k) for k in keys}:
        mask = (src_type == key[0]) & (rel == key[1]) & (dst_type == key[2])
        local_src = local_index_global[x_glob[mask]]
        local_dst = local_index_global[y_glob[mask]]
        edge_index_dict[key] = torch.tensor(np.stack([local_src, local_dst]), dtype=torch.long)

    edge_types = sorted(edge_index_dict.keys())
    metadata = (node_types, edge_types)
    return metadata, type_sizes, type_global_idx, edge_index_dict, local_index_global


class HGTEncoder(nn.Module):
    def __init__(self, type_sizes, metadata, hidden_channels=64, num_layers=2, heads=4,
                 ablate_graph=False):
        super().__init__()
        self.node_types = metadata[0]
        self.emb = nn.ModuleDict(
            {t: nn.Embedding(type_sizes[t], hidden_channels) for t in self.node_types}
        )
        for e in self.emb.values():
            nn.init.xavier_uniform_(e.weight)
        # R8: "배경 KG 유무" ablation — RGCNEncoder와 동일하게, True면 HGTConv를
        # 전혀 돌리지 않고 타입별 학습 임베딩을 그대로 쓴다.
        self.ablate_graph = ablate_graph
        self.convs = nn.ModuleList(
            [HGTConv(hidden_channels, hidden_channels, metadata, heads=heads) for _ in range(num_layers)]
        )

    def forward(self, edge_index_dict):
        x_dict = {t: self.emb[t].weight for t in self.node_types}
        if self.ablate_graph:
            return x_dict
        for i, conv in enumerate(self.convs):
            x_dict = conv(x_dict, edge_index_dict)
            if i < len(self.convs) - 1:
                x_dict = {k: (v.relu() if v is not None else v) for k, v in x_dict.items()}
        return x_dict


class HGTLinkPredictor(nn.Module):
    """HGTEncoder + DistMultDecoder(target relation 하나만 실제로 씀, R-GCN과
    체크포인트 포맷 호환을 위해 num_relations 전체 크기로 둠)."""

    def __init__(self, type_sizes, metadata, type_global_idx, num_nodes, num_relations,
                 hidden_channels=64, num_layers=2, heads=4, ablate_graph=False):
        super().__init__()
        self.encoder = HGTEncoder(type_sizes, metadata, hidden_channels, num_layers, heads,
                                   ablate_graph=ablate_graph)
        self.decoder = DistMultDecoder(num_relations, hidden_channels)
        self.num_nodes = num_nodes
        self.hidden_channels = hidden_channels
        # 이 버퍼들은 옵티마이저 대상이 아니라 고정 인덱스 테이블이다.
        for t, idx in type_global_idx.items():
            self.register_buffer(f"_type_idx_{self._safe(t)}", idx)
        self._type_keys = list(type_global_idx.keys())

    @staticmethod
    def _safe(t):
        return t.replace("/", "_")

    def encode(self, edge_index_dict):
        x_dict = self.encoder(edge_index_dict)
        z = x_dict[self._type_keys[0]].new_zeros(self.num_nodes, self.hidden_channels)
        for t in self._type_keys:
            idx = getattr(self, f"_type_idx_{self._safe(t)}")
            z[idx] = x_dict[t]
        return z

    def decode(self, z, query_edge_index, query_edge_type):
        return self.decoder(z, query_edge_index, query_edge_type)
