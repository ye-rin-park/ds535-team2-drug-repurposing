### 2026-10-26 | Chanhyeok Park

- 완료: `evaluation/`에 `ranking-v1-draft` 구현. 공통 filtered Recall@K/NDCG@K/MRR, 질병 macro 및 warm/cold, 후보·정답·질병 coverage, train-only popularity, 재현 가능한 random, CLI, seed별 결과 취합. 입력 누락·중복·split 충돌·version 불일치 검사 포함.
- 실제 검증 근거: `.venv/bin/pytest -q` → **46 passed** (기존 audit 테스트 포함); `.venv/bin/python -m evaluation demo --out-dir runs/evaluation_demo` → synthetic 6회 점수 생성·평가 및 비교표 생성 성공; `git diff --check` 통과. Python 3.11.15 / pandas 3.1.0 / pyarrow 26.0.0. 이 기록은 실제 benchmark 성능 결과가 아니다.
- 산출물: `evaluation/README.md`(담당 일정·입력 계약·명령), `tests/test_evaluation.py`(손계산·오류 검사), `docs/protocol_v1.md` 7절(구현 제안). 로컬 데모 출력은 git 제외 경로 `runs/evaluation_demo/`에 보관하며 `data_kind=fixture`로 구분한다. 연구용 `reports/run_registry.csv`에는 등록하지 않았다.
- 다음: 오늘 결정 6·9와 동점·분모·coverage 제안 확인 → 10/27 rc로 로드 및 validation 실행 → v1 인계 후 popularity/random 비교와 graph score 연결. `evaluation/README.md`의 실행 절차 사용.
- 입력 필요: Ye Rin에게 10/27 rc/v1 `candidates.parquet`, `splits.parquet`, 필요 시 `pairs.parquet`, schema·candidate/data version·checksum·handoff·누수 검사; Seok Hwan에게 10/27 score 형식 확인 및 10/28 22:00 N0/N1의 전체 후보 score, run ID·seed·학습 config; Dongbeen에게 인기도 bin 계약. 담당자에게 메시지는 아직 전송하지 않았다.
- 차단·대안: 현재 체크아웃에 benchmark 후보·split·모델 score가 없어 실데이터 평가 미실행. 10/27 인계 예정으로 대기하며 fixture 검증은 완료. 프로토콜은 저장소 기준 DRAFT이며 팀 합의/동결을 대신 선언하지 않았다.
- 보고서 반영: [5] 평가 규칙·지표·분모·coverage 정의 초안 준비. [6] 실제 성능표는 입력 도착 후 작성; fixture 수치를 옮기지 않는다. 약물 인기도 구간별 분석과 N0/N1/N2 학습 예산 통제 검토는 해당 담당자 입력 후 연결한다.
- 추가 검토 완료: 원격 `main` SHA가 로컬과 같은 `7c8e6e8…`임을 확인. 결정란은 여전히 비어 있음. `g1_options.py`에서 C2 2,848개가 undated train 가정을 포함함을 확인해 protocol에 한계를 명시했다. `reports/chanhyeok_evaluation_notes.md`에 규칙 검토·공유 문구·보고서 [5] 원고·관련연구 2건의 검토표·남은 일정을 작성했다. 팀 합의 확인, 외부 전송, PR, 실데이터 결과 산출은 아직 수행하지 않았다.
- HTML 검토 후 보완: 사용자 제공 브리핑·타임라인을 읽고 찬혁 작업 18개·관련 요청 17개가 저장소 일정과 일치함을 확인. `check-inputs`로 인계 파일의 로드·형식·분할·후보 coverage·모델 score 검사를 하고 실패도 로그로 저장하도록 구현했다. `.venv/bin/pytest -q` → **56 passed**. `input_contract_passed`는 입력 형식 검증이며 시간 누수/그래프/학습 예산 승인이 아니다. 매일 22:00 공유 및 10/27 15:00·23:59 인계 확인 의무도 검토 메모에 명시했다.
