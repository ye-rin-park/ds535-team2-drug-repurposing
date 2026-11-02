"""저장된 R-GCN 체크포인트가 실제로 재사용 가능한지 확인하는 스크립트.

kg.csv를 다시 읽거나 모델을 재학습하지 않고, 체크포인트에 저장된
node_embeddings + decoder 가중치만으로 임의의 disease에 대한 drug 후보
점수를 매긴다. 이게 돌아가면 train_rgcn_skeleton.py가 만든 .pt 파일이
팀 다른 파이프라인(찬혁 님 Top-K 평가 등)에서도 그대로 재사용 가능하다는
뜻이다.
"""

import argparse

import torch

from models.rgcn import DistMultDecoder


def load_checkpoint(ckpt_path):
    return torch.load(ckpt_path, map_location="cpu")


def score_drugs_for_disease(ckpt, disease_id, top_k=10):
    z = ckpt["node_embeddings"]
    drug_ids = torch.tensor(ckpt["drug_ids"], dtype=torch.long)
    target_rel_id = ckpt["target_rel_id"]

    decoder = DistMultDecoder(
        num_relations=ckpt["config"]["num_relations"],
        hidden_channels=ckpt["config"]["hidden_channels"],
    )
    decoder_state = {
        k[len("decoder."):]: v
        for k, v in ckpt["model_state_dict"].items()
        if k.startswith("decoder.")
    }
    decoder.load_state_dict(decoder_state)
    decoder.eval()

    query_edge_index = torch.stack([drug_ids, torch.full_like(drug_ids, disease_id)])
    query_edge_type = torch.full((drug_ids.size(0),), target_rel_id, dtype=torch.long)

    with torch.no_grad():
        scores = decoder(z, query_edge_index, query_edge_type).sigmoid()

    top = torch.topk(scores, k=min(top_k, scores.size(0)))
    return list(zip(drug_ids[top.indices].tolist(), top.values.tolist()))


def main(args):
    ckpt = load_checkpoint(args.ckpt_path)
    cfg = ckpt["config"]
    print(f"loaded checkpoint: scope={cfg['scope']}, seed={cfg['seed']}")
    print(f"  stored val AUROC={ckpt['val_auc']:.4f}, test AUROC={ckpt['test_auc']:.4f}")

    disease_id = args.disease_id
    if disease_id is None:
        disease_id = int(ckpt["split"]["test"][0][1])
        print(f"  (disease_id 미지정 -> test set 첫 positive pair에서 선택: {disease_id})")

    results = score_drugs_for_disease(ckpt, disease_id, top_k=args.top_k)
    print(f"disease {disease_id} top-{args.top_k} drug 후보 (재학습 없이 체크포인트만 사용):")
    for drug_id, score in results:
        print(f"  drug {drug_id}: score={score:.4f}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--ckpt_path", type=str, required=True)
    p.add_argument("--disease_id", type=int, default=None)
    p.add_argument("--top_k", type=int, default=10)
    return p.parse_args()


if __name__ == "__main__":
    main(parse_args())
