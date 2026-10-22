# DS535 Team 2 — Ambiguous-Negative Drug Repurposing Benchmark

질병별 약물 Top-K 추천에서 **ambiguous negative**의 정의·학습 처리 효과를, 시간 기반(temporal) 벤치마크 위에서 통제 비교한다.
Temporal leakage와 popularity bias는 해석을 위한 통제 축이다.

- 팀 일정·게이트: [docs/02_Team_Timeline_Checklist_2026-11-05_KO.md](docs/02_Team_Timeline_Checklist_2026-11-05_KO.md)
- 데이터/벤치마크 실행 지시서 (Ye Rin): [docs/01_Ye_Rin_Claude_Code_Execution_Brief_KO.md](docs/01_Ye_Rin_Claude_Code_Execution_Brief_KO.md)
- Ye Rin 일자별 계획: [docs/ye_rin_day_plan.md](docs/ye_rin_day_plan.md)
- 협업 규칙: [CONTRIBUTING.md](CONTRIBUTING.md)

## 역할

| 팀원 | 역할 | 주 디렉터리 |
| --- | --- | --- |
| Ye Rin Park | Data & Temporal Benchmark Lead | `scripts/`, `artifacts/benchmark_v1/` |
| Seok Hwan Yoon | Graph Representation Learning & Baseline Modeling | `models/` (예정) |
| Chanhyeok Park | Recommendation Baselines & Ranking Evaluation | `eval/` (예정) |
| Dongbeen Kim | Exposure-Bias & Robustness Analysis | `sampling/`, `analysis/` (예정) |
| Jihyeon Ohk | Evaluation & Biological/Clinical Validation | `docs/`, `reports/` |

## 구조

```text
docs/                  계획·프로토콜·지시서
scripts/               데이터 감사·변환 스크립트
artifacts/benchmark_v1/ 벤치마크 패키지 (작은 텍스트만 git; parquet 등은 checksum + handoff.md로 공유)
reports/               run_registry, 예비 결과, blocker_log, 일일 상태(status/)
tests/                 fixture 기반 코드 검증 (연구 결과 아님)
```

## 시작하기

```bash
pip install -r requirements.txt      # 또는 conda/uv 환경에서 동일하게
export T2_DATA_DIR=/path/to/Data     # 원본 데이터 폴더 (기본값: 저장소의 상위 폴더/Data)
pytest -q
python scripts/audit_raw.py          # -> artifacts/benchmark_v1/manifest.csv, data_audit.md
```

원본 데이터(`kg.csv`, `biomed_core_*.zip`, `opentargets_association_26.09_part_*.zip`)는 저장소에 포함하지 않는다.
원본은 읽기 전용으로 다루고, 파생 데이터는 version을 붙여 별도 경로에 쓴다.
