"""R7b (동빈 님 제안, 2026-11-30): 배경 KG 중 "질병에 직접 붙는" relation만
degree-preserving하게 섞는다. drug-disease train positive(R7)나 메시지 패싱
자체(R8)는 건드리지 않는다 — "질병 임베딩이 받는 이웃이 실제 생물학적으로
의미 있는 상대인지, 아니면 그냥 degree만 맞으면 되는지"를 분리해서 본다.

대상 relation(모두 질병 노드에 1-hop 인접, R-GCN/HGT가 2-layer라 이 범위가
cold 질병 임베딩에 실제 영향을 주는 전부에 가깝다):
  disease_protein, disease_phenotype_positive, disease_phenotype_negative,
  disease_disease, exposure_disease
전체 KG(27개 relation, 800만 edge)를 한 번에 섞으면 성능 변화가 어떤 relation
때문인지 해석할 수 없다는 지적(동빈 님) — 좁게 먼저 보고, 유지되면 범위를 넓힌다.

graph_train의 모든 relation은 양방향 행(각 진짜 edge가 (a,b,rel)과 (b,a,rel)
두 행으로 저장됨, 확인됨: 대상 5개 relation 전부 fully symmetric)으로 저장돼
있다. bipartite relation(disease_protein 등)은 disease_index가 x_index인
canonical 절반만 추출해 R7과 동일한 bipartite double-edge-swap을 적용한다.
disease_disease는 양쪽 다 질병이라 same-type(undirected) 변형을 쓴다.
섞은 뒤 두 방향 행을 복원해 원래 graph_train과 같은 형태로 저장한다.
"""

import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from official_data import DATA_VERSION, bm
from generate_permuted_audit_split import _degree_preserving_swap, SWAPS_PER_EDGE

TEAMREPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_ROOT = os.path.join(TEAMREPO, "runs", f"permuted_kg_disease_adj_{DATA_VERSION}")

BIPARTITE_RELATIONS = [
    "disease_protein", "disease_phenotype_positive", "disease_phenotype_negative", "exposure_disease",
]
SAMETYPE_RELATIONS = ["disease_disease"]


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sametype_degree_preserving_swap(u, v, seed, swaps_per_edge=SWAPS_PER_EDGE):
    """undirected simple graph용 degree-preserving double edge swap.
    (u[i], v[i])가 i번째 무방향 edge(u[i] != v[i], 자기자신 edge 없음이 전제).
    표준 Milo et al. 알고리즘: edge (a,b),(c,d) -> (a,d),(c,b)로 교환하되
    self-loop(a==d or c==b)나 기존에 있던 edge와 중복되면 버린다."""
    rng = np.random.default_rng(seed)
    n = len(u)
    edges = np.stack([u, v], axis=1)

    def canon(a, b):
        return (int(a), int(b)) if a < b else (int(b), int(a))

    edge_set = {canon(a, b) for a, b in edges}
    assert len(edge_set) == n, "중복 무방향 edge 있음 — 가정 위반"
    assert (edges[:, 0] != edges[:, 1]).all(), "self-loop edge 있음 — 가정 위반"

    n_attempts = swaps_per_edge * n
    n_success = 0
    for _ in range(n_attempts):
        i, j = rng.choice(n, size=2, replace=False)
        a, b = edges[i]
        c, d = edges[j]
        if len({int(a), int(b), int(c), int(d)}) < 4:
            continue  # 꼭짓점 겹치면 self-loop 위험 — 건너뜀(표준 관행)
        new1, new2 = canon(a, d), canon(c, b)
        if new1 == new2 or new1 in edge_set or new2 in edge_set:
            continue
        old1, old2 = canon(a, b), canon(c, d)
        edge_set.discard(old1); edge_set.discard(old2)
        edge_set.add(new1); edge_set.add(new2)
        edges[i] = [a, d]
        edges[j] = [c, b]
        n_success += 1
    return edges[:, 0], edges[:, 1], n_success, n_attempts


def generate(split_seed):
    g = bm.graph("primary")
    nodes = bm.load("nodes")
    disease_ids = set(nodes.loc[nodes.node_type == "disease", "node_index"])

    permuted_parts = []
    manifest_relations = {}
    other = g[~g.relation.isin(BIPARTITE_RELATIONS + SAMETYPE_RELATIONS)]

    for rel in BIPARTITE_RELATIONS:
        sub = g[g.relation == rel]
        canon = sub[sub.x_index.isin(disease_ids)]
        assert len(canon) * 2 == len(sub), f"{rel}: bipartite 절반 분리 실패"
        diseases = canon.x_index.to_numpy()
        partners = canon.y_index.to_numpy()
        n = len(canon)
        orig_disease_degree = pd.Series(diseases).value_counts().sort_index()
        orig_partner_degree = pd.Series(partners).value_counts().sort_index()

        new_d, new_p, n_success, n_attempts = _degree_preserving_swap(diseases, partners, seed=split_seed)
        new_disease_degree = pd.Series(new_d).value_counts().sort_index()
        new_partner_degree = pd.Series(new_p).value_counts().sort_index()
        assert orig_disease_degree.equals(new_disease_degree), f"{rel}: 질병 degree 안 보존"
        assert orig_partner_degree.equals(new_partner_degree), f"{rel}: 상대 degree 안 보존"
        new_pairs = set(zip(new_d.tolist(), new_p.tolist()))
        assert len(new_pairs) == n, f"{rel}: swap 후 중복 발생"
        orig_pairs = set(zip(diseases.tolist(), partners.tolist()))
        n_unchanged = len(orig_pairs & new_pairs)

        fwd = pd.DataFrame({"x_index": new_d, "y_index": new_p, "relation": rel,
                            "display_relation": sub["display_relation"].iloc[0]})
        rev = pd.DataFrame({"x_index": new_p, "y_index": new_d, "relation": rel,
                            "display_relation": sub["display_relation"].iloc[0]})
        permuted_parts.append(pd.concat([fwd, rev], ignore_index=True))
        manifest_relations[rel] = {"type": "bipartite", "n_edges": n, "n_swap_success": n_success,
                                    "n_swap_attempts": n_attempts, "n_unchanged": n_unchanged}

    for rel in SAMETYPE_RELATIONS:
        sub = g[g.relation == rel]
        canon = sub[sub.x_index < sub.y_index]
        assert len(canon) * 2 == len(sub), f"{rel}: same-type 절반 분리 실패"
        u = canon.x_index.to_numpy()
        v = canon.y_index.to_numpy()
        n = len(canon)
        orig_degree = pd.Series(np.concatenate([u, v])).value_counts().sort_index()

        new_u, new_v, n_success, n_attempts = _sametype_degree_preserving_swap(u, v, seed=split_seed)
        new_degree = pd.Series(np.concatenate([new_u, new_v])).value_counts().sort_index()
        assert orig_degree.equals(new_degree), f"{rel}: degree 안 보존"
        new_pairs = {(int(a), int(b)) if a < b else (int(b), int(a)) for a, b in zip(new_u, new_v)}
        assert len(new_pairs) == n, f"{rel}: swap 후 중복 발생"
        orig_pairs = {(int(a), int(b)) if a < b else (int(b), int(a)) for a, b in zip(u, v)}
        n_unchanged = len(orig_pairs & new_pairs)

        fwd = pd.DataFrame({"x_index": new_u, "y_index": new_v, "relation": rel,
                            "display_relation": sub["display_relation"].iloc[0]})
        rev = pd.DataFrame({"x_index": new_v, "y_index": new_u, "relation": rel,
                            "display_relation": sub["display_relation"].iloc[0]})
        permuted_parts.append(pd.concat([fwd, rev], ignore_index=True))
        manifest_relations[rel] = {"type": "same_type", "n_edges": n, "n_swap_success": n_success,
                                    "n_swap_attempts": n_attempts, "n_unchanged": n_unchanged}

    new_g = pd.concat([other] + permuted_parts, ignore_index=True)
    assert len(new_g) == len(g), "전체 edge 수가 바뀜 — 버그"
    for rel in BIPARTITE_RELATIONS + SAMETYPE_RELATIONS:
        assert (new_g.relation == rel).sum() == (g.relation == rel).sum(), f"{rel}: edge 수 불일치"

    out_dir = os.path.join(OUT_ROOT, f"split_seed{split_seed}")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "graph_permuted.parquet")
    new_g.to_parquet(out_path, index=False)

    manifest = {
        "data_version": DATA_VERSION,
        "split_seed": split_seed,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "disease-adjacent relations only (R7b, 동빈 님 제안 2026-11-30)",
        "relations": manifest_relations,
        "swaps_per_edge_target": SWAPS_PER_EDGE,
        "n_total_graph_edges": len(new_g),
        "files": {"graph_permuted.parquet": {"sha256": _sha256(out_path), "rows": len(new_g)}},
    }
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    print(f"split_seed={split_seed} -> {out_dir}")
    for rel, info in manifest_relations.items():
        print(f"  {rel}: n={info['n_edges']} swaps={info['n_swap_success']}/{info['n_swap_attempts']} "
              f"unchanged={info['n_unchanged']} ({100*info['n_unchanged']/info['n_edges']:.1f}%)")
    return out_dir


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split_seed", type=int, nargs="+", required=True)
    args = p.parse_args()
    for s in args.split_seed:
        generate(s)
