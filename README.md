# DS535 Team 2 — Ambiguous-Negative Drug Repurposing Benchmark

질병별 약물 Top-K 추천에서 **ambiguous negative**의 정의·학습 처리 효과를, 시간 기반(temporal) 벤치마크 위에서 통제 비교한다.
Temporal leakage와 popularity bias는 해석을 위한 통제 축이다.

- 원래 팀 일정표 (G0~G5 표기): [docs/02_Team_Timeline_Checklist_2026-11-05_KO.md](docs/02_Team_Timeline_Checklist_2026-11-05_KO.md)
- 데이터/벤치마크 실행 지시서 (Ye Rin): [docs/01_Ye_Rin_Claude_Code_Execution_Brief_KO.md](docs/01_Ye_Rin_Claude_Code_Execution_Brief_KO.md)
- Ye Rin 일자별 계획: [docs/ye_rin_day_plan.md](docs/ye_rin_day_plan.md)
- **데이터 점검 보고서**: [docs/g0_audit_report.md](docs/g0_audit_report.md)
- **팀 실행 타임라인 (10/23~11/08, 공식 미팅은 10/30 오프라인 한 번)**: [docs/team_timeline.md](docs/team_timeline.md)
- **Benchmark protocol v1 (초안, 10/26 동결 예정)**: [docs/protocol_v1.md](docs/protocol_v1.md)
- **공통 평가 규칙 (11/01 찬혁 확정)**: [docs/evaluation_protocol_20261101.md](docs/evaluation_protocol_20261101.md), [모델 담당 실행 안내](evaluation/SEOKHWAN_QUICKSTART.md)
- 협업 규칙: [CONTRIBUTING.md](CONTRIBUTING.md)

## 역할

| 팀원 | 역할 | 주 디렉터리 |
| --- | --- | --- |
| Ye Rin Park | Data & Temporal Benchmark Lead | `scripts/`, `artifacts/benchmark_v1/` |
| Seok Hwan Yoon | Graph Representation Learning & Baseline Modeling | `models/` |
| Chanhyeok Park | Recommendation Baselines & Ranking Evaluation | `evaluation/` |
| Dongbeen Kim | Exposure-Bias & Robustness Analysis | `sampling/`, `analysis/` |
| Jihyeon Ohk | Evaluation & Biological/Clinical Validation | `docs/`, `reports/`, `analysis/` |

## 구조

```text
docs/                  계획·프로토콜·지시서
scripts/               데이터 감사·다운로드·변환 (Ye Rin)
models/                graph baseline, 학습 루프 (Seok Hwan)
evaluation/            공통 evaluator, 추천 기준선 (Chanhyeok)
sampling/              N0/N1/N2 negative sampling·weighting (Dongbeen)
analysis/              인기도·ambiguity 분석, 사례 검토 (Dongbeen, Jihyeon)
notebooks/<이름>/       개인 탐색용
artifacts/benchmark_v1/ 벤치마크 패키지 (작은 텍스트만 git; parquet 등은 checksum + handoff.md로 공유)
reports/               run_registry, 예비 결과, blocker_log, 일일 상태(status/)
tests/                 fixture 기반 코드 검증 (연구 결과 아님)
```

각 폴더의 `README.md`에 담당자와 입출력 인터페이스가 있다. 다른 폴더의 인터페이스를 바꾸면 그 폴더 담당자를 PR 리뷰어로 지정한다.

## 시작하기

```bash
pip install -r requirements.txt      # 또는 conda/uv 환경에서 동일하게
export T2_DATA_DIR=/path/to/Data     # 원본 데이터 폴더 (기본값: 저장소의 상위 폴더/Data)
pytest -q
./scripts/download_sources.sh        # 팀 수집본에 없는 공개 자료(PrimeKG kg.csv, OT 26.09 약물·임상) 받기
python scripts/audit_raw.py          # -> artifacts/benchmark_v1/manifest.csv, data_audit.md
```

원본 데이터(`kg.csv`, `biomed_core_*.zip`, `opentargets_association_26.09_part_*.zip`)는 저장소에 포함하지 않는다.
원본은 읽기 전용으로 다루고, 파생 데이터는 version을 붙여 별도 경로에 쓴다.
