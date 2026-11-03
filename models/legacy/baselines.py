"""Popularity / Degree-product 규칙 기반 baseline (project md 6.1절).

학습이 필요 없는 모델-무관 기준선. drug-disease positive pair의
**train split 안에서의 등장 횟수(=popularity)**만으로 점수를 매긴다.
브리핑에서 측정한 "test 약물의 train 연결 수 중앙값 25"와 같은 정의를 쓴다.
"""


def compute_degree_from_pairs(pairs_df):
    """train positive pair DataFrame(drug_index, disease_index)에서
    각 drug_index/disease_index의 등장 횟수(=degree)를 계산."""
    drug_degree = pairs_df["drug_index"].value_counts().to_dict()
    disease_degree = pairs_df["disease_index"].value_counts().to_dict()
    return drug_degree, disease_degree


def make_popularity_scorer(drug_degree):
    """disease와 무관하게 약물의 train degree만으로 점수를 매긴다."""

    def score(drug_id, disease_id):
        return drug_degree.get(int(drug_id), 0)

    return score


def make_degree_product_scorer(drug_degree, disease_degree):
    """약물 degree x 질병 degree."""

    def score(drug_id, disease_id):
        return drug_degree.get(int(drug_id), 0) * disease_degree.get(int(disease_id), 0)

    return score
