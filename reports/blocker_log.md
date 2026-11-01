# Blocker log

| 발견일 | 담당 | 문제 | 필요한 입력 | 영향받는 작업 | 답변 목표일 | 대안 | 상태 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-10-22 | Ye Rin | 원본 5개 중 `opentargets_association_26.09_part_2.zip`만 업로드됨 | 나머지 업로드 | 데이터 점검 | 2026-10-23 | 업로드된 파일부터 감사; kg.csv는 직접 다운로드 | 해결 (10/23): part_1 업로드, 14개 파티션 SHA-256 모두 일치 |
| 2026-10-22 | Ye Rin | `/data` 디스크 사용률 99% (여유 125G) | 압축 해제·파생 데이터 저장 위치 | benchmark v1 생성 | 2026-10-24 | ZIP 무해제 스트리밍 읽기, 필요한 열만 parquet로 추출 | 열림 |
| 2026-10-23 | Ye Rin | PrimeKG 노드 수 129,312 vs 논문 129,375 (63 차이) | — | 데이터 통계 보고 | 2026-10-24 | 노드 키는 `x_index` 사용 | 해결: index 기준 129,375로 일치. 차이는 같은 (id, type)의 중복 노드 63쌍(유전자 61, anatomy 2; 예 GOLM2/CASC4). 약물·질병 중복 없음 |
| 2026-10-26 | Chanhyeok | 현재 체크아웃에 candidates/splits 및 모델 score 미제공 | Ye Rin의 rc/v1 schema·version·checksum·후보·split, Seok Hwan의 전체 후보 score | 실제 baseline 평가 및 N0/N1/N2 비교표 | 2026-10-27 | 공통 evaluator·baseline·fixture 검증 완료; 실제 결과는 미실행으로 유지 | 인계 대기 (10/27 예정); 세부 내용 `reports/status/2026-10-26_chanhyeok.md` |
