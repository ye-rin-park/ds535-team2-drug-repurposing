# Data audit (데이터 점검 초안)

- 생성: 2026-10-23T23:23:59+09:00 by `scripts/audit_raw.py`
- 데이터 경로: `/data/user_home/yrpark/PYR/Graph/Data`
- 상태 표기: 검증됨 / 미검증 / 부재 확인 / 차단됨. source·release·time_basis는 수동 확인 전까지 `미검증`.

## Files

| dataset_id | size (bytes) | format | rows | access | scope | limitation |
| --- | ---: | --- | ---: | --- | --- | --- |
| biomed_core_2026-09-29 | 29,348,247 | zip |  | 검증됨(읽기 가능) | member list + text header peek (no extraction) |  |
| opentargets_26.09_drug/clinical_indication/00000000 | 4,989,955 | parquet | 86451 | 검증됨(읽기 가능) | parquet footer |  |
| opentargets_26.09_drug/clinical_report/00000000 | 75,924,085 | parquet | 289954 | 검증됨(읽기 가능) | parquet footer |  |
| opentargets_26.09_drug/drug_mechanism_of_action/00000000 | 322,830 | parquet | 6092 | 검증됨(읽기 가능) | parquet footer |  |
| opentargets_26.09_drug/drug_molecule/00000000 | 6,867,467 | parquet | 19170 | 검증됨(읽기 가능) | parquet footer |  |
| opentargets_association_26.09_part_1 | 295,369,107 | zip |  | 검증됨(읽기 가능) | member list + text header peek (no extraction) |  |
| opentargets_association_26.09_part_2 | 302,050,307 | zip |  | 검증됨(읽기 가능) | member list + text header peek (no extraction) |  |
| opentargets_association_26.09_part_3 | 241,733,644 | zip |  | 검증됨(읽기 가능) | member list + text header peek (no extraction) |  |
| primekg/kg | 981,751,236 | csv | 8100498 | 검증됨(읽기 가능) | header+full line count |  |

## ZIP members: biomed_core_2026-09-29

| member | uncompressed | format | rows | header/schema |
| --- | ---: | --- | ---: | --- |
| repoDB/full.csv | 1,360,865 | csv |  | drug_name, drugbank_id, ind_name, ind_id, NCT, status, phase, DetailedStatus |
| manifest.json | 4,903 | json(peek) |  | { |
| README_데이터수집.md | 1,620 | .md |  |  |
| opentargets_26.09/target/part-00000-ddfc1f8c-60a1-40fe-885a-2c1dd3f9a9c1-c000.zstd.parquet | 7,165,956 | .parquet | 26242 | id:string, approvedSymbol:string, biotype:string, genomicLocation:struct<chromosome: string, start: int64, end: int64, strand: int32>, approvedName:string, go:list<element: struct<id: string, source: string, evidence: string, aspect: string, geneProduct: string, ecoId: string> not null>, hallmarks:struct< |
| opentargets_26.09/target/part-00001-ddfc1f8c-60a1-40fe-885a-2c1dd3f9a9c1-c000.zstd.parquet | 7,196,171 | .parquet | 26094 | id:string, approvedSymbol:string, biotype:string, genomicLocation:struct<chromosome: string, start: int64, end: int64, strand: int32>, approvedName:string, go:list<element: struct<id: string, source: string, evidence: string, aspect: string, geneProduct: string, ecoId: string> not null>, hallmarks:struct< |
| opentargets_26.09/target/part-00002-ddfc1f8c-60a1-40fe-885a-2c1dd3f9a9c1-c000.zstd.parquet | 7,270,990 | .parquet | 26397 | id:string, approvedSymbol:string, biotype:string, genomicLocation:struct<chromosome: string, start: int64, end: int64, strand: int32>, approvedName:string, go:list<element: struct<id: string, source: string, evidence: string, aspect: string, geneProduct: string, ecoId: string> not null>, hallmarks:struct< |
| opentargets_26.09/disease/00000000.parquet | 6,346,458 | .parquet | 45896 | id:large_string, code:large_string, name:large_string, description:large_string, dbXRefs:large_list<element: large_string>, parents:large_list<element: large_string>, exactSynonyms:large_list<element: large_string>, relatedSynonyms:large_list<element: large_string>, narrowSynonyms:large_list<element: large_ |

## ZIP members: opentargets_association_26.09_part_1

| member | uncompressed | format | rows | header/schema |
| --- | ---: | --- | ---: | --- |
| opentargets_26.09/association_overall_direct/part-00000-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 56,805,103 | .parquet | 488150 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00001-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 63,040,976 | .parquet | 541844 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00002-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 56,267,917 | .parquet | 487284 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00003-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 62,823,845 | .parquet | 541378 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00004-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 56,429,764 | .parquet | 488639 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |

## ZIP members: opentargets_association_26.09_part_2

| member | uncompressed | format | rows | header/schema |
| --- | ---: | --- | ---: | --- |
| opentargets_26.09/association_overall_direct/part-00005-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 62,944,211 | .parquet | 541171 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00006-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 62,993,707 | .parquet | 542175 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00007-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 56,006,350 | .parquet | 488060 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00008-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 63,109,060 | .parquet | 542621 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00009-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 56,995,477 | .parquet | 487627 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |

## ZIP members: opentargets_association_26.09_part_3

| member | uncompressed | format | rows | header/schema |
| --- | ---: | --- | ---: | --- |
| opentargets_26.09/association_overall_direct/part-00010-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 62,998,841 | .parquet | 542346 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00011-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 56,700,280 | .parquet | 487068 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00012-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 63,024,391 | .parquet | 542220 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |
| opentargets_26.09/association_overall_direct/part-00013-a3ed3cdf-4640-405e-af76-16c0f0fba85a-c000.zstd.parquet | 59,008,926 | .parquet | 505264 | diseaseId:string, targetId:string, aggregationType:string, aggregationValue:string, associationScore:double, evidenceCount:int64, timeseries:list<element: struct<year: int32, associationScore: double not null, novelty: double, yearlyEvidenceCount: int64> not null>, currentNovelty:double |

## 수동 확인 필요 (TODO)

- [ ] 각 파일의 원출처·release·라이선스, 날짜 필드의 의미(사건일 vs 공개일)
- [ ] Open Targets part_1~3: 독립 아카이브인지, part 간 schema 일치·중복·누락
- [ ] kg.csv: PrimeKG 여부, relation 목록, drug-disease 직접 관계(누수 경로)
- [ ] biomed_core: 구성 자료 중 AACT/ChEMBL/repoDB/ID 매핑 포함 여부 (추가 수집 판단)
- [ ] ID namespace·매핑 성공률, 시간 필드 실제 값 분포
