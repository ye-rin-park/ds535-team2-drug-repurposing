"""R-GCN 골격을 빠르게 돌려보기 위한 작은 서브그래프 추출.

전체 PrimeKG(4M+ 엣지)는 CPU 환경에서 R-GCN 1 epoch도 느리므로,
약물/질병/유전자(gene-protein) 노드만 남긴 서브그래프로 파이프라인을
끝까지 동작시켜본 뒤 전체 그래프로 확장한다 (project md 6.6 참고).
"""

import pandas as pd

DEFAULT_KEEP_TYPES = {"drug", "disease", "gene/protein"}


def extract_subgraph(df, keep_types=DEFAULT_KEEP_TYPES):
    """양 끝 노드 타입이 모두 keep_types에 속하는 엣지만 남긴다."""
    mask = df["x_type"].astype(str).isin(keep_types) & df["y_type"].astype(str).isin(
        keep_types
    )
    return df.loc[mask].reset_index(drop=True)


def reindex_edges(df, index_cols=("x_index", "y_index")):
    """전역 node_index를 서브그래프 전용 0..N-1 연속 인덱스로 재매핑.

    반환: (재인덱싱된 df, old_to_new dict, new_to_old list)
    """
    all_old = pd.unique(pd.concat([df[c] for c in index_cols], ignore_index=True))
    all_old.sort()
    old2new = {int(old): i for i, old in enumerate(all_old)}

    out = df.copy()
    for c in index_cols:
        out[c] = out[c].map(old2new)

    new2old = [None] * len(old2new)
    for old, new in old2new.items():
        new2old[new] = old

    return out, old2new, new2old


def use_full_graph(df):
    """서브그래프로 필터링하지 않고 전체 그래프를 그대로 사용.

    PrimeKG의 x_index/y_index는 이미 0..N-1 전역 연속 인덱스이므로 재인덱싱이
    필요 없다. build_small_subgraph와 동일한 반환 형태(df, old2new, new2old)를
    맞춰서 train 스크립트가 두 경로를 동일하게 다룰 수 있게 한다."""
    num_nodes = int(max(df["x_index"].max(), df["y_index"].max())) + 1
    identity = list(range(num_nodes))
    old2new = {i: i for i in identity}
    return df, old2new, identity


def build_small_subgraph(df, keep_types=DEFAULT_KEEP_TYPES, sample_frac=None, seed=0):
    """서브그래프 추출 + 재인덱싱. sample_frac이 주어지면 추가로 엣지를 다운샘플링
    (아주 작은 디버그용 그래프가 필요할 때만 사용, 기본값은 전체 서브그래프)."""
    sub = extract_subgraph(df, keep_types=keep_types)
    if sample_frac is not None:
        sub = sub.sample(frac=sample_frac, random_state=seed).reset_index(drop=True)
    sub, old2new, new2old = reindex_edges(sub)
    return sub, old2new, new2old
