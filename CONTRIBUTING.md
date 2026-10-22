# 협업 규칙

## 브랜치·PR

- `main`은 항상 테스트가 통과하는 상태로 유지한다. 직접 push하지 않고 PR로 병합한다.
- 브랜치 이름: `<이름>/<작업>` (예: `yerin/audit-g0`, `chanhyeok/evaluator`).
- PR에는 무엇을 바꿨는지, 어떤 data/candidate version을 썼는지, 어떻게 검증했는지를 적는다 (템플릿 참고).
- 다른 담당자의 인터페이스(데이터 schema, evaluator 입력, sampler API)를 바꾸면 해당 담당자를 리뷰어로 지정한다.

## 데이터

- 원본·대용량 파생 데이터는 git에 올리지 않는다. 경로는 `T2_DATA_DIR` 환경변수로 지정한다.
- 벤치마크 파생 파일은 `artifacts/benchmark_v1/handoff.md`에 경로·생성 명령·checksum·schema version을 기록해 공유한다.
- Benchmark v1 인계(10/27) 이후 데이터 변경은 새 version으로만 한다.

## 실험 기록

- 실제 실행한 run만 `reports/run_registry.csv`에 기록한다: run ID, code/data hash, config, seed, 조건(N0/N1/N2), metric, 상태, 실패 이유.
- Fixture·미실행·실제 결과를 섞지 않는다. 수치가 없는 칸은 `미실행` 또는 `검증 대기`로 둔다.
- Test 결과를 본 뒤 프로토콜을 바꾸면 그 사실을 기록하고 탐색 분석으로 표시한다.

## 차단·일일 상태

- 차단은 `reports/blocker_log.md`에 발견 당일 기록한다.
- 일일 상태는 `reports/status/YYYY-MM-DD_<이름>.md`에 아래 양식으로 남긴다.

```markdown
### YYYY-MM-DD | 이름
- 완료: 산출물 경로 / version / 실제 검증 근거
- 다음: 내일 끝낼 구체적 작업
- 입력 필요: 누구에게 / 무엇을 / 언제까지 / 없을 때 영향
- 차단·대안: 문제 / fallback / 결정 필요 시점
- 보고서 반영: [섹션 번호] / 표·그림·출처 / 제한
```
