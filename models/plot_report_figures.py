"""Progress report 결과 그림 — 윤석환 담당 [2]/[6] 주장 포인트별 시각화.

이미 산출된 CSV(reports/r5_ranking_*.csv, reports/results_summary/results_summary.csv)를
그대로 읽어 그림만 그린다 — 숫자를 다시 계산하지 않는다. 각 함수는
`progress_report_draft_seokhwan_1_2.md`의 어느 주장을 뒷받침하는지 docstring에 명시.

생성되는 그림 (기본 출력 경로: reports/results_summary/figures/):
  fig1_r3_model_comparison       [2]②/[6] R3′  — N0 조건에서 Popularity를 이기는 모델은 LightGCN뿐
  fig2_r4_split_contrast         [2]①/[6] R4   — 무작위 vs 시간 분할, R-GCN−Popularity 격차가 2.6배 부풀려짐
  fig3_r5_full_matrix            [6] R5        — 5개 모델 × N0~N3 Recall@20 전체 행렬
  fig4_r5_n1_n0_forest           [2]③/[6] R5   — popularity 통제 효과 크기(모델별)
  fig5_r5_other_contrasts        [6] R5        — N2−N0 / N3−N1 / N3−N2 / interaction
  fig6_stratify_rgcn_collapse    [2]③/서사 B   — R-GCN 붕괴가 cold-start 국한이 아님(warm/cold × popularity 히트맵)
  fig7_auroc_vs_ranking_reversal 서사 F        — AUROC 시절 "BPR-MF≈DistMult" 결론이 ranking 최종에서 뒤집힘

사용:
    python plot_report_figures.py
    python plot_report_figures.py --reports-dir ../reports --out-dir ../reports/results_summary/figures
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORTS_DIR = REPO_ROOT / "reports"
DEFAULT_OUT_DIR = DEFAULT_REPORTS_DIR / "results_summary" / "figures"

# 고정 팔레트(dataviz skill 기본값) — 모델/조건의 "정체성"은 차트마다 바뀌지 않는다.
MODEL_COLORS = {
    "popularity": "#2a78d6",       # slot1 blue
    "degree_product": "#eb6834",   # slot2 orange
    "lightgcn": "#1baf7a",         # slot3 aqua
    "transe": "#eda100",           # slot4 yellow
    "bprmf": "#e87ba4",            # slot5 magenta
    "distmult": "#008300",         # slot6 green
    "rgcn": "#6250d6",             # slot7 violet
}
MODEL_LABELS = {
    "popularity": "Popularity", "degree_product": "Degree-product", "lightgcn": "LightGCN",
    "transe": "TransE", "bprmf": "BPR-MF", "distmult": "DistMult", "rgcn": "R-GCN",
}
CONDITION_COLORS = {"N0": "#2a78d6", "N1": "#eb6834", "N2": "#1baf7a", "N3": "#eda100"}
POS_COLOR, NEG_COLOR, NEUTRAL_COLOR = "#2a78d6", "#e34948", "#9c9b97"
TEXT_PRIMARY, TEXT_SECONDARY, GRID_COLOR = "#0b0b0b", "#52514e", "#e5e4e0"
SEQUENTIAL_BLUE = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7",
                   "#3987e5", "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]
BIN_ORDER = ["cold", "q1", "q2", "q3", "q4"]

def _setup_font():
    """Arial 고정. Arial은 한글(Hangul) 글리프가 없으므로 라벨의 한글 부분은

    네모(tofu)로 깨질 수 있다 — 한글까지 정상 표시하려면 NanumGothic/Malgun
    Gothic/Noto Sans KR 등 CJK 폰트로 바꿔야 한다. 요청대로 Arial 고정.
    """
    import matplotlib.font_manager as fm

    available = {f.name for f in fm.fontManager.ttflist}
    if "Arial" not in available:
        print("[경고] Arial 폰트를 찾지 못함 — matplotlib 기본 폰트로 대체됨. "
              "Arial을 쓰려면 시스템에 설치 후 "
              "matplotlib.font_manager._load_fontmanager(try_read_cache=False)로 캐시 재생성 필요.")
    plt.rcParams["font.family"] = "Arial"
    plt.rcParams["axes.unicode_minus"] = False


_setup_font()
plt.rcParams.update({
    "font.size": 10.5, "axes.edgecolor": TEXT_SECONDARY, "text.color": TEXT_PRIMARY,
    "axes.labelcolor": TEXT_PRIMARY, "xtick.color": TEXT_SECONDARY, "ytick.color": TEXT_SECONDARY,
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    # SVG 글자를 <text> 요소로 유지(기본값 "path"는 글자를 외곽선 path로 바꿔
    # 브라우저/Illustrator에서 텍스트 선택·검색·편집이 불가능해진다).
    "svg.fonttype": "none",
})


def _sequential_cmap():
    return LinearSegmentedColormap.from_list("seq_blue", SEQUENTIAL_BLUE)


def _clean_axes(ax, grid_axis=None):
    # grid_axis는 더 이상 쓰지 않음(내부 격자선 전부 제거, 축만 유지) — 호출부 호환을 위해 인자는 남겨둠.
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(False)


def _savefig(fig, out_dir, name):
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "png"):
        fig.savefig(out_dir / f"{name}.{ext}", dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {name}.svg / .png")


def load_inputs(reports_dir: Path):
    metrics = pd.read_csv(reports_dir / "r5_ranking_metrics.csv")
    contrasts = pd.read_csv(reports_dir / "r5_ranking_paired_contrasts.csv")
    strata = pd.read_csv(reports_dir / "r5_ranking_strata.csv")
    results_summary = pd.read_csv(reports_dir / "results_summary" / "results_summary.csv")
    return metrics, contrasts, strata, results_summary


# --------------------------------------------------------------------------------------
# fig1 — [2]② / [6] R3′: N0 조건에서 Popularity를 이기는 모델은 LightGCN뿐
# --------------------------------------------------------------------------------------
def plot_r3_model_comparison(metrics: pd.DataFrame, out_dir: Path):
    sub = metrics[(metrics.condition == "N0") & (metrics.cohort == "all")
                  & (metrics.metric.isin(["recall@20", "ndcg@20"]))]
    recall = sub[sub.metric == "recall@20"].set_index("model")
    order = recall["mean"].sort_values(ascending=False).index.tolist()

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), sharey=True)
    for ax, metric, title in zip(axes, ["recall@20", "ndcg@20"], ["Recall@20", "NDCG@20"]):
        d = sub[sub.metric == metric].set_index("model").loc[order]
        y = np.arange(len(order))
        colors = [MODEL_COLORS[m] for m in order]
        ax.barh(y, d["mean"], xerr=[d["mean"] - d.ci_low, d.ci_high - d["mean"]],
                color=colors, height=0.62, capsize=3, error_kw={"linewidth": 1, "ecolor": TEXT_SECONDARY})
        ax.axvline(d.loc["popularity", "mean"], color=NEUTRAL_COLOR, linestyle="--", linewidth=1.2, zorder=0)
        ax.set_yticks(y)
        ax.set_yticklabels([MODEL_LABELS[m] for m in order])
        ax.invert_yaxis()
        ax.set_title(title, fontsize=11)
        _clean_axes(ax, grid_axis="x")
    axes[0].annotate("Popularity baseline", xy=(recall.loc["popularity", "mean"], len(order) - 0.4),
                      xytext=(6, -14), textcoords="offset points", fontsize=8.5, color=TEXT_SECONDARY)
    fig.suptitle("Even at N0 (most favorable condition), only LightGCN beats the Popularity baseline",
                 fontsize=12, y=1.03)
    _savefig(fig, out_dir, "fig1_r3_model_comparison")


# --------------------------------------------------------------------------------------
# fig2 — [2]① / [6] R4: 무작위 vs 시간 분할, R-GCN−Popularity 격차 (AUROC, 아직 ranking 미확장)
# --------------------------------------------------------------------------------------
def plot_r4_split_contrast(results_summary: pd.DataFrame, out_dir: Path):
    sub = results_summary[results_summary.stage == "R4_split_contrast"].set_index("split_mode")
    order = ["random_matched", "temporal"]
    labels = {"random_matched": "Random split\n(condition-matched)", "temporal": "Temporal split"}

    fig, ax = plt.subplots(figsize=(5, 4.5))
    x = np.arange(len(order))
    vals = sub.loc[order, "value"]
    err_low = vals - sub.loc[order, "ci_low"]
    err_high = sub.loc[order, "ci_high"] - vals
    bars = ax.bar(x, vals, yerr=[err_low, err_high], color=MODEL_COLORS["rgcn"], width=0.5,
                  capsize=4, error_kw={"linewidth": 1.2, "ecolor": TEXT_SECONDARY})
    # 빗금(hatch)은 <pattern> fill로 렌더링되어 Figma SVG import에서 사라지므로,
    # 대신 옅은 채움 + 실선 테두리로 구분한다.
    bars[0].set_alpha(0.55)
    bars[0].set_edgecolor(MODEL_COLORS["rgcn"])
    bars[0].set_linewidth(1.8)
    for xi, v in zip(x, vals):
        ax.annotate(f"+{v:.4f}", (xi, v), xytext=(0, 6), textcoords="offset points",
                    ha="center", fontsize=10, color=TEXT_PRIMARY)
    ax.set_xticks(x)
    ax.set_xticklabels([labels[o] for o in order])
    ax.set_ylabel("R-GCN − Popularity (AUROC, paired bootstrap 95% CI)")
    ax.set_ylim(0, max(sub.loc[order, "ci_high"]) * 1.25)
    ax.set_title("Standard (random) evaluation inflates the model's true gain 2.6x", fontsize=11)
    _clean_axes(ax, grid_axis="y")
    _savefig(fig, out_dir, "fig2_r4_split_contrast")


# --------------------------------------------------------------------------------------
# fig3 — [6] R5: 5개 모델 × N0~N3 Recall@20 전체 행렬 (+baseline 참조선)
# --------------------------------------------------------------------------------------
def plot_r5_full_matrix(metrics: pd.DataFrame, out_dir: Path, metric: str = "recall@20"):
    models = ["rgcn", "distmult", "bprmf", "transe", "lightgcn"]
    conditions = ["N0", "N1", "N2", "N3"]
    sub = metrics[(metrics.cohort == "all") & (metrics.metric == metric)
                  & metrics.condition.isin(conditions) & metrics.model.isin(models)]
    n0 = sub[sub.condition == "N0"].set_index("model")["mean"]
    order = n0.sort_values(ascending=False).index.tolist()

    fig, ax = plt.subplots(figsize=(10, 5.5))
    x = np.arange(len(order))
    width = 0.19
    for i, cond in enumerate(conditions):
        d = sub[sub.condition == cond].set_index("model").loc[order]
        offset = (i - 1.5) * width
        ax.bar(x + offset, d["mean"], width,
               yerr=[d["mean"] - d.ci_low, d.ci_high - d["mean"]],
               color=CONDITION_COLORS[cond], label=cond, capsize=2,
               error_kw={"linewidth": 0.8, "ecolor": TEXT_SECONDARY})

    pop_val = metrics[(metrics.model == "popularity") & (metrics.condition == "N0")
                       & (metrics.cohort == "all") & (metrics.metric == metric)]["mean"].item()
    dp_val = metrics[(metrics.model == "degree_product") & (metrics.condition == "N0")
                      & (metrics.cohort == "all") & (metrics.metric == metric)]["mean"].item()
    ax.axhline(pop_val, color=MODEL_COLORS["popularity"], linestyle="--", linewidth=1.3,
               label="Popularity baseline (N0)")
    ax.axhline(dp_val, color=MODEL_COLORS["degree_product"], linestyle=":", linewidth=1.3,
               label="Degree-product baseline (N0)")

    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_LABELS[m] for m in order])
    ax.set_ylabel(metric.replace("@", "@").upper())
    ax.set_title("R-GCN/DistMult collapse below baseline under popularity control (N1/N3); LightGCN improves",
                 fontsize=11)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False, fontsize=9)
    _clean_axes(ax, grid_axis="y")
    _savefig(fig, out_dir, "fig3_r5_full_matrix")


# --------------------------------------------------------------------------------------
# fig4 — [2]③ / [6] R5: popularity 통제 효과 크기(N1−N0) forest plot
# --------------------------------------------------------------------------------------
def _contrast_subset(contrasts: pd.DataFrame, label: str, metric: str = "recall@20") -> pd.DataFrame:
    sub = contrasts[(contrasts.metric == metric) & (contrasts.cohort == "all")].copy()
    sub = sub[sub.contrast.str.endswith(f"/{label}")]
    sub["model"] = sub.contrast.str.split("/").str[0]
    return sub.sort_values("difference", ascending=False)


def plot_r5_n1_n0_forest(contrasts: pd.DataFrame, out_dir: Path):
    sub = _contrast_subset(contrasts, "N1-N0")
    fig, ax = plt.subplots(figsize=(7, 4))
    y = np.arange(len(sub))
    for yi, row in zip(y, sub.itertuples()):
        color = POS_COLOR if row.interpretation == "positive" else (
            NEG_COLOR if row.interpretation == "negative" else NEUTRAL_COLOR)
        ax.plot([row.ci_low, row.ci_high], [yi, yi], color=color, linewidth=2, solid_capstyle="round")
        ax.plot(row.difference, yi, "o", color=color, markersize=8, zorder=3)
        ax.annotate(f"{row.difference:+.4f}", (row.ci_high, yi), xytext=(8, 0),
                    textcoords="offset points", va="center", fontsize=9, color=TEXT_PRIMARY)
    ax.axvline(0, color=TEXT_SECONDARY, linewidth=1)
    ax.set_yticks(y)
    ax.set_yticklabels([MODEL_LABELS[m] for m in sub.model])
    ax.invert_yaxis()
    ax.set_xlabel("Recall@20 difference (N1 − N0, paired bootstrap 95% CI)")
    ax.set_title("Switching negatives to popularity-matched affects each model completely differently",
                 fontsize=11)
    _clean_axes(ax, grid_axis="x")
    fig.subplots_adjust(right=0.82)
    _savefig(fig, out_dir, "fig4_r5_n1_n0_forest")


# --------------------------------------------------------------------------------------
# fig5 — [6] R5: N2−N0 / N3−N1 / N3−N2 / interaction 소형 다중 그림
# --------------------------------------------------------------------------------------
def plot_r5_other_contrasts(contrasts: pd.DataFrame, out_dir: Path):
    labels = ["N2-N0", "N3-N1", "N3-N2", "interaction_N3-N2-N1+N0"]
    titles = ["N2 − N0\n(ambiguity control only)", "N3 − N1\n(+ ambiguity control)",
              "N3 − N2\n(+ popularity control, from N2)", "Interaction\n(are the two factors additive?)"]
    subs = [_contrast_subset(contrasts, lab) for lab in labels]
    xmax = max(abs(s.ci_low.min()) for s in subs + [None] if s is not None) if subs else 0.1
    xmax = max(max(abs(s.ci_low.min()), abs(s.ci_high.max())) for s in subs) * 1.15

    fig, axes = plt.subplots(2, 2, figsize=(9.5, 7.2), sharex=True,
                              gridspec_kw={"hspace": 0.5, "wspace": 0.35})
    for ax, sub, title in zip(axes.flat, subs, titles):
        sub = sub.sort_values("difference", ascending=False)
        y = np.arange(len(sub))
        for yi, row in zip(y, sub.itertuples()):
            color = POS_COLOR if row.interpretation == "positive" else (
                NEG_COLOR if row.interpretation == "negative" else NEUTRAL_COLOR)
            ax.plot([row.ci_low, row.ci_high], [yi, yi], color=color, linewidth=2, solid_capstyle="round")
            ax.plot(row.difference, yi, "o", color=color, markersize=7, zorder=3)
        ax.axvline(0, color=TEXT_SECONDARY, linewidth=1)
        ax.set_yticks(y)
        ax.set_yticklabels([MODEL_LABELS[m] for m in sub.model], fontsize=9)
        ax.invert_yaxis()
        ax.set_xlim(-xmax, xmax)
        ax.set_title(title, fontsize=9.5)
        _clean_axes(ax, grid_axis="x")
    fig.suptitle("The ambiguity axis (N2) has mostly negligible effect; the popularity effect (N1−N0) "
                 "reproduces under N3−N2", fontsize=11, y=1.03)
    _savefig(fig, out_dir, "fig5_r5_other_contrasts")


# --------------------------------------------------------------------------------------
# fig6 — [2]③ / 서사 B: R-GCN 붕괴가 cold-start 국한이 아님 (warm/cold × popularity 히트맵)
# --------------------------------------------------------------------------------------
def plot_stratify_collapse(strata: pd.DataFrame, out_dir: Path, model: str = "rgcn",
                            metric: str = "recall@20"):
    def grid_for(run_id):
        d = strata[(strata.run_id == run_id) & (strata.metric == metric) & (strata.genetic_evidence == "all")]
        return d.pivot(index="disease_bin", columns="drug_bin", values="mean").reindex(
            index=BIN_ORDER, columns=BIN_ORDER)

    g0, g1 = grid_for(f"{model}_N0_seed0"), grid_for(f"{model}_N1_seed0")
    vmax = np.nanmax([g0.to_numpy(dtype=float), g1.to_numpy(dtype=float)])
    cmap = _sequential_cmap()
    cmap.set_bad(color="#efeeea")

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.3), gridspec_kw={"wspace": 0.4})
    for ax, g, title in zip(axes, [g0, g1], ["N0 (random negatives)", "N1 (popularity-controlled)"]):
        arr = np.ma.masked_invalid(g.to_numpy(dtype=float))
        im = ax.imshow(arr, cmap=cmap, vmin=0, vmax=vmax, aspect="equal")
        for i in range(arr.shape[0]):
            for j in range(arr.shape[1]):
                if np.ma.is_masked(arr[i, j]):
                    ax.text(j, i, "n/a", ha="center", va="center", fontsize=8, color=TEXT_SECONDARY)
                else:
                    txt_color = "white" if arr[i, j] > vmax * 0.55 else TEXT_PRIMARY
                    ax.text(j, i, f"{arr[i, j]:.3f}", ha="center", va="center", fontsize=8.5, color=txt_color)
        ax.set_xticks(range(len(BIN_ORDER)))
        ax.set_xticklabels(BIN_ORDER)
        ax.set_yticks(range(len(BIN_ORDER)))
        ax.set_yticklabels(BIN_ORDER)
        ax.set_xlabel("drug popularity bin")
        ax.set_ylabel("disease popularity bin")
        ax.set_title(f"{MODEL_LABELS[model]} — {title}", fontsize=10.5)
    fig.colorbar(im, ax=axes, shrink=0.85, label=metric, pad=0.02)
    fig.suptitle("R-GCN's collapse is not limited to cold-start — it is uniform across all popularity bins",
                 fontsize=12, y=1.04)
    _savefig(fig, out_dir, "fig6_stratify_rgcn_collapse")


# --------------------------------------------------------------------------------------
# fig7 — 서사 F: AUROC 시절 "BPR-MF ≈ DistMult" 결론이 ranking 최종에서 뒤집힘
# --------------------------------------------------------------------------------------
def plot_auroc_vs_ranking_reversal(results_summary: pd.DataFrame, contrasts: pd.DataFrame, out_dir: Path):
    auroc = results_summary[results_summary.stage == "R5_auroc_N0N3"]
    models = ["lightgcn", "transe", "bprmf", "distmult", "rgcn"]

    def auroc_diff(model):
        n0 = auroc[(auroc.model == model) & (auroc.condition == "N0")]["value"]
        n1 = auroc[(auroc.model == model) & (auroc.condition == "N1")]["value"]
        if n0.empty or n1.empty:
            return np.nan
        return n1.item() - n0.item()

    auroc_vals = {m: auroc_diff(m) for m in models}
    rank = _contrast_subset(contrasts, "N1-N0").set_index("model")

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), gridspec_kw={"wspace": 0.45})
    ax = axes[0]
    order = [m for m in models if not np.isnan(auroc_vals[m])]
    x = np.arange(len(order))
    ax.bar(x, [auroc_vals[m] for m in order], color=[MODEL_COLORS[m] for m in order], width=0.55)
    ax.axhline(0, color=TEXT_SECONDARY, linewidth=1)
    ax.set_xticks(x)
    ax.set_xticklabels([MODEL_LABELS[m] for m in order], rotation=20, ha="right")
    ax.set_ylabel("AUROC difference (N1 − N0)")
    ax.set_title("In the AUROC era: BPR-MF looked ≈ DistMult\n(point estimate only, not a bootstrap CI — "
                 "for reference)", fontsize=9.8)
    _clean_axes(ax, grid_axis="y")

    ax = axes[1]
    order2 = rank.index.tolist()
    x2 = np.arange(len(order2))
    vals = rank.loc[order2, "difference"]
    err = [vals - rank.loc[order2, "ci_low"], rank.loc[order2, "ci_high"] - vals]
    ax.bar(x2, vals, yerr=err, color=[MODEL_COLORS[m] for m in order2], width=0.55, capsize=3,
           error_kw={"linewidth": 1, "ecolor": TEXT_SECONDARY})
    ax.axhline(0, color=TEXT_SECONDARY, linewidth=1)
    ax.set_xticks(x2)
    ax.set_xticklabels([MODEL_LABELS[m] for m in order2], rotation=20, ha="right")
    ax.set_ylabel("Recall@20 difference (N1 − N0, 95% CI)")
    ax.set_title("Final ranking metric: BPR-MF and DistMult are clearly different", fontsize=9.8)
    _clean_axes(ax, grid_axis="y")

    fig.suptitle("Same models, different metric — the conclusion flips with the metric switch",
                 fontsize=12, y=1.04)
    _savefig(fig, out_dir, "fig7_auroc_vs_ranking_reversal")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports-dir", type=Path, default=DEFAULT_REPORTS_DIR)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()

    metrics, contrasts, strata, results_summary = load_inputs(args.reports_dir)

    print("Generating progress-report figures...")
    plot_r3_model_comparison(metrics, args.out_dir)
    plot_r4_split_contrast(results_summary, args.out_dir)
    plot_r5_full_matrix(metrics, args.out_dir)
    plot_r5_n1_n0_forest(contrasts, args.out_dir)
    plot_r5_other_contrasts(contrasts, args.out_dir)
    plot_stratify_collapse(strata, args.out_dir)
    plot_auroc_vs_ranking_reversal(results_summary, contrasts, args.out_dir)
    print(f"Done. Figures in {args.out_dir}")


if __name__ == "__main__":
    main()
