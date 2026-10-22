# Data audit (G0 draft)

- 생성: 2026-10-22T21:19:24+09:00 by `scripts/audit_raw.py`
- 데이터 경로: `/data/user_home/yrpark/PYR/Graph/Data`
- 상태 표기: 검증됨 / 미검증 / 부재 확인 / 차단됨. source·release·time_basis는 수동 확인 전까지 `미검증`.

## Files

| dataset_id | size (bytes) | format | rows | access | scope | limitation |
| --- | ---: | --- | ---: | --- | --- | --- |
| opentargets_association_26.09_part_2 | 302,050,307 | zip |  | 검증됨(읽기 가능) | member list + text header peek (no extraction) |  |

## ZIP members: opentargets_association_26.09_part_2

| member | uncompressed | format | rows | header/schema |
| --- | ---: | --- | ---: | --- |
| opentargets_26.09/association_overall_direct/part-00005-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 62,944,211 | .parquet | 541171 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00006-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 62,993,707 | .parquet | 542175 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00007-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 56,006,350 | .parquet | 488060 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00008-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 63,109,060 | .parquet | 542621 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00009-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 56,995,477 | .parquet | 487627 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |

## 수동 확인 필요 (TODO)

- [ ] 각 파일의 원출처·release·라이선스, 날짜 필드의 의미(사건일 vs 공개일)
- [ ] Open Targets part_1~3: 독립 아카이브인지, part 간 schema 일치·중복·누락
- [ ] kg.csv: PrimeKG 여부, relation 목록, drug-disease 직접 관계(누수 경로)
- [ ] biomed_core: 구성 자료 중 AACT/ChEMBL/repoDB/ID 매핑 포함 여부 (추가 수집 판단)
- [ ] ID namespace·매핑 성공률, 시간 필드 실제 값 분포
