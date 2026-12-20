# Bias-Aware Temporal Benchmarking for Drug Repurposing Recommendation

Source code, benchmark and reproduction steps for the DS535 Team 2 final report.

We build a temporal drug repurposing benchmark from PrimeKG and dated Open Targets clinical
trial evidence, and evaluate 13 recommenders against an explicit popularity baseline, under
four negative-sampling conditions, on warm and cold-start diseases.

**Everything needed to reproduce the published numbers is in this repository.** Benchmark
v1.2.1 (frozen 2026-11-13) ships under `artifacts/benchmark_v1/v1.2.1/`, so a clone plus
`pip install` is enough — no separate download is required for the results below.

---

## 1. Install

Python 3.10 or newer.

```bash
git clone https://github.com/ye-rin-park/ds535-team2-drug-repurposing.git
cd ds535-team2-drug-repurposing

python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-models.txt   # torch + scikit-learn, needed by section 2.2

# every training script reads the benchmark through this variable
export DS535_BENCH_DIR="$PWD/artifacts/benchmark_v1/v1.2.1"
```

`pytest -q` runs the fixture-based unit tests. They check the code, not the research results.

---

## 2. Reproduce a published result

Both recipes below were run end to end on a clean clone. Every number they print matches the
final report exactly. All generated files go to `outputs/`, which is git-ignored.

### 2.1 Popularity baseline — Table 2, `Popularity` row (no training, about 2 minutes)

```bash
# adapt the frozen package to the shared evaluator (once; reused by 2.2)
python -m evaluation prepare-benchmark \
  --benchmark-dir artifacts/benchmark_v1/v1.2.1 \
  --candidate-version C2_benchmark_v1.2.1 \
  --out-dir outputs/prepared --data-kind benchmark

# score every candidate by training degree
python -m evaluation baseline --method popularity \
  --train-pairs outputs/prepared/train_pairs.parquet \
  --candidates outputs/prepared/candidates.parquet \
  --candidate-version C2_benchmark_v1.2.1 \
  --out-dir outputs/popularity

# evaluate on the test split
python -m evaluation evaluate \
  --scores outputs/popularity/scores.parquet \
  --candidates outputs/prepared/candidates.parquet \
  --splits outputs/prepared/splits.parquet \
  --known-pairs outputs/prepared/known_pairs.parquet \
  --unknown-pairs outputs/prepared/unknown_pairs.parquet \
  --candidate-version C2_benchmark_v1.2.1 --data-version benchmark_v1.2.1 \
  --run-id popularity_v121_repro --model popularity --condition N0 --seed 0 \
  --split test --filter-mode known+unknown --data-kind benchmark \
  --out-dir outputs/eval_popularity
```

Read the result:

```bash
python -c "import json; m=json.load(open('outputs/eval_popularity/summary.json'))['macro']; \
print({k:(round(m[k]['recall@20'],4), round(m[k]['ndcg@20'],4), m[k]['n_diseases']) for k in ('all','warm','cold')})"
```

| Quantity | Reproduced | Final report |
| --- | --- | --- |
| Recall@20, all diseases | 0.1385 | 0.1385 (Table 2) |
| NDCG@20, all diseases | 0.0788 | 0.0788 (Table 2) |
| Recall@20, warm | 0.1180 | 0.1180 (Table 2) |
| Recall@20, cold | 0.3116 | 0.3116 (Table 2) |
| Diseases evaluated | 660 / 590 warm / 70 cold | 660 / 590 / 70 (Section 5) |

### 2.2 LightGCN — Table 2, `LightGCN` row (three seeds, about 5 minutes on CPU)

The report averages learned models over seeds 0, 1 and 2, each trained on the fixed N0
negative set in `runs/negatives_v121/`.

```bash
for s in 0 1 2; do
  python models/r3_train_lightgcn.py --epochs 100 --seed $s \
    --negatives_path runs/negatives_v121/seed$s/sampled_negatives_n0_n3.parquet \
    --strategy N0 --ckpt_dir outputs/ckpt --loss_log_dir outputs/losslog

  python models/export_scores.py --model lightgcn --seed $s --strategy N0 \
    --ckpt_dir outputs/ckpt --run_tag repro

  python -m evaluation evaluate-run \
    --benchmark-dir artifacts/benchmark_v1/v1.2.1 \
    --scores runs/lightgcn_N0_seed${s}repro/scores.parquet \
    --run-config runs/lightgcn_N0_seed${s}repro/config.yaml \
    --condition N0 --score-id-space index --filters known+unknown --splits test \
    --out-dir outputs/eval_lightgcn_seed$s
done

python - <<'PY'
import json
f = "outputs/eval_lightgcn_seed{}/known_unknown/test/summary.json"
m = [json.load(open(f.format(s)))["macro"] for s in (0, 1, 2)]
for k in ("all", "warm", "cold"):
    print(k, "recall@20", round(sum(x[k]["recall@20"] for x in m) / 3, 4),
             "ndcg@20",  round(sum(x[k]["ndcg@20"] for x in m) / 3, 4))
PY
```

| Quantity (mean of 3 seeds) | Reproduced | Final report |
| --- | --- | --- |
| Recall@20, all diseases | 0.1779 | 0.1779 (Table 2) |
| NDCG@20, all diseases | 0.0957 | 0.0957 (Table 2) |
| Recall@20, warm | 0.1908 | 0.1908 (Table 2) |
| Recall@20, cold | 0.0694 | 0.0694 (Table 2) |

Each training run also prints the selected checkpoint. These match the stored run records in
`runs/lightgcn_N0_seed{0,1,2}_v121/config.yaml`: epoch 100 at validation macro NDCG@20
0.0925, 0.0896 and 0.0878.

### 2.3 Label sensitivity and cold-start lists — Tables 11 and 12 (no training, under a minute)

Both tables are computed from the stored top-50 lists in
`artifacts/benchmark_v1/v1.2.1_diagnostics/topk_test/`.

```bash
python artifacts/benchmark_v1/v1.2.1_diagnostics/label_audit/table11_label_sensitivity.py
python artifacts/benchmark_v1/v1.2.1_diagnostics/cold_top20/table12_cold_top20_variation.py
```

| Quantity | Reproduced | Final report |
| --- | --- | --- |
| LightGCN − Popularity, 262 pairs removed, all | +0.0306 [+0.009, +0.053] | same (Table 11) |
| LightGCN − Popularity, 606 pairs removed, all | +0.0287 [+0.005, +0.053] | same (Table 11) |
| LightGCN − Popularity, 606 pairs removed, cold | −0.1950 [−0.298, −0.098] | same (Table 11) |
| Pairwise overlap of cold top-20 lists, Popularity / LightGCN | 0.97 / 0.06 | same (Table 12) |
| Distinct drugs in cold top-20 lists, R-GCN + KG contrast | 30–59 | same (Table 12) |

The audited pair lists and the review tables behind them are in
`artifacts/benchmark_v1/v1.2.1_diagnostics/label_audit/`.

---

## 3. Training the other models

Same pattern as 2.2, with a different script. The negative condition is chosen with
`--strategy {N0,N1,N2,N3}` and the matching seed file in `runs/negatives_v121/`.

| Model in the report | Script | Extra dependency |
| --- | --- | --- |
| BPR-MF | `models/r3_train_bprmf.py` | — |
| LightGCN | `models/r3_train_lightgcn.py` | — |
| TransE, DistMult, ComplEx, RotatE | `models/r3_train_kge.py --model <name> --epochs 30` | PyKEEN |
| R-GCN | `models/r3_train_rgcn.py` | PyTorch Geometric |
| HGT | `models/r3_train_hgt.py` | PyTorch Geometric |
| TxGNN-lite | `models/r3_train_txgnn.py` | PyTorch Geometric |
| DRDM-lite | `models/r3_train_drdm.py` | PyTorch Geometric |
| Popularity, DWPC-path | `models/r2_baselines.py`, `models/export_scores.py --model dwpc_path` | — |
| item-kNN | `models/export_scores.py --model item_knn` | PyTorch Geometric\* |

\* item-kNN is a gene-set similarity vote and needs no graph library of its own, but it reuses
`build_disease_similarity_topk` from `models/encoders/txgnn.py`, which imports the R-GCN encoder
and therefore `torch-geometric`.

`requirements-models.txt` covers Popularity, DWPC-path and the two bipartite models. The
graph models and item-kNN additionally need `pip install torch-geometric`, and the KGE models need
`pip install pykeen`; both are left out of the requirements files because their wheels depend
on the local CUDA/PyTorch build. Hyperparameters are the argparse defaults of each script; per-run
records, including the selected epoch, are in `runs/*/config.yaml`.

Other experiments in the report:

- random-split comparison (Section 5.2): `--split_mode random_matched` with
  `models/generate_random_matched_split.py`
- graph perturbation audits (Section 5.5): `models/r7_permuted_split.py`,
  `models/generate_permuted_audit_split.py`
- popularity reweighting (Section 5.6): `--popularity_reweight_alpha` on the R-GCN and HGT
  scripts
- paired bootstrap and report tables: `models/r4_bootstrap.py`, `models/r4_report.py`,
  `models/r5_report.py`

---

## 4. Benchmark v1.2.1

`artifacts/benchmark_v1/v1.2.1/` is the frozen package (2026-11-13), byte-identical to the
one used for the report.

```text
data/            11 parquet tables: pairs, drugs, diseases, graph_train, nodes, ...
load_benchmark.py        official loader; bm.verify() checks sha256 against manifest.csv
build_benchmark_v121.py  rebuilds the package from the raw sources
manifest.csv             per-table row counts and sha256
SHA256SUMS               checksums for every file in the package
stats.json               version string and summary counts
work/                    intermediate CT.gov pulls kept so the checksums stay complete
README.md                package-level notes
```

Verify the package at any time:

```bash
cd artifacts/benchmark_v1/v1.2.1 && sha256sum -c SHA256SUMS
```

Key counts: 25,272 training positives, 2,632 candidate drugs, 2,168,768 candidate pairs,
824 query diseases, 660 of them evaluated on the test split (70 cold).

### Rebuilding from raw sources (optional, slow)

Only needed to regenerate the benchmark rather than use the frozen copy.

```bash
export T2_DATA_DIR=/path/to/raw          # default: ../Data
./scripts/download_sources.sh            # PrimeKG from Harvard Dataverse (md5-checked),
                                         # Open Targets 26.09 from the EBI FTP mirror
python scripts/audit_raw.py              # source manifest and audit report
python artifacts/benchmark_v1/v1.2.1/build_benchmark_v121.py
```

The raw downloads are a few GB and are never committed. `artifacts/benchmark_v1/handoff_v1.2.1.md`
documents the labelling rules that distinguish v1.2.1 from v1.2.

---

## 5. What this repository does not reproduce

- **Stored model scores.** `runs/*/config.yaml` records every run, but the score exports are
  about 10 MB per run and are not committed; rerun `models/export_scores.py` to regenerate them.
- **Label audit pipeline (Appendix E).** The pair lists, review tables and the rescoring are in
  `artifacts/benchmark_v1/v1.2.1_diagnostics/label_audit/` (section 2.3). The scripts that built
  the lists (`audit_pipeline/`) need ClinicalTrials.gov, Open Targets and Drugs@FDA pulls that are
  not committed.

---

## 6. Repository layout

```text
artifacts/benchmark_v1/   benchmark packages, diagnostics, handoff notes
docs/                     protocol, evaluation rules, team planning
evaluation/               shared ranking evaluator and rule-based baselines (Chanhyeok)
models/                   training loops, encoders, score export, report tables (Seok Hwan)
sampling/                 N0-N3 negative sampling and weighting (Dongbeen)
analysis/                 popularity and ambiguity analysis (Dongbeen, Jihyeon)
scripts/                  raw-source download and audit (Ye Rin)
runs/                     per-run configs and the fixed negative sets
reports/                  run registry, result tables, status logs
tests/                    fixture-based code checks, not research results
```

Each folder has its own `README.md` with the owner and the input/output contract.

## 7. Team

| Member | Role | Main directory |
| --- | --- | --- |
| Ye Rin Park | Data and temporal benchmark | `scripts/`, `artifacts/benchmark_v1/` |
| Seok Hwan Yoon | Graph representation learning and baseline modelling | `models/` |
| Chanhyeok Park | Recommendation baselines and ranking evaluation | `evaluation/` |
| Dongbeen Kim | Exposure bias and robustness analysis | `sampling/`, `analysis/` |
| Jihyeon Ohk | Evaluation and biological/clinical validation | `docs/`, `reports/`, `analysis/` |

## 8. 팀 내부 문서

- 협업 규칙: [CONTRIBUTING.md](CONTRIBUTING.md)
- 팀 일정표: [docs/02_Team_Timeline_Checklist_2026-11-05_KO.md](docs/02_Team_Timeline_Checklist_2026-11-05_KO.md), [docs/team_timeline.md](docs/team_timeline.md)
- 데이터 점검 보고서: [docs/g0_audit_report.md](docs/g0_audit_report.md)
- Benchmark protocol: [docs/protocol_v1.md](docs/protocol_v1.md)
- 공통 평가 규칙 (11/01 확정): [docs/evaluation_protocol_20261101.md](docs/evaluation_protocol_20261101.md)
- 모델 담당 실행 안내: [evaluation/SEOKHWAN_QUICKSTART.md](evaluation/SEOKHWAN_QUICKSTART.md), [evaluation/EXTENDED_QUICKSTART.md](evaluation/EXTENDED_QUICKSTART.md)
- 벤치마크 인계: [artifacts/benchmark_v1/handoff_v1.2.1.md](artifacts/benchmark_v1/handoff_v1.2.1.md)
- 모델 구현 노트: [models/IMPLEMENTATION_NOTES.md](models/IMPLEMENTATION_NOTES.md)
