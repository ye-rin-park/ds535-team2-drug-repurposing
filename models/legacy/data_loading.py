"""PrimeKG kg.csv 로딩 유틸리티.

kg.csv 스키마 (Harvard Dataverse doi:10.7910/DVN/IXA7BM):
    relation, display_relation,
    x_index, x_id, x_type, x_name, x_source,
    y_index, y_id, y_type, y_name, y_source

x_index / y_index는 전체 KG에서 공유되는 전역 노드 인덱스 (nodes.csv의 node_index와 동일 공간).
"""

import pandas as pd
import torch

# drug-disease 관련 relation 이름 (PrimeKG 원문 기준)
INDICATION_RELATIONS = {"indication", "off-label use"}
CONTRAINDICATION_RELATIONS = {"contraindication"}


def load_primekg(csv_path):
    """kg.csv를 그대로 DataFrame으로 로드한다."""
    df = pd.read_csv(
        csv_path,
        dtype={
            "relation": "category",
            "display_relation": "category",
            "x_index": "int64",
            "x_type": "category",
            "y_index": "int64",
            "y_type": "category",
        },
    )
    return df


def build_node_table(df):
    """x_*/y_* 컬럼을 합쳐 node_index 기준 노드 메타데이터 테이블을 만든다."""
    x = df[["x_index", "x_id", "x_type", "x_name"]].rename(
        columns=lambda c: c.replace("x_", "")
    )
    y = df[["y_index", "y_id", "y_type", "y_name"]].rename(
        columns=lambda c: c.replace("y_", "")
    )
    nodes = (
        pd.concat([x, y], ignore_index=True)
        .drop_duplicates(subset="index")
        .sort_values("index")
        .reset_index(drop=True)
    )
    return nodes


def build_relation_vocab(df):
    """relation 문자열 -> 정수 id 매핑."""
    rels = sorted(df["relation"].astype(str).unique().tolist())
    return {r: i for i, r in enumerate(rels)}


def to_edge_tensors(df, rel2id, add_inverse=True):
    """df의 모든 엣지를 (edge_index, edge_type, num_relations) 텐서로 변환.

    add_inverse=True면 R-GCN message passing용으로 역방향 엣지를 추가하고
    역방향 relation id는 [num_rel, 2*num_rel) 범위를 사용한다.
    """
    num_rel = len(rel2id)
    src = torch.tensor(df["x_index"].values, dtype=torch.long)
    dst = torch.tensor(df["y_index"].values, dtype=torch.long)
    etype = torch.tensor(
        df["relation"].astype(str).map(rel2id).values, dtype=torch.long
    )

    if add_inverse:
        edge_index = torch.cat([torch.stack([src, dst]), torch.stack([dst, src])], dim=1)
        edge_type = torch.cat([etype, etype + num_rel])
        num_relations = num_rel * 2
    else:
        edge_index = torch.stack([src, dst])
        edge_type = etype
        num_relations = num_rel

    return edge_index, edge_type, num_relations


def extract_drug_disease_positive_edges(df):
    """indication/off-label use 엣지를 과거 positive drug-disease 쌍으로 추출.

    방향(drug->disease, disease->drug)이 섞여 있을 수 있으므로 x_type/y_type을 보고
    항상 (drug_index, disease_index) 순서로 정규화한다.
    """
    mask = df["relation"].astype(str).isin(INDICATION_RELATIONS)
    sub = df.loc[mask, ["relation", "x_index", "x_type", "y_index", "y_type"]].copy()

    is_drug_first = sub["x_type"].astype(str) == "drug"
    drug_idx = sub["x_index"].where(is_drug_first, sub["y_index"])
    disease_idx = sub["y_index"].where(is_drug_first, sub["x_index"])

    out = pd.DataFrame(
        {
            "drug_index": drug_idx.values,
            "disease_index": disease_idx.values,
            "relation": sub["relation"].values,
        }
    ).drop_duplicates(subset=["drug_index", "disease_index"])
    return out.reset_index(drop=True)


def node_ids_by_type(df, type_name):
    """df(글로벌 또는 재인덱싱된 서브그래프 둘 다 가능) 내에서 주어진 타입에
    속하는 노드 index들을 반환."""
    x_ids = df.loc[df["x_type"].astype(str) == type_name, "x_index"]
    y_ids = df.loc[df["y_type"].astype(str) == type_name, "y_index"]
    return pd.unique(pd.concat([x_ids, y_ids], ignore_index=True))


def extract_contraindication_edges(df):
    """contraindication 엣지 추출 (그래프에는 유지하되 negative/positive 라벨로 쓰지 않음)."""
    mask = df["relation"].astype(str).isin(CONTRAINDICATION_RELATIONS)
    sub = df.loc[mask, ["x_index", "x_type", "y_index", "y_type"]].copy()

    is_drug_first = sub["x_type"].astype(str) == "drug"
    drug_idx = sub["x_index"].where(is_drug_first, sub["y_index"])
    disease_idx = sub["y_index"].where(is_drug_first, sub["x_index"])

    out = pd.DataFrame({"drug_index": drug_idx.values, "disease_index": disease_idx.values})
    return out.drop_duplicates().reset_index(drop=True)
