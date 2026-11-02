# Blocker log

| 발견일 | 담당 | 문제 | 필요한 입력 | 영향받는 작업 | 답변 목표일 | 대안 | 상태 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-10-22 | Ye Rin | 원본 5개 중 `opentargets_association_26.09_part_2.zip`만 업로드됨 | 나머지 업로드 | 데이터 점검 | 2026-10-23 | 업로드된 파일부터 감사; kg.csv는 직접 다운로드 | 해결 (10/23): part_1 업로드, 14개 파티션 SHA-256 모두 일치 |
| 2026-10-22 | Ye Rin | `/data` 디스크 사용률 99% (여유 125G) | 압축 해제·파생 데이터 저장 위치 | benchmark v1 생성 | 2026-10-24 | ZIP 무해제 스트리밍 읽기, 필요한 열만 parquet로 추출 | 열림 |
| 2026-10-23 | Ye Rin | PrimeKG 노드 수 129,312 vs 논문 129,375 (63 차이) | — | 데이터 통계 보고 | 2026-10-24 | 노드 키는 `x_index` 사용 | 해결: index 기준 129,375로 일치. 차이는 같은 (id, type)의 중복 노드 63쌍(유전자 61, anatomy 2; 예 GOLM2/CASC4). 약물·질병 중복 없음 |
| 2026-10-26 | Chanhyeok | 현재 체크아웃에 benchmark 및 모델 score 미제공 | v1.1 패키지, 모델 전체 후보 scores | baseline 및 모델 비교 | 2026-10-27 | 수령 전 fixture 검증 | 부분 해결 (11/01): Drive에서 v1.1 수령·checksum·공용 로더 검증 및 실제 baseline 평가 완료. 모델 scores는 아래 행으로 추적 |
| 2026-11-01 | Chanhyeok / Seok Hwan | main 및 R5에는 모델 scores.parquet가 없음. runs/ 제외 해제 후에도 *.parquet 규칙이 남아 있었음 | N0~N3 × seed 0/1/2 전체 후보 score, 실제 run config·ID 공간·학습 hash | 모델 공통 Recall/NDCG/MRR 및 비교표 | 내부 초안 목표 11/02, 제출 11/08 | runs/*/scores.parquet 예외 추가. 실제 popularity/random 결과와 보고 원본 AUROC를 구분 | 열림: score 경로/파일 필요 |
| 2026-11-01 | Chanhyeok | protocol v1.1 RC와 10/29 CH 제안의 분모·동점·후보 밖 정답만 있는 질병 처리가 다름 | 평가 담당 결정 | 최종 지표 표기 | 11/01 | 이전 제안을 민감도 프로필로 보존 | 해결: [평가 규칙 확정](../docs/evaluation_protocol_20261101.md), 전체 정답·숫자 동점·후보 밖 질병 0점, 기본값 all-positive-index |
| 2026-11-01 | Ye Rin / Seok Hwan / Chanhyeok | 11/8 주 데이터 버전 및 기존 checkpoint 선택 이력 미확인 | 주 결과 버전, 선택 기준/epoch; v1.2 사용 시 공식 패키지와 같은 버전의 모델 결과 | 최종 모델 표·재현성 | 첫 모델 인계 시 | 검증한 v1.1 결과를 명확히 유지. 향후 선택 기준은 val macro NDCG@20으로 확정 | 입력 대기; 평가 규칙 결정과 구분 |
