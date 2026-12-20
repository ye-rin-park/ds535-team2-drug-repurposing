# test 표본 125쌍 건별 근거 기록 (2026-12-04)

- 기준: `RUBRIC_deep_review.md` (R10 방식: 5항목 체크 + 두 축).
- 판정 표: `../data/sample_test_verdicts.csv`. 쌍별 자료 묶음(dossier)은 용량 때문에 이 폴더에 넣지 않았다.
- 125쌍 중 10쌍(T008, T021, T029, T035, T039, T042, T049, T051, T058, T080)은 CT.gov 기록으로 다시 확인했고, 8쌍은 R10 건별 판정과 대조했다(test 판정 8/8 같음). 나머지는 한 번 판정했다.

## T001 Methylprednisolone – neuroendocrine cell hyperplasia of infancy
- test 근거: NCT06471556 (등록 2024-06-13, 시작 2025-06-30 ACTUAL, RECRUITING, Phase 2). NEHI 영아(12개월 미만) 대상 IV methylprednisolone pulse 단일 실험군.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전 근거: CT.gov 검색 0건. PubMed에서 NEHI + steroid는 review·증례만(PMID 23161905 2013 증례 9명 추적, steroid 투여 여부 확인 안 됨). methylprednisolone 시험은 찾지 못함.
- 판정: 타당 / C.


## T002 Glutathione – non-small cell lung carcinoma (disease)
- test 근거: NCT06896422 (등록 2025-03-20, 시작 2025-06-01 ACTUAL, RECRUITING, Phase 1). 진행된 NSCLC(squamous·adenocarcinoma)에서 PD-1 inhibitor + chemotherapy에 glutathione 추가 vs 미추가. purpose는 PREVENTION이지만 primary outcome은 PFS·ORR.
- 체크: 1 O · 2 O · 3 O (실험군에만 glutathione) · 4 O.
- cutoff 이전 근거: CT.gov 검색 0건. PubMed 임상시험 유형 hit는 대부분 GST 유전자 다형성 연구. PMID 11008323 (2000, 무작위 pilot)은 head and neck cancer·NSCLC 환자의 cisplatin 독성 예방용 glutathione이라 NSCLC 치료 근거가 아님.
- 판정: 타당 / C.


## T003 Temozolomide – ovarian endometrioid adenocarcinoma
- test 근거: NCT06617923 (등록 2024-09-19, 시작 2025-02-06 ACTUAL, ACTIVE_NOT_RECRUITING, Phase 2). senaparib + temozolomide 단일 EXPERIMENTAL arm. 포함 기준: ARID1A 변이가 있는 recurrent/persistent **clear cell 또는 endometrioid** ovarian·fallopian tube·primary peritoneal carcinoma (endometrioid 또는 clear cell morphology ≥ 50%).
- 체크: 1 O · 2 O (노드 질병이 포함 기준에 명시됨. 시험은 clear cell도 함께 받아 노드보다 넓음) · 3 O · 4 O.
- cutoff 이전: CT.gov 검색 0건. PubMed PMID 15196862 (2004 Gynecol Oncol, phase II, recurrent ovarian/primary peritoneal carcinoma 15명, 반응 없음)은 parent 노드(ovarian cancer) 수준이고 endometrioid 환자 포함 여부는 확인 안 됨. 벤치마크에서 ovarian cancer가 train parent 노드.
- 판정: test **타당** (ok) · prior **F** (parent 수준 근거만) · confidence med.


## T004 Tucidinostat – Sezary syndrome
- test 근거: NCT06037239 (등록 2023-09-08, 시작 2023-07-01 ACTUAL, UNKNOWN, Phase 1/2). Linperlisib + chidamide(tucidinostat), R/R CTCL. conditions는 Cutaneous T-cell Lymphoma만, 포함 기준에 "Mycosis fungoides and Sezary syndrome" 명시.
- 체크: 1 O · 2 ? (Sezary syndrome 환자는 받지만 시험 대상은 CTCL 전체라 노드가 더 좁음) · 3 O · 4 O.
- cutoff 이전 근거: NCT04296786 (sintilimab + chidamide, R/R CTCL, Phase 2, 시작 2019-11-01 ACTUAL, 등록 2020-03-03). 포함 기준은 WHO 분류 CTCL stage IIB–IVB로, Sezary syndrome 명시 없음. PubMed는 MF 증례(PMID 31012254, 2019)만. 상위 노드 primary cutaneous T-cell non-Hodgkin lymphoma는 이미 train.
- 판정: 약함 (A_narrow) / F (test·cutoff 이전 시험 모두 CTCL 전체 대상이라 SS 노드로 셀지 사람 판단 필요).


## T005 Hydroxychloroquine – autoimmune thrombocytopenic
- test 근거: NCT06479304 (등록 2024-06-22, 시작 2024-04-24 ACTUAL, RECRUITING). ANA 양성 primary ITP에서 HCQ + prednisone(EXPERIMENTAL) vs prednisone(PLACEBO_COMPARATOR 표기).
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전 근거: NCT03229746 "Reposition of Second Line Treatment in Chronic Immune Thrombocytopenia" (등록 2017-07-23, 시작 2017-08-01 ACTUAL, Phase 4, COMPLETED 40명), hydroxychloroquine group EXPERIMENTAL. PMID 32151176 (*Platelets* 2021-02, RCT, chronic ITP). PMID 28230258 (*Am J Hematol* 2017, 소아 ITP, Clinical Trial).
- 판정: 타당 / A (high). R10 #28과 같은 결론.


## T006 Sildenafil – oligohydramnios (disease)

- test 근거: NCT07135037 (등록 2025-06-09, 시작 2024-09-01 ACTUAL, UNKNOWN, Phase 2, 40명 예정). idiopathic oligohydramnios 임신부에게 sildenafil 25 mg tid vs L-arginine 1000 mg tid. 두 arm 모두 ACTIVE_COMPARATOR이고 intervention 설명에 두 약 모두 'should improve idiopathic oligohydramnios'라고 적혀 있어 sildenafil도 시험 약이다. primary는 amniotic fluid index.
- 체크: 1 O · 2 O · 3 O (head-to-head, 비교군 전용 아님) · 4 O. 벤치마크 comparator 플래그는 arm 표기 때문.
- cutoff 이전 근거: NCT02372487 'Sildenafil Citrate Therapy for Oligohydramnios' (등록 2015-02-10, 시작 2015-03, start type 표기 없음, status UNKNOWN, sildenafil + fluid vs fluid). 결과 논문으로 보이는 Obstet Gynecol 2017 논문 (PMID 28277352, RCT)은 PubMed에서 'Retracted Publication'으로 표시됨.
- 판정: test 타당 · prior F (시험 등록·RCT 출판은 있으나 시작 확인 표기 없음, 논문 철회 → 사람 판단).


## T007 Metronidazole – leishmaniasis
- test 근거: NCT06798415 (등록 2025-01-17, 시작 2025-02-10 ACTUAL, COMPLETED 59명, Phase 2). cutaneous leishmaniasis에 intralesional metronidazole 단일군.
- 체크: 1 O · 2 O (cutaneous leishmaniasis는 노드의 하위 유형) · 3 O · 4 O.
- cutoff 이전 근거: PMID 15494841 (*Saudi Med J* 2004, RCT, intralesional metronidazole in cutaneous leishmaniasis), PMID 29764246 (*J Dermatolog Treat* 2019, RCT, intralesional metronidazole vs sodium stibogluconate, L. donovani cutaneous leishmaniasis). visceral leishmaniasis(kala-azar) 시험 PMID 3935209 (*BMJ* 1985, Clinical Trial)도 있음. CT.gov 등록 시험은 찾지 못함.
- 판정: 타당 / B (med). test와 cutoff 이전 RCT가 모두 cutaneous leishmaniasis 하위 유형. 벤치마크에 cutaneous leishmaniasis train 노드는 없음(dossier level 기준).


## T008 Dienestrol – gastric neoplasm
- test 근거: NCT05980481 (등록 2023-07-01, 시작 2023-08-04 ACTUAL, Phase 2/3). advanced gastric cancer 1차 치료 RC48-ADC + toripalimab ± CAPOX/trastuzumab.
- 체크: 1 O · 2 O · **3 X** (CT.gov arm·intervention 어디에도 dienestrol 없음. RC48-ADC의 otherName은 Disitamab Vedotin) · 4 O.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함 (PubMed count 0). dossier상 같은 약의 train 노드 gastric cancer가 있고 이 시험이 그 노드 근거에도 들어 있다고 표시됨. 그 train 근거의 원인은 확인 안 됨.
- 판정: 오류 (G_drug) / − (high).


## T009 Lactic acid – radiculopathy
- test 근거: NCT06022263 (등록 2023-08-21, 시작 2023-07-25 ACTUAL, COMPLETED 25명, Phase 1). lumbar disc herniation으로 인한 radiculopathy에 STA363(lactic acid 120 mg/mL) vs placebo.
- 체크: 1 O · 2 O (제목·포함 기준에 radiculopathy) · 3 O · 4 O.
- cutoff 이전 근거: CT.gov에서 STA363 이전 시험 NCT03055845 (시작 2017-03-27)·NCT04673461 (시작 2020-07-31)을 찾았으나 둘 다 chronic (discogenic) low back pain 대상으로 radiculopathy 아님. PubMed count 0.
- 판정: 타당 / C (high).


## T010 Azithromycin – scrub typhus
- test 근거: NCT05972772 (등록 2023-06-07, 시작 2024-11-01 ACTUAL, RECRUITING, Phase 2/3). murine·scrub typhus 신속검사 양성 환자에서 doxycycline vs azithromycin PK-PD 비교. 두 arm 모두 ACTIVE_COMPARATOR 표기.
- 체크: 1 O · 2 O (포함 기준 scrub typhus) · 3 O (두 약을 비교하는 시험이라 azithromycin도 시험 약) · 4 O.
- cutoff 이전 근거: NCT03083197 Scrub Typhus Antibiotic Resistance Trial (등록 2017-03-13, 시작 2017-10-15 ACTUAL, Phase 4). PMID 30246875 (Cochrane 2018, scrub typhus 항생제 RCT 메타분석, azithromycin 포함).
- 판정: 타당 / A (high). R10 #14와 같음.


## T011 Acetylcysteine – non-alcoholic steatohepatitis
- test 근거: NCT06105060 (등록 2023-10-03, 시작 2023-12-17 ACTUAL, COMPLETED, 175명). rosuvastatin / NAC 2400 mg / NAC+rosuvastatin / vitamin E 4군. arm 표기는 ACTIVE·PLACEBO_COMPARATOR지만 NAC 단독군이 따로 있음.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: NCT02117700 (등록 2014-04-16, 시작 2015-04 ACTUAL, COMPLETED, Phase 1/2), 포함 기준 "NASH confirmed in a previous biopsy", NAC 2개 군 EXPERIMENTAL. PMID 12974918 (2003 J Gastroenterol Hepatol, pubtype RCT·Letter).
- 판정: test **타당** (ok) · prior **A** · confidence high.


## T012 Omacetaxine mepesuccinate – acute lymphoblastic leukemia (disease)
- test 근거: NCT06361329 (등록 2024-04-01, 시작 2024-04-03 ACTUAL, Phase 3). 새로 진단된 ETP-ALL에서 VHAG(venetoclax + homoharringtonine + cytarabine + G-CSF) EXPERIMENTAL vs 기존 항암. homoharringtonine = omacetaxine. NCT06742463은 시작 ESTIMATED, NCT07541755는 이 약이 arm에 없음.
- 체크: 1 O · 2 O (ETP-ALL은 ALL 하위 유형) · 3 O · 4 O.
- cutoff 이전 근거: dossier 검색(omacetaxine)은 0건이었으나 CT.gov에서 homoharringtonine으로 다시 찾으니 NCT04446130 (등록 2020-06-22, 시작 2019-01-01 ACTUAL, Phase 3, UNKNOWN): 새로 진단된 ETP-ALL/LBL, T/M-MPAL, myeloid marker 양성 T-ALL에 decitabine + HAAG(homoharringtonine 포함) EXPERIMENTAL.
- 판정: 타당 / B (med). cutoff 이전·test 모두 ETP-ALL 계열 하위 유형. 벤치마크에 해당 하위 train 노드는 없음(dossier level 기준).


## T013 Fluocinolone acetonide – diabetic retinopathy
- test 근거: NCT06536491 (등록 2024-07-31, 시작 2024-08-19 ACTUAL, Phase 1/2). diabetic macular edema에서 EC-104(fluocinolone acetonide intravitreal implant) 고·저용량 EXPERIMENTAL vs Ozurdex.
- 체크: 1 O · 2 O (DME는 노드의 하위 유형, 벤치마크에서 Fluocinolone – diabetic macular edema가 train) · 3 O · 4 O.
- cutoff 이전 근거: PMID 28081945 (*Ophthalmology* 2017, Phase III RCT FAME 분석) — fluocinolone implant가 diabetic retinopathy 진행·퇴행에 미친 효과. PMID 21813090 (2011, RCT, DME), PMID 22727177 (2012, RCT, DME). NCT04469595 (등록 2020-07-09, 시작 2020-08-31 ACTUAL, early DME).
- 판정: 타당 / A (med). FAME 대상은 DME 환자지만 결과 지표가 DR 자체라 A로 봄. DME 하위 유형만 본다면 B로도 볼 수 있음.


## T014 Cholecalciferol – overactive bladder (disease)

- test 근거: NCT05709990 (등록 2023-01-18, 시작 2023-01-15 ACTUAL, COMPLETED, 303명 ACTUAL). 소아 OAB dry에 고용량 vitamin D3 + urotherapy (EXPERIMENTAL) vs solifenacin vs urotherapy.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전 근거: NCT01971801 (등록 2013-10-17, 시작 2014-01, COMPLETED, 243명). 포함 기준은 폐경 여성, 7일 일지에 urinary urgency incontinence 3회 이상, 25(OH)D < 30. conditions는 'Urinary Incontinence; Vitamin D Deficiency'이고 OAB 표현은 없다. 결과 논문 PMID 30578542 (J Am Geriatr Soc 2019, RCT pilot, 'Vitamin D ... for Urgency Urinary Incontinence').
- 판정: test 타당 · prior F (UUI는 OAB wet 증상이지만 기록에 OAB라고 적혀 있지 않음 → 같은 질병으로 볼지 사람 판단).


## T015 Pemigatinib – Dedifferentiated liposarcoma
- test 근거: NCT06389799 (등록 2024-04-25, 시작 2024-06-20 ACTUAL, RECRUITING, Phase 2). 진행성 DDLPS에 pemigatinib + retifanlimab 단일 실험군.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전 근거: CT.gov(pemigatinib + liposarcoma)·PubMed 모두 0건.
- 판정: 타당 / C.


## T016 Lactic acid – alopecia areata

- test 근거: NCT06327581 (등록 2024-03-18, 시작 2023-12-15 ACTUAL, RECRUITING, 88명 예정). localized patchy alopecia areata에 microneedling + 1% lactic acid (EXPERIMENTAL) vs vitamin D3 vs triamcinolone vs saline.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함 (dossier 검색 0건).
- 판정: test 타당 · prior C.


## T017 Propranolol – bladder transitional cell carcinoma
- test 근거: NCT07353294 (등록 2025-12-11, 시작 2026-01-01 ACTUAL, ENROLLING_BY_INVITATION, Phase 1). cT1-4aN1-3M0 bladder urothelial carcinoma에 propranolol + tislelizumab + gemcitabine/cisplatin 선행 요법.
- 체크: 1 O · 2 O (urothelial = transitional cell) · 3 O · 4 O.
- cutoff 이전 근거: NCT04848519 (ICI ± propranolol hydrochloride, urothelial carcinoma, Phase 2, 시작 2021-05-20 ACTUAL, 등록 2021-04-14, 실제 6명). conditions에 Locally Advanced/Metastatic Bladder Urothelial Carcinoma 포함, propranolol은 EXPERIMENTAL arm.
- 판정: 타당 / A.


## T018 Mirabegron – non-small cell lung carcinoma (disease)

- test 근거: NCT06534762 (등록 2024-07-15, 시작 2024-07-15 ACTUAL, RECRUITING, Phase 2, 260명 예정). 진행성 고형암에 mirabegron 100 mg/day + 표준 치료. conditions = NSCLC, SCLC, colorectal, pancreas, TNBC, DLBCL, HNSCC. 제목·arm 표기는 'Milaberon/Miraberon' 오타지만 intervention은 Mirabegron.
- 체크: 1 O · 2 O (conditions에 NSCLC, arm이 하나뿐이라 모든 환자가 mirabegron을 받음) · 3 O · 4 O. 실제 NSCLC 환자 등록 수는 확인 안 됨.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함.
- 판정: test 타당 · prior C.


## T019 Decitabine – myeloid neoplasm

- test 근거: NCT06445959 (등록 2024-05-31, 시작 2024-08-29 ACTUAL, RECRUITING, Phase 1/2). IDH1 변이 R/R AML, high-risk MDS, 신규 AML에 decitabine + venetoclax + olutasidenib. 두 번째 근거 NCT07052422는 HSCT conditioning이고 NOT_YET_RECRUITING이라 보조 근거로 쓰지 않음.
- 체크 (NCT06445959): 1 O · 2 O (AML·MDS는 myeloid neoplasm 하위 유형) · 3 O · 4 O. CT.gov conditions 칸은 'Mutant IDH1 Inhibitor Olutasidenib'로 잘못 적혀 있으나 포함 기준에 AML/MDS가 있음.
- cutoff 이전 근거: NCT00358644 (AML 고령 환자 decitabine, 시작 2005-03), NCT00067808 (MDS 저용량 decitabine, 시작 2003-10) 등 다수. PMID 30064039 (Leuk Res 2018, Clinical Trial)은 이식 후 재발 myeloid malignancies에 decitabine + DLI. 벤치마크 train 하위 노드에 myeloid leukemia, MDS/MPN 등이 있음.
- 판정: test 타당 · prior A.


## T020 Fluorouracil – small intestine neoplasm
- test 근거: NCT06835387 (등록 2025-02-14, 시작 2025-06-30 ACTUAL, Phase 2). advanced small bowel adenocarcinoma에 NALIRIFOX(5-FU 포함) 단일군.
- 체크: 1 O · 2 O (small bowel adenocarcinoma는 하위 유형) · 3 O · 4 O.
- cutoff 이전 근거: NCT04205968 (등록 2019-12-18, 시작 2020-06-01 ACTUAL, Phase 2). refractory small bowel adenocarcinoma에서 ramucirumab+paclitaxel vs FOLFIRI, FOLFIRI arm도 EXPERIMENTAL로 fluorouracil 포함. NCT00019474 (시작 1998-03, COMPLETED)는 GI 종양 basket에 "Small Intestine Cancer" 포함이나 이 질병 환자 배정은 확인 안 됨.
- 판정: 타당 / B (med). test와 cutoff 이전 모두 small intestine adenocarcinoma 하위 유형이고, 그 하위 노드는 벤치마크 train.


## T021 Dienestrol – salivary gland carcinoma
- test 근거: NCT06145308 (등록 2023-09-07, 시작 2023-08-15 ACTUAL, RECRUITING, Phase 2). salivary gland carcinoma 분자형별 20개 cohort (disitamab vedotin, NTRK 억제제, AR 차단, TROP2 ADC 등).
- 체크: 1 O · 2 O · **3 X** (CT.gov 기록 전체에 dienestrol 없음. '*' 표시는 Cohort 1 RC48-ADC arm) · 4 O. 어떤 이름이 dienestrol로 연결됐는지는 확인 안 됨. 참고로 dossier 표본의 T008 Dienestrol – gastric neoplasm도 RC48-ADC 시험(NCT05980481)이다.
- cutoff 이전: CT.gov·PubMed에서 찾지 못함.
- 판정: test **오류** (G_drug) · prior **−** · confidence high.


## T022 Darifenacin – amyotrophic lateral sclerosis
- test 근거: NCT06249867 (등록 2024-01-22, 시작 2024-11-08 ACTUAL, RECRUITING, Phase 2). ALS 환자에서 darifenacin vs placebo.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: CT.gov·PubMed에서 찾지 못함 (PubMed 0건).
- 판정: test **타당** (ok) · prior **C** · confidence high.


## T023 Vemurafenib – differentiated thyroid carcinoma
- test 근거: NCT06440850 (등록 2024-04-19, 시작 2024-07-15 ACTUAL, RECRUITING, Phase 2). BRAF V600E DTC(papillary·follicular·Hurthle cell)에서 vemurafenib + cobimetinib redifferentiation.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: NCT01286753 (등록 2011-01-28, 시작 2011-06, COMPLETED, 51명, 결과 게시) BRAF V600 metastatic/unresectable papillary thyroid cancer에 vemurafenib Phase 2. NCT04462471 (등록 2020-07-02, 시작 2020-06-26 ACTUAL, COMPLETED, 8명) BRAF RAIR thyroid cancer(follicular·papillary)에 vemurafenib + copanlisib. dossier의 NCT03181100 (atezolizumab, anaplastic/poorly differentiated)은 확인하지 않음.
- 판정: test **타당** (ok) · prior **A** · confidence high.


## T024 Sitagliptin – glioma

- test 근거: NCT07003542 (등록 2025-05-21, 시작 2026-03-16 ACTUAL, RECRUITING, Phase 2). WHO grade 4 glioma 수술 전후 sitagliptin. NCT07541781 (시작 2026-06-11 ACTUAL, Phase 1)도 재발 grade 4 glioma에 sitagliptin + bevacizumab.
- 체크: 1 O · 2 O (grade 4 glioma·glioblastoma는 glioma 하위 유형) · 3 O · 4 O.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함.
- 판정: test 타당 · prior C.


## T025 Tazemetostat – mature T-cell and NK-cell non-Hodgkin lymphoma
- test 근거: NCT05983965. 제목은 "Tazemetostat in R/R Peripheral T-cell Lymphoma". Phase 1, TREATMENT, 등록 2023-08-01, 시작 2024-09-05 (ACTUAL). 6명 등록 후 TERMINATED(사유: 제약사가 secondary malignancy 위험으로 종료 요청). NCT07209163은 NOT_YET_RECRUITING이라 계획 단계.
- 체크: 1 O · 2 O (PTCL은 노드의 하위 유형) · 3 O · 4 O.
- cutoff 이전: CT.gov에서 tazemetostat×T-cell lymphoma 0건. tazemetostat lymphoma 시험 14건은 B-cell NHL, 또는 NHL 전체를 받는 tumor-agnostic basket(NCT03213665 Pediatric MATCH)뿐이다. PubMed에서는 0건, T-cell로 검색해도 B-cell review 4건만 나온다.
- 판정: 타당 / C, high.


## T026 Betamethasone – adenoviridae infectious disease
- test 근거: NCT06299813 (등록 2023-12-06, 시작 2024-03-20 ACTUAL, UNKNOWN, Phase 3). 발열 + 증상성 adenovirus 인두편도염 소아에 betamethasone(Bentelan) 1회 vs placebo.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전 근거: CT.gov(adenovirus + corticosteroid)에서 adenoviral conjunctivitis 시험은 dexamethasone 복합제(FST-100, SHP640)·fluorometholone(NCT04376970)이고 betamethasone은 없음. PubMed 0건.
- 판정: 타당 / C.


## T027 Tucidinostat – small cell lung carcinoma
- test 근거: NCT07373964. ES-SCLC 1차 치료로 chidamide + PD-L1 inhibitor + carboplatin/etoposide를 주는 single-arm Phase 2. 시작 2025-10-15 (ACTUAL), RECRUITING. 등록은 2026-01-21로 시작보다 늦다.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: dossier strong hit 3건(NCT01836679 2013-04, NCT02815007 2016-06, NCT02718066 2016-08-18)은 모두 NSCLC 대상이라 근거가 아니다. PubMed "chidamide AND small cell lung" 8건도 NSCLC 시험이나 세포 연구뿐이다.
- 판정: 타당 / C, high.


## T028 Vildagliptin – polycystic ovary syndrome
- test 근거: NCT06142656 (등록 2023-11-13, 시작 2023-11-25 ACTUAL, Phase 2/3). Rotterdam 기준 PCOS 여성에서 vildagliptin vs metformin. 두 arm 모두 ACTIVE_COMPARATOR 표기.
- 체크: 1 O · 2 O · 3 O (제목 "Efficacy of Vildagliptin Versus Metformin", vildagliptin이 평가 대상) · 4 O.
- cutoff 이전 근거: CT.gov 검색 0건. PubMed 2건은 review(PMID 32819262, 33552465)뿐.
- 판정: 타당 / C (med).


## T029 Exemestane – hepatocellular carcinoma

- test 근거: NCT07369505 (등록 2026-01-02, 시작 2025-12-15 ACTUAL, Phase 1b). Sapu003 ± exemestane. Cohort A = breast cancer, Sapu003 + exemestane. Cohort B = RCC/NET/TSC/HCC, Sapu003 단독.
- 체크: 1 O · 2 O (HCC는 conditions에 있음) · 3 X (HCC 환자가 받는 arm에 exemestane 없음) · 4 O.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함.
- 판정: test 오류 (D_cross) · prior −. 자동 코드는 비어 있었음.


## T030 Pitavastatin – atypical endometrial hyperplasia
- test 근거: NCT06102863. AEH와 stage IA endometrial carcinoma의 가임력 보존 치료로 progestin 단독과 progestin+statin을 비교한다. 시작 2023-04-01 (ACTUAL), RECRUITING.
- 실험군 statin은 atorvastatin 20 mg, rosuvastatin 5 mg, "pivastatin" 2 mg 중 하나다. 철자 때문에 dossier에 '*' 표시가 없다. 환자가 실제로 pitavastatin을 받았는지는 확인 안 됨.
- 체크: 1 O · 2 O · 3 O (실험 arm 선택지에 있음) · 4 O.
- cutoff 이전: CT.gov·PubMed에서 찾지 못함. pitavastatin×endometrial 검색 결과는 둘 다 0건.
- 판정: 타당 / C, med (택1 투여라서).


## T031 (6R)-Folinic acid – psychotic disorder
- test 근거: NCT05796401 PsyCARE (등록 2023-03-16, 시작 2023-12-15 ACTUAL, Phase 3). UHR 또는 FEP 15–30세. "Personalized neuroprotective strategies" EXPERIMENTAL arm에 folinic acid 50 mg/day가 B12·omega 3·NAC와 함께 개인 생물학적 프로필에 따라 투여.
- 체크: 1 O · 2 O (Psychosis) · 3 O (하위군에만 쓰여도 근거로 봄. 벤치마크의 (6R)-Folinic acid 노드는 leucovorin 시험으로 colorectal cancer 등 train 정답을 가진 노드라 folinic acid 연결은 벤치마크 관례와 같음) · 4 O.
- cutoff 이전 근거: CT.gov에서 NCT00300404 (등록 2006-03-07, 시작 2002-01, Phase 3, schizophrenia·major depression, pyrimethamine + folinic acid add-on)를 찾음. folinic acid가 치료 약인지 pyrimethamine 병용 보조인지는 record에 arm 설명이 없어 확인 안 됨. 나머지 schizophrenia 시험은 folic acid·L-methylfolate(다른 화합물). PubMed count 0.
- 판정: 타당 / F (low).


## T032 Clenbuterol – facioscapulohumeral muscular dystrophy
- test 근거: NCT06721299 (등록 2024-09-05, 시작 2025-06-25 ACTUAL, RECRUITING, Phase 1). FSHD type 1·2에서 clenbuterol 3용량 open label.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: CT.gov 검색 0건. PMID 11993192 (2001 Rinsho Shinkeigaku, 일본어) muscular dystrophy 성인 4명(FSHD 2명)에 clenbuterol 6–18개월 투여한 보고. 대조군 없는 증례 수준.
- 판정: test **타당** (ok) · prior **D** · confidence high.


## T033 Epirubicin – adenoid cystic carcinoma
- test 근거: NCT07320508 (등록 2025-12-12, 시작 2026-01-20 ACTUAL, RECRUITING, Phase 2). sinonasal ACC에 동맥내 epirubicin 단독 단일군. NCT07522879 (시작 2026-04-28 ACTUAL)도 sinonasal ACC에 MRG003 + epirubicin.
- 체크: 1 O · 2 O (sinonasal ACC는 하위 유형) · 3 O · 4 O.
- cutoff 이전: PMID 8280659 (1993 Ann Oncol, EORTC Head and Neck 그룹 phase II, advanced/recurrent head and neck ACC에 epirubicin). PMID 19201585 (2009, salivary ACC에 ECF)는 설계 확인 안 됨.
- 판정: test **타당** (ok) · prior **A** · confidence high.


## T034 Cloxacillin – bacterial arthritis
- test 근거: NCT07575009 (등록 2026-04-22, 시작 2026-04-21 ACTUAL, RECRUITING, Phase 3). 소아 지속 정주 항생제(elastomeric pump) 단일 EXPERIMENTAL arm. conditions = Infection. intervention 이름은 "Benzylpenicillin", otherNames에 cloxacillin·piperacillin-tazobactam·vancomycin. 설명에 적응증 예시로 bacteremia, osteomyelitis, septic arthritis 등.
- 체크: 1 O · **2 ?** (septic arthritis는 설명의 예시일 뿐 conditions·포함 기준에 없음) · **3 ?** (어느 질병 환자가 cloxacillin을 받는지 확인 안 됨) · 4 O.
- cutoff 이전: NCT04141787 (시작 2019-07-11 ACTUAL)은 ceftriaxone이 시험약이고 cloxacillin은 "usual antibiotics" ACTIVE_COMPARATOR arm에만 있음. PMID 619055 (1978 J Pediatr) pyogenic arthritis 소아 21명에서 cloxacillin 등 경구 항생제의 synovial fluid 농도 연구. PMID 32988822 (2020 AAC) MSSA bone and joint infection 11명 randomized crossover PK (septic arthritis 환자 포함 여부 확인 안 됨). 효능 시험 아님.
- 판정: test **약함** (D_multi) · prior **F** · confidence low.


## T035 Pentostatin – aplastic anemia
- test 근거: NCT05757310 (등록 2023-01-10, 시작 2024-11-15 ACTUAL, RECRUITING, Phase 1). Severe aplastic anemia에서 COH-MC-17 전처치(cyclophosphamide, pentostatin, ATG) + CD4+ T-cell 제거 haploHCT.
- 체크: 1 O · 2 O · 3 X (pentostatin은 이식 전처치 구성 약) · 4 O.
- cutoff 이전 근거: CT.gov 0건. PubMed 2건은 hairy cell leukemia 증례(2006, 2015).
- 판정: 오류 (F_cond) / −.


## T036 Torasemide – overactive bladder (disease)
- test 근거: NCT06206512 (등록 2024-01-04, 시작 2024-06-15 ACTUAL, COMPLETED, 실제 24명, Phase 2). Furosemide 복용 중인 CHF 환자 중 OAB 증상이 있는 사람에게 ER torsemide vs IR torsemide 교차 비교. conditions: Heart Failure, Overactive Bladder, Incontinence. primary outcome은 HRQoL.
- 체크: 1 O · 2 ? (OAB는 conditions·포함 기준에 있으나, diuretic 치료 중 생긴 증상 수준이고 약은 heart failure 치료제) · 3 O (ER torsemide가 실험군) · 4 O (결과 미게시).
- cutoff 이전 근거: CT.gov·PubMed 0건.
- 판정: 약함 (A_comorbid) / C. 약이 OAB를 치료한다기보다 diuretic 제형 변경으로 OAB 증상을 줄이는 시험이라 사람 판단 필요.


## T037 Trimetazidine – stroke disorder
- test 근거: NCT06656442 "The Effect of Trimetazidine on the Clinical Outcome of Acute Ischemic Stroke Patients". Phase 3, 시작 2024-09-01 (ACTUAL), COMPLETED 60명.
- arm 유형은 ACTIVE_COMPARATOR로 표기돼 있다. 하지만 대조군은 SOC 단독(NO_INTERVENTION)이고 제목도 trimetazidine 효과를 본다. 그래서 trimetazidine을 시험 약으로 봤다. 벤치마크 comparator=True 표시와는 다르게 판단했다.
- 체크: 1 O · 2 O (AIS는 stroke의 하위 유형) · 3 O · 4 O.
- cutoff 이전: CT.gov에서 trimetazidine×stroke/cerebral 0건. PubMed의 stroke·cerebral ischemia 검색 결과는 심장(CABG·PCI·HF) 연구뿐이다.
- 판정: 타당 / C, med.


## T038 Cholecalciferol – plasma cell myeloma

- test 근거: NCT05846880 (등록 2023-02-08, 시작 2024-12-01 ACTUAL, RECRUITING, Early Phase 1, 100명 예정). ASCT 받는 MM 환자에서 maintenance vitamin D3 (EXPERIMENTAL) vs 결핍 교정 후 중단. 두 arm 모두 lenalidomide. primary는 ASCT 120일 뒤 lymphocyte subset, 그 밖에 ORR·MRD.
- 체크: 1 O · 2 O · 3 O (maintenance cholecalciferol이 시험 요인) · 4 O. 두 arm 모두 결핍 교정용 cholecalciferol을 먼저 받으므로 결핍 치료(동반 상태)로 볼 여지는 있음.
- cutoff 이전 근거: NCT00171925 (등록 2005-09-13, 시작 2000-08, TERMINATED)은 zoledronic acid arm에 calcium/vitamin D를 함께 준 것으로 vitamin D가 시험 요인 아님. PubMed 'vitamin D AND multiple myeloma' 임상시험 7건 중 PMID 6989479 (Cancer 1980)은 sodium fluoride·calcium·vitamin D의 골격 효과, PMID 31713184는 calcitriol(다른 약). MM 치료로 cholecalciferol을 시험한 근거는 찾지 못함.
- 판정: test 타당 · prior C.


## T039 Valsartan – intracerebral hemorrhage
- test 근거: NCT07458880 (등록 2026-03-04, 시작 2026-03-01 ACTUAL, RECRUITING). 자발성 ICH 1주 이내, TRICH score ≥ 3 환자에서 amlodipine + valsartan + HCTZ 3제 vs NO_INTERVENTION. primary outcome = "Hypertension Control".
- 체크: 1 O · **2 X** (ICH 환자의 hypertension 조절. 동반 질환 관리) · 3 O (arm 표기는 ACTIVE_COMPARATOR지만 대조군이 무처치라 실제 시험약) · 4 O.
- cutoff 이전: CT.gov·PubMed에서 찾지 못함 (PubMed 4건은 VALIANT 2차 분석·시판 후 조사·동물 실험 등).
- 판정: test **오류** (A_comorbid) · prior **−** · confidence med. ICH 후 혈압 관리를 ICH 치료로 볼지는 팀 판단 필요.


## T040 Ferulic acid – periodontitis

- test 근거: NCT07404072 (등록 2025-12-21, 시작 2025-05-16 ACTUAL, ACTIVE_NOT_RECRUITING, Phase 1/2). periodontitis에 scaling + 국소 ferulic acid vs placebo vs scaling only. 제목이 'Evaluation of Locally Applied Ferulic Acid as Adjunct'.
- 체크: 1 O · 2 O · 3 O (arm 유형은 ACTIVE_COMPARATOR지만 'Drug Group'이고 placebo 군이 따로 있음) · 4 O.
- cutoff 이전 근거: CT.gov 0건. PubMed 1건(PMID 16886613, 2006)은 BHA dimer 세포 실험으로 관련 없음.
- 판정: test 타당 · prior C.


## T041 Curcumin – malignant glioma
- test 근거: NCT05768919. newly diagnosed HGG(WHO grade III/IV)에 liposomal curcumin + RT + temozolomide를 쓰는 Phase 1/2. 시작 2023-03-03 (ACTUAL). arm 이름이 "Treatment Period"라 '*' 표시가 없지만 중재는 LC(liposomal curcumin)다.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: NCT01712542(등록 2012-10-20, 시작 2012-10)는 CT.gov에 OBSERVATIONAL로 등록돼 있고, primary outcome은 종양 내 curcumin 농도다. 같은 연구로 보이는 PMID 27340742(Nutr Cancer 2016, pubtype Clinical Trial)에서는 GBM 환자 13명이 수술 전 4일 동안 micellar curcuminoids를 먹었고, 종양 내 농도와 내약성을 측정했다. 치료 목적 시험은 아니다. CT.gov 검색에서 curcumin×glioma 치료 시험은 0건.
- 판정: 타당 / F (GBM 환자 PK 연구를 A로 셀지 사람 판단 필요), med.


## T042 Thiotepa – mature T-cell and NK-cell non-Hodgkin lymphoma
- test 근거: NCT06468267 (등록 2024-06-11, 시작 2024-07-15 ACTUAL, Phase 2, UNKNOWN). R/R PTCL에서 allo-HSCT용 reduced intensity conditioning(thiotepa + busulfan + fludarabine + cytarabine) 단일군.
- 체크: 1 O · 2 O (PTCL은 노드 하위 유형) · **3 X** (이식 전처치) · 4 O. 단 이 시험은 conditioning regimen 자체를 평가하는 시험임.
- cutoff 이전 근거: PMID 7920214 (*Leuk Lymphoma* 1994) 소아 PTCL에서 thiotepa·VP-16·TBI 기반 고용량 요법 후 이식 경험. pubtype은 Clinical Trial Phase I/II이나 초록은 기관 경험 정리라 설계 확인 안 됨. 역할도 conditioning. CT.gov 약한 hit는 모두 여러 혈액암 이식 시험.
- 판정: ~~오류 (F_cond) / F (med)~~ → **12/07 수정: 타당 / F (med)**. 프로토콜 R6 K9 "악성 질환(암)의 이식 전처치는 그 암의 근거로 인정"에 따라 3번 O. CT.gov 기록(2026-12-07 재조회)에서 단일 EXPERIMENTAL arm, 시작 2024-07-15 ACTUAL 확인.


## T043 Ozanimod – Alzheimer disease
- test 근거: NCT06862960 (등록 2025-03-05, 시작 2025-08-13 ACTUAL, RECRUITING, Phase 2). moderate AD에서 기존 치료 + ozanimod (EXPERIMENTAL) vs 기존 치료.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: CT.gov 검색 0건. PubMed 1건(PMID 26702336)은 MS 신약 review.
- 판정: test **타당** (ok) · prior **C** · confidence high.


## T044 Memantine – hepatocellular carcinoma
- test 근거: NCT06007846 (등록 2023-07-26, 시작 2023-07-31 ACTUAL, RECRUITING, Phase 2/3) Child-Pugh ≥ B7 cirrhosis + HCC에 memantine 단독. NCT06789757 (시작 2025-02-25 ACTUAL) atezolizumab + bevacizumab + memantine.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: CT.gov·PubMed에서 찾지 못함 (재검색 1건 PMID 29030124는 glioma 가설 review).
- 판정: test **타당** (ok) · prior **C** · confidence high.


## T045 Nicorandil – type 2 diabetes mellitus
- test 근거: NCT06423729. 비만 T2DM 환자에서 sulfonylurea 단독과 sulfonylurea+nicorandil을 비교한다(nicorandil arm EXPERIMENTAL). Phase 2, 시작 2023-11-01 (ACTUAL), COMPLETED 46명.
- NCT06430125는 T2DM 환자의 신장 보호(PREVENTION)가 목적이고 nicorandil arm은 ACTIVE_COMPARATOR로 표기돼 있다. 보조 근거다.
- 체크 (NCT06423729): 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: CT.gov NCT02328521(2014-12)은 unstable angina+DM 환자의 neointima를 봐서 동반 질환 대상이다. PubMed PMID 25174952(J Interv Cardiol 2014, RCT)는 PCI를 받는 diabetic 환자의 심근 보호를 봐서 역시 동반 질환이다. T2DM 자체를 치료하는 근거는 찾지 못했다.
- 판정: 타당 / C, high.


## T046 Droxidopa – acute kidney failure
- test 근거: NCT06937307 (등록 2025-04-15, 시작 2025-05-27 ACTUAL, RECRUITING, Phase 2). Decompensated cirrhosis + AKI 입원 환자에 droxidopa vs placebo (MAP 상승 목적).
- 체크: 1 O · 2 O (cirrhosis 환자의 AKI 자체가 치료 대상, 노드의 하위 상황) · 3 O · 4 O.
- cutoff 이전 근거: CT.gov(droxidopa + hepatorenal/AKI) 0건. PubMed는 rat 연구(PMID 24517276, 2015)와 review만.
- 판정: 타당 / C.


## T047 Dalfampridine – major depressive disorder
- test 근거: NCT06751784 (등록 2024-12-20, 시작 2025-05-22 ACTUAL, Phase 2). mild–moderate major depressive episode 환자에서 fampridine SR vs placebo crossover. purpose **BASIC_SCIENCE**, 1차 결과 high-load working memory. 약 arm은 ACTIVE_COMPARATOR 표기이나 설명에 "Experimental: Fampridin SR".
- 체크: **1 ?** (중재 시험이지만 목적이 BASIC_SCIENCE) · 2 O (포함 기준 major depressive episode) · 3 O · 4 O.
- cutoff 이전 근거: MDD 대상 근거 찾지 못함. PMID 29464379 (2018 RCT)·NCT03164018 (관찰)은 multiple sclerosis 환자의 depression 지표.
- 판정: 약함 / C (low). 질병이 증상(working memory) 수준으로만 맞고 목적도 BASIC_SCIENCE.


## T048 Venetoclax – acute promyelocytic leukemia
- test 근거: NCT05881265. ATRA·arsenic 저항 APL에 chidamide+venetoclax를 쓰는 Phase 2. 시작 2023-05-15 (ACTUAL). NCT07187505(hyperleukocytosis APL에 VEN+ATRA+ATO, 2025-07-01 ACTUAL)도 해당한다.
- 근거 시험 가운데 NCT06643962는 포함 기준이 "AML, except for the APL subtype"이라 다른 질병이다.
- 체크 (NCT05881265): 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: CT.gov 0건. PubMed case report PMID 34290987(Front Oncol, CNS relapse APL에 venetoclax)은 epub이 2021-07-05라 cutoff 이후다. 나머지 4건은 guideline, review, 세포 연구다.
- 판정: 타당 / C, high.


## T049 Nebivolol – breast cancer
- test 근거: NCT07233499 (등록 2025-11-06, 시작 2025-01-01 ACTUAL, RECRUITING, Phase 2). HER2-positive breast cancer 환자의 trastuzumab cardiotoxicity 예방 목적 nebivolol vs 무처치.
- 체크: 1 O · 2 X (치료 대상은 심독성, 즉 합병증) · 3 O · 4 O.
- cutoff 이전 근거: NCT05728632 (시작 2019-01-01, 등록 2023-01-25)와 PMID 22727976 (2013 RCT), PMID 30038521 (2018) 모두 anthracycline cardiotoxicity 예방이라 breast cancer 치료 근거가 아님.
- 판정: 오류 (A_comorbid) / −.


## T050 Metformin – bronchopulmonary dysplasia
- test 근거: NCT07120971 "Phase 0/Phase 1 Trial of Metformin for Premature Infants With BPD". 시작 2025-12-19 (ACTUAL), RECRUITING. Phase 0은 BPD로 진단된 영아, Phase 1은 7일째 호흡 보조가 필요한 조산아가 대상이다.
- primaryPurpose가 BASIC_SCIENCE이고, primary outcome은 내약성·이상반응·대사성 산증이다.
- 체크: 1 ? (치료·예방 목적 표기가 아님) · 2 O · 3 O · 4 O.
- cutoff 이전: CT.gov 0건. PubMed 3건(PMID 26047641, 33194016, 32959498)은 모두 신생 설치류 hyperoxia 동물 연구다.
- 판정: 약함 (purpose 표기 때문) / C, med.


## T051 Vancomycin – heart failure
- test 근거: NCT07490054 (등록 2026-03-18, 시작 2025-10-20 ACTUAL, Phase 1). chronic heart failure에서 intestinal microbiota transplantation(MTP-101-C). vancomycin 250 mg bid + neomycin 7일은 IMT 전 "Antibiotic preconditioning".
- 체크: 1 O · 2 O · **3 X** (시험 대상은 IMT, vancomycin은 전처치 역할) · 4 O.
- cutoff 이전 근거: CT.gov 0건. PubMed hit는 endocarditis 증례·review로 heart failure 치료 근거 아님.
- 판정: 오류 (F_cond) / − (med).


## T052 Filgotinib – spondyloarthropathy
- test 근거: NCT05785611 (등록 2023-03-14, 시작 2023-04-05 ACTUAL, ACTIVE_NOT_RECRUITING, 실제 495명, Phase 3). Active axSpA(Study A r-axSpA, Study B nr-axSpA)에 filgotinib vs placebo.
- 체크: 1 O · 2 O (axSpA는 spondyloarthropathy의 하위 유형) · 3 O · 4 O.
- cutoff 이전 근거: NCT03117270 (TORTUGA, ankylosing spondylitis, Phase 2, 시작 2017-03-07 ACTUAL, 등록 2017-03-30, COMPLETED). NCT03926195 (시작 2019-05-28, conditions에 nr-axSpA 포함, semen parameter 평가 시험). PsA 시험(NCT03101670 등)도 있음. ankylosing spondylitis 노드는 이미 train.
- 판정: 타당 / A (cutoff 이전에 AS·nr-axSpA 둘 다 시험됨).


## T053 Esmolol – brain edema
- test 근거: NCT06863571 (등록 2025-03-03, 시작 2025-04-12 ACTUAL, RECRUITING, Phase 3). 대형 MCA 경색 환자에서 "PPA" cocktail 5일 vs 표준 치료. arm 설명: "terazosin or urapidil, and propranolol or esmolol". primary outcome = Cerebral Edema at 5–7 Days.
- 체크: 1 O · 2 O (conditions는 Ischemic Stroke만이지만 제목·primary outcome이 cerebral edema) · 3 O (실험군 중재에 포함. 다만 propranolol 대신 선택하는 약이라 실제 투여 여부는 확인 안 됨, 결과 미게시) · 4 O.
- cutoff 이전: CT.gov 검색 0건. PubMed 재검색 5건은 review·증례·동물 연구로 관련 시험 없음.
- 판정: test **타당** (ok) · prior **C** · confidence med.


## T054 Rifaximin – vascular dementia
- test 근거: NCT06718686 RIDE (등록 2024-12-02, 시작 2024-12-30 ACTUAL, Phase 1/2). probable AD 또는 VaD(mild–moderate)에서 rifaximin SSD vs placebo crossover. conditions에 Dementia Associated With Cerebrovascular Disease.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전 근거: CT.gov NCT03856359 (등록 2019-01-31, 시작 2019-04-09, COMPLETED)는 probable Alzheimer's disease만 대상이라 다른 질병. PubMed count 0.
- 판정: 타당 / C (high).


## T055 Paclitaxel – glioma
- test 근거: NCT06818331 (등록 2025-02-05, 시작 2025-02-10 ACTUAL, Phase 2). 수술 후 재발 WHO grade IV glioma에서 paclitaxel + 특정 모드 electroacupuncture(BBB 투과) 단일군.
- 체크: 1 O · 2 O (conditions Glioma) · 3 O · 4 O.
- cutoff 이전 근거: PMID 18787350 (*Onkologie* 2008, RCT, malignant cerebral glioma에서 weekly paclitaxel 동시 항암방사선). NCT00479765 (등록 2007-05-24, 시작 2007-03, TERMINATED, 결과 STARTED 4명) recurrent glioma에 OncoGel(paclitaxel). NCT04528680 (시작 2020-10-29 ACTUAL) recurrent glioblastoma에 albumin-bound paclitaxel.
- 판정: 타당 / A (high).


## T056 Ropivacaine – neurocirculatory asthenia
- test 근거: NCT06953661 (등록 2025-04-22, 시작 2025-10-16 ACTUAL). POTS 환자에서 ropivacaine 0.5% stellate ganglion block vs sham.
- 체크: 1 O · 2 O (노드 MONDO 0001315. 로컬 OT disease 파일에서 MONDO_0001315 이름은 orthostatic intolerance, exact synonym에 POTS·postural tachycardia syndrome·neurocirculatory asthenia 포함) · 3 O (block 자체가 POTS 치료, 수술 마취 아님) · 4 O.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함 (PubMed count 0).
- 판정: 타당 / C (med). 벤치마크에 별도 노드 "postural orthostatic tachycardia syndrome"(MONDO 11479, NET deficiency형)도 있음.


## T057 Vinblastine – glioma
- test 근거: NCT06666348 (등록 2024-10-09, 시작 2026-01-12 ACTUAL, RECRUITING, Phase 1/2). MAPK 활성 pediatric low-grade glioma에 mirdametinib + IV vinblastine. arm 중재 목록에는 mirdametinib만 있으나 arm 이름·제목·중재 설명에 vinblastine 병용 명시.
- 체크: 1 O · 2 O (LGG는 glioma의 하위 유형) · 3 O · 4 O.
- cutoff 이전 근거: NCT00213278 (recurrent/refractory pediatric LGG, vinblastine 단독 Phase 2, 시작 2002-01, 등록 2005-09-13, COMPLETED). PMID 27573663 (J Clin Oncol 2016, Phase II, chemotherapy-naive pediatric LGG). low grade glioma 노드는 이미 train.
- 판정: 타당 / B (cutoff 이전 근거와 test 모두 LGG).


## T058 Abiraterone – triple-negative breast carcinoma
- test 근거: NCT06769425. HS-10502 병용 solid tumor basket Phase 1. NHA(novel hormonal agent)는 Cohort 1(advanced prostate cancer)에만 있다. HER2-negative breast cancer는 Cohort 3에서 HS-10502+apatinib을 받는다. 기록에 abiraterone이라는 이름은 없다.
- 체크: 1 O · 2 O (conditions에 TNBC) · 3 X (교차 조합) · 4 O.
- cutoff 이전: NCT01842321(등록 2013-04-24, 시작 2013-07 ACTUAL, Phase 2, COMPLETED 34명)은 ER-·PR-·HER2-·AR+ 진행성 유방암, 즉 AR+ TNBC에 abiraterone+prednisone을 EXPERIMENTAL로 준 시험이다. 결과 논문은 PMID 27052658(Ann Oncol 2016, Phase II)이다. dossier strong hit 2건(NCT01884285, NCT04726332)은 다른 약의 시험이라 근거로 쓰지 않았다.
- 판정: 오류 (D_cross) / A, high.


## T059 Sulfasalazine – colorectal cancer
- test 근거: NCT06134388 (등록 2023-11-05, 시작 2023-09-01 ACTUAL, UNKNOWN, Phase 3). stage IV CRC에서 FOLFOX + sulfasalazine vs FOLFOX만(NO_INTERVENTION).
- 체크: 1 O · 2 O · 3 O (arm 표기 ACTIVE_COMPARATOR는 부정확. 제목도 sulfasalazine의 효능 평가) · 4 O.
- cutoff 이전: CT.gov 검색 0건. PubMed 24건 중 임상시험 유형 0건, pubtype 필터 재검색 1건(PMID 16099600)은 prostate cancer RT 중 balsalazide.
- 판정: test **타당** (ok) · prior **C** · confidence med. 벤치마크 comparator=True 플래그는 arm 표기 때문으로 보이며 실제 역할과 다름.


## T060 Curcumin – lupus nephritis
- test 근거: NCT05714670. 소아 active LN에서 표준 치료에 curcumin 1000 mg/일을 3개월 더한다(EXPERIMENTAL). Phase 2, 시작 2023-04-01 (ACTUAL), COMPLETED 72명.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: PMID 21742514(J Ren Nutr 2012 Jan, epub 2011-07-13)는 randomized placebo-controlled 연구다. biopsy-proven relapsing/refractory LN 24명에게 turmeric 500 mg 캡슐(curcumin 22.1 mg 함유)을 하루 3회, 3개월 줬고 proteinuria·hematuria·SBP가 줄었다. CT.gov에는 LN 대상 시험이 없다(SLE 대상 NCT03953261 2019는 있음).
- 판정: 타당 / A, med (cutoff 이전 RCT의 제제가 순수 curcumin이 아니라 turmeric).


## T061 Tofacitinib – Takayasu arteritis
- test 근거: NCT05749666 (등록 2023-02-19, 시작 2023-01-20 ACTUAL, UNKNOWN, Phase 3). Active Takayasu arteritis에 tofacitinib vs prednisolone 이중맹검.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전 근거: NCT04299971 (tofacitinib vs methotrexate, mild–moderate Takayasu arteritis, Phase 4, 시작 2020-03-01 ACTUAL, 등록 2020-03-05). tofacitinib은 EXPERIMENTAL arm. PubMed는 증례·서신(2020)만.
- 판정: 타당 / A.


## T062 Dexamethasone – postherpetic neuralgia
- test 근거: NCT07344246 (등록 2026-01-07, 시작 2026-09-01 ESTIMATED, NOT_YET_RECRUITING). Trigeminal 부위 acute/subacute herpes zoster 환자에서 PHN 예방 목적 IV dexamethasone palmitate 4 mg·8 mg vs 무처치.
- 체크: 1 O · 2 O (제목이 PHN 예방) · 3 O (dexamethasone palmitate, dexamethasone ester로 봄) · 4 ? (시작 안 함).
- cutoff 이전 근거: NCT03995563 (HZ 발병 1개월 이상 PHN 환자, epidural dexamethasone + ropivacaine vs ropivacaine, Phase 4, 시작 2019-05-15 ACTUAL, 등록 2019-06-21; dexamethasone arm이 ACTIVE_COMPARATOR로 표기됐지만 비교 대상은 ropivacaine 단독 PLACEBO_COMPARATOR). PMID 32714084 (Int J Med Sci 2020, RCT, 급성기 이후 zoster-associated pain에 epidural dexamethasone).
- 판정: 약함 (H_planned) / A.


## T063 Febuxostat – non-small cell lung carcinoma (disease)
- test 근거: NCT07485452 (등록 2026-01-15, 시작 2026-06 ESTIMATED, RECRUITING, Phase 2, 7명 예정). EGFR-mutant NSCLC 환자에 osimertinib + ABCG2 억제제 febuxostat 병용, primary outcome은 osimertinib CSF:plasma 비율.
- 체크: 1 O · 2 O · 3 X (febuxostat은 osimertinib 뇌 침투를 높이는 약물상호작용 용도) · 4 ? (시작일 ESTIMATED).
- cutoff 이전 근거: CT.gov 0건. PubMed 1건(PMID 32154046, 2020)은 A549 세포 연구이고 retracted.
- 판정: 오류 (F_role, 시작 전이기도 함) / −.


## T064 Carvedilol – hepatocellular carcinoma
- test 근거: NCT07350070. cirrhotic portal hypertension이 있는 unresectable HCC에서 TACE+tislelizumab+lenvatinib에 carvedilol을 더한다. NOT_YET_RECRUITING, 시작 2025-12-31 ESTIMATED.
- 체크: 1 O · 2 O · 3 O (추가하는 시험 약. 다만 portal hypertension 관리 목적일 수 있음) · 4 ? (계획).
- cutoff 이전: CT.gov NCT01659346은 WITHDRAWN이고 HCC+PVT 환자의 variceal bleeding 예방이 목적이다. NCT06233708은 2024년에 등록됐고 NSBB와 재발의 연관을 본다. PubMed 4건에는 임상시험이 없다.
- 판정: 약함 (H_planned) / C, high.


## T065 Ceftazidime – meningitis (disease)
- test 근거: NCT07431307 (등록 2026-02-17, 시작 2026-07 ESTIMATED, NOT_YET_RECRUITING, Phase 2). VABP·HABP·BSI·bacterial meningitis·ventriculitis에서 BV100 + polymyxin B + ceftazidime/avibactam(Part A Group 1, EXPERIMENTAL).
- 체크: 1 O · 2 O (bacterial meningitis는 하위 유형) · 3 O (한 EXPERIMENTAL 조합의 구성 약) · **4 ?** (계획).
- cutoff 이전 근거: PMID 3895918 (*Am J Med* 1985, RCT, 1개월 이상 소아 meningitis에 ceftazidime), PMID 3523457 (*Pediatr Infect Dis* 1986, RCT, ceftazidime vs standard therapy in pediatric meningitis). FDA label(openFDA)에 meningitis 적응증 문구 있으나 그 적응증 승인 날짜는 확인 안 됨.
- 판정: 약함 (H_planned) / B (med). cutoff 이전·test 모두 bacterial meningitis이고 그 하위 노드는 벤치마크 train.


## T066 Diacerein – fatty liver disease
- test 근거: NCT07199933 (등록 2025-09-08, 시작 2025-10-01 ESTIMATED, NOT_YET_RECRUITING). MASLD 성인에서 diacerein vs placebo.
- 체크: 1 O · 2 O · 3 O · **4 ?** (시작 안 함).
- cutoff 이전: NCT02242149 (등록 2014-09-14, 시작 2014-10-14 ACTUAL, COMPLETED, Phase 3, 84명) T2D + liver steatosis(초음파·Fibroscan)에서 diacerein vs placebo. PMID 30687994 (2019 Diabetes Obes Metab, RCT, T2D + NAFLD).
- 판정: test **약함** (H_planned) · prior **A** · confidence high.


## T067 Vinorelbine – pleural mesothelioma
- test 근거: NCT06875076. pretreated MPM에 ivonescimab + pemetrexed/gemcitabine/vinorelbine. 상태는 RECRUITING이지만 시작일 2025-03-08이 ESTIMATED다. NCT06416930(cadonilimab + gemcitabine/vinorelbine/pemetrexed)은 NOT_YET_RECRUITING, 2024-06-20 ESTIMATED.
- 체크: 1 O · 2 O · 3 O (항암제 3개 중 택1이라 vinorelbine 배정 여부는 확인 안 됨) · 4 ?.
- cutoff 이전: NCT00272558(등록 2006-01-03, 시작 2004-09, COMPLETED, Phase 2)은 MPM에 carboplatin+vinorelbine을 쓴 시험이다. 벤치마크에서도 하위 노드 malignant pleural mesothelioma가 이미 train이다. test 시험도 MPM 환자를 받는다.
- 판정: 약함 (H_planned) / B, med. MPM과 pleural mesothelioma는 사실상 같은 질병이라 A로 볼 수도 있다.


## T068 Acetylsalicylic acid – sudden sensorineural hearing loss
- test 근거: NCT07113158 (등록 2024-10-28, 시작 2026-04-01 ESTIMATED, NOT_YET_RECRUITING, Phase 3). unilateral SSNHL에서 aspirin + folic acid + 표준 스테로이드 vs placebo + 표준 치료.
- 체크: 1 O · 2 O · 3 O · **4 ?** (시작 안 함).
- cutoff 이전: CT.gov 검색 0건. PMID 3137190 (1988 HNO, 독일어) 급성 내이 질환 60명(sudden deafness 34명)에 ASA + meclofenoxate 투여, 대조군 없이 과거 보고와 비교. 나머지 PubMed 결과는 증례·review.
- 판정: test **약함** (H_planned) · prior **D** · confidence med.


## T069 Baricitinib – Hyper-IgE recurrent infection syndrome 1
- test 근거: NCT07262983 (등록 2025-12-03, 상태 RECRUITING이나 시작 2026-12-08 ESTIMATED, Phase 1). STAT3 변이 HIES(Job syndrome) 중 lupus-like disease·atopic dermatitis 동반 환자에 baricitinib.
- 체크: 1 O · 2 O · 3 O · **4 ?** (시작 ESTIMATED).
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함 (PubMed count 0).
- 판정: 약함 (H_planned) / C (high).


## T070 Pemigatinib – bile duct cancer

- test 근거: NCT06653777 (등록 2024-10-21, 시작 2025-03-27 ACTUAL, RECRUITING, Phase 2, 40명 예정). FGFR1-3 변이 재발·전이 고형암 단일 arm. conditions는 'Solid Tumor, Miscellaneous'뿐. 제외 기준 3: 승인 적응증에 해당하는 cholangiocarcinoma(FGFR2 fusion·FGFR mutation)는 제외, FGFR1·3 fusion은 가능. bile duct는 요약의 배경 설명에만 나옴.
- 체크: 1 O · 2 ? (bile duct cancer 환자가 일부만 들어갈 수 있고 실제 등록은 확인 안 됨) · 3 O · 4 O.
- cutoff 이전 근거: NCT02924376 (cholangiocarcinoma, 시작 2017-01-16 ACTUAL, COMPLETED), NCT03656536 (Phase 3, 시작 2019-06-03 ACTUAL), NCT04256980 (시작 2020-03-03). openFDA PEMAZYRE 라벨 적응증 cholangiocarcinoma(승인 날짜는 dossier에서 확인 안 됨). 벤치마크 train 하위 노드 cholangiocarcinoma.
- 판정: test 약함 (D_multi) · prior A.


## T071 Montelukast – colorectal cancer
- test 근거: NCT06887673 (등록 2025-02-25, 시작 2025-03 ESTIMATED, NOT_YET_RECRUITING, Early Phase 1). colorectal·sarcoma·brain tumor·endometrial·ovarian cancer 수술 전 2주 montelukast(Arm 4·5) 등 7개 arm. arm은 암 종류별로 나뉘지 않음.
- 체크: 1 O · 2 O · 3 O (arm 배정이 암 종류로 제한되지 않음. CRC 환자의 실제 배정은 확인 안 됨) · **4 ?**.
- cutoff 이전 근거: PMID 32807113 (*BMC Cancer* 2020, nonrandomized controlled trial protocol) — polypectomy 예정 환자의 rectal aberrant crypt foci에 montelukast 8주. CRC 환자 대상이 아닌 chemoprevention 대리 지표 시험이고 결과는 확인 안 됨. CT.gov 0건.
- 판정: 약함 (H_planned, D_multi) / F (low).


## T072 Dalfampridine – injury

- test 근거: NCT06333171 (등록 2024-03-20, 시작 2025-09 ESTIMATED, status RECRUITING, Phase 2, 150명 예정). 피부 punch biopsy 상처 치유에 4-aminopyridine (dalfampridine) 10 mg bid vs placebo. conditions에 'Wounds and Injuries'.
- 체크: 1 O · 2 O (wound는 injury 하위 유형) · 3 O (arm 표기는 ACTIVE_COMPARATOR지만 placebo 대비 시험 약) · 4 ? (현재 기록도 start ESTIMATED).
- cutoff 이전 근거: spinal cord injury 시험 NCT00041717 (시작 2002-07, Phase 3, SCI spasticity), NCT01621113 (시작 2012-06, SCI locomotor training 병용). NCT03701581 (등록 2017-10-25, 시작 2021-06-05 ACTUAL)은 prostatectomy 후 nerve injury. 모두 피부 상처가 아닌 다른 하위 유형.
- 판정: test 약함 (H_planned) · prior A (노드 하위 유형 SCI 환자 대상; test 하위 유형과는 다름).


## T073 Lidocaine – colon carcinoma

- test 근거: NCT06923787 (등록 2025-04-04, 시작 2026-02-03 ACTUAL, RECRUITING, Phase 2). 복강경 colon resection 환자에서 수술 중 IV lidocaine vs placebo. primary = 'Difference in opioid use in 24 hours after surgery'. 제목에 immune response도 있음.
- 체크: 1 O · 2 X (대상은 수술 마취·진통, colon cancer 치료 아님) · 3 X (마취·진통 역할) · 4 O.
- cutoff 이전 근거: 같은 수술 중 lidocaine 시험 NCT01155440 (시작 2009-06), NCT00982618 (시작 2009-07), NCT01841294 (NK activity, 시작 2012-01) 등. 모두 수술 회복·면역 지표 연구로 colon cancer 치료 근거 아님. PubMed는 세포 실험과 수술 후 통증 RCT(PMID 24030782, 2014).
- 판정: test 오류 (E_periop) · prior − (같은 맥락은 cutoff 이전에도 있었음). 자동 코드 E_weak와 방향은 같음.


## T074 Gemcitabine – diabetes mellitus (disease)

- test 근거: NCT07272109 (등록 2025-11-26, 시작 2026-01-01 ESTIMATED, NOT_YET_RECRUITING, Phase 3). 전이성 pancreatic cancer + DM 환자에서 active anti-diabetic 관리 vs regular 관리. 두 arm 모두 nab-paclitaxel + gemcitabine.
- 체크: 1 O · 2 O (포함 기준에 DM) · 3 X (gemcitabine은 모든 arm 공통 배경) · 4 ? (계획).
- cutoff 이전 근거: CT.gov 0건. PubMed 29건은 pancreatic cancer 리뷰 등으로 gemcitabine의 DM 치료 근거 없음.
- 판정: test 오류 (F_bg, 계획 시험이기도 함) · prior −. 자동 코드는 H_planned만 있었음.


## T075 Montelukast – sarcoma
- test 근거: NCT06887673 (T071과 같은 시험, NOT_YET_RECRUITING, 시작 ESTIMATED).
- 체크: 1 O · 2 O (conditions Sarcoma) · 3 O (sarcoma 환자의 montelukast arm 배정 확인 안 됨) · **4 ?**.
- cutoff 이전 근거: PMID 24400347 (*Int J STD AIDS* 2013, case report) — IRIS Kaposi sarcoma 간 침범 환자에 montelukast 추가 후 경과 변화. PMID 12546343은 methotrexate desensitization 증례로 sarcoma 치료 아님. CT.gov 0건.
- 판정: 약함 (H_planned, D_multi) / D (low).


## T076 Levamlodipine – hypertension
- test 근거: NCT06771245 (등록 2025-01-08, 시작 2025-01-24 ESTIMATED, NOT_YET_RECRUITING, Phase 3). Essential hypertension에 valsartan/levamlodipine 복합제(SYH9056) vs 각 단일제.
- 체크: 1 O · 2 O (essential hypertension은 하위 유형) · 3 O (복합제 성분) · 4 ? (아직 모집 전).
- cutoff 이전 근거: FDA Conjupri (levamlodipine, NDA212895) 최초 승인 2019-12-19 (openFDA drugsfda), 라벨 적응증 hypertension. NCT01131546 (levamlodipine vs amlodipine maleate, essential hypertension, Phase 4, 시작 2009-12). PMID 26763851 (2016 RCT). 상위 노드 hypertensive disorder는 이미 train.
- 판정: 약함 (H_planned) / A.


## T077 Fludarabine – carcinoma
- test 근거: NCT06505551. HPV16/52+ SCC에 autologous SCG142 TCR-T 세포를 주고, 그 전에 cyclophosphamide/fludarabine을 쓴다. NOT_YET_RECRUITING, 2024-10 ESTIMATED.
- 체크: 1 O · 2 O (SCC는 carcinoma의 하위 유형) · 3 X (lymphodepletion) · 4 ? (계획).
- cutoff 이전: 확인한 NCT00073879(2003-04, RCC allo-SCT 전 fludarabine/Cy/alemtuzumab)는 이식 전처치라 3번 X다. dossier strong hit 31건 중 상위 8건도 제목상 이식·전처치다. 나머지는 확인 안 됨.
- 판정: 오류 (F_cond) / −, med.


## T078 AMG-510 – cancer
- test 근거: NCT07172919 (등록 2025-09-08, 시작 2026-01-02 ACTUAL, RECRUITING, Phase 2). Amgen 시험에서 sotorasib을 받던 KRAS G12C advanced solid tumor 환자 rollover.
- 체크: 1 O · 2 O (advanced solid tumors는 cancer의 하위개념) · 3 O · 4 O.
- cutoff 이전: NCT03600883 CodeBreaK 100 (등록 2018-06-26, 시작 2018-08-27 ACTUAL, Phase 1/2, KRAS G12C advanced solid tumors). NCT04303780 (시작 2020-06-04 ACTUAL, NSCLC Phase 3). 벤치마크에서 NSCLC·CRC 등 하위 노드가 train.
- 판정: test **타당** (ok) · prior **A** · confidence high.


## T079 Montelukast – endometrial cancer
- test 근거: NCT06887673 (등록 2025-02-25, 시작 2025-03 ESTIMATED, NOT_YET_RECRUITING, Early Phase 1). colorectal·sarcoma·brain tumor·endometrial·ovarian cancer 수술 전 2주 montelukast / SPM / almond 등 lipid mediator 연구.
- 체크: 1 O · 2 O (endometrial cancer가 conditions·포함 기준에 있음) · **3 ?** (arm이 암종별로 나뉘지 않아 endometrial 환자 배정 확인 안 됨) · **4 ?** (시작 안 함).
- cutoff 이전: CT.gov·PubMed에서 찾지 못함.
- 판정: test **약함** (H_planned, D_multi) · prior **C** · confidence med.


## T080 Ergocalciferol – Parkinson disease
- test 근거: NCT06539260. vitamin D가 낮은 PD 환자에게 vitamin D 또는 placebo를 3개월 준다. 시작 2023-01-01 (ACTUAL), COMPLETED 30명. conditions는 "Neurology; Immunology"지만 제목과 arm은 PD 환자 대상이다.
- arm 설명에 "receiving vitamin D3"라고 돼 있다. D3는 cholecalciferol이므로 ergocalciferol(D2) 매핑은 틀렸다.
- 체크: 1 O · 2 O · 3 X (약 매핑 오류) · 4 O.
- cutoff 이전: PubMed PMID 17372126(Neurology 2007 RCT, risedronate+ergocalciferol로 PD 남성의 hip fracture 예방)은 합병증 예방이고, PMID 27402945로 retraction됐다. CT.gov는 0건.
- 판정: 오류 (G_drug) / −, high. 자동 코드는 이 문제를 잡지 못했다.


## T081 Clozapine – Parkinson disease

- test 근거: NCT07085195 (등록 2025-07-15, 시작 2025-08-01 ESTIMATED, 현재도 NOT_YET_RECRUITING, Early Phase 1, 6명). idiopathic PD에 STP-001(AAV) 시상하핵 주입 후 저용량 경구 clozapine으로 chemogenetic 수용체 활성화. 단일 EXPERIMENTAL arm.
- 체크: 1 O · 2 O · 3 O (clozapine은 시험 치료의 필수 구성 요소인 actuator ligand; 항정신병 용도 아님) · 4 ? (계획).
- cutoff 이전 근거: PMID 9109903 (Neurology 1997, PD tremor, benztropine vs clozapine controlled trial), PMID 9409351 (Neurology 1997, PD tremor), PMID 14872017 (Neurology 2004, PD dyskinesia RCT). NCT00004826 (시작 1993-10)은 PD 환자의 psychosis 대상.
- 판정: test 약함 (H_planned) · prior A.


## T082 Resveratrol – periodontal disease
- test 근거: NCT06882564 (등록 2025-03-11, 시작 2025-01-05 ACTUAL, RECRUITING, Phase 3). Gingivitis로 인한 halitosis가 있는 치대생에 resveratrol mouthwash vs chlorhexidine vs placebo. conditions에 Peridontal Disease, Plaque Induced Gingival Disease 포함.
- 체크: 1 O · 2 O (gingivitis는 periodontal disease의 하위 유형. 다만 표적 증상은 halitosis) · 3 O · 4 O.
- cutoff 이전 근거: PMID 27807887 (Phytother Res 2017, RCT)과 PMID 31405706 (Diabetes Metab Syndr 2019, RCT): T2DM + chronic periodontitis 환자에 resveratrol 보충, periodontal marker 평가. CT.gov 검색 0건.
- 판정: 타당 / A.


## T083 Oxygen – diabetic nephropathy
- test 근거: NCT06959485 (등록 2025-04-28, 시작 2025-08-01 ESTIMATED, NOT_YET_RECRUITING). DKD에서 아침 공기 / non-rebreather 산소 / HBOT 2.5 ATA / 표준 치료 4군(모두 ACTIVE_COMPARATOR 표기).
- 체크: 1 O · 2 O · 3 O (산소 군이 시험군) · **4 ?** (시작 안 함).
- cutoff 이전: NCT03376282 (등록 2016-03-25, 시작 2015-09-01 ACTUAL, TERMINATED "difficulties in recruiting", 7명). 포함 기준 DKD(eGFR < 60, albuminuria, diabetic retinopathy), HBOT vs 표준 치료.
- 판정: test **약함** (H_planned) · prior **A** · confidence high. R10 #50과 같은 쌍·같은 결론.


## T084 Amlodipine – endometrial carcinoma (disease)
- test 근거: NCT06942377 (등록 2025-03-10, 시작 2025-07-15 ESTIMATED, NOT_YET_RECRUITING, Phase 2). 45세 이하 G1-2 FIGO IA endometrial adenocarcinoma 가임력 보존 치료에서 progestin regimen + amlodipine EXPERIMENTAL.
- 체크: 1 O · 2 O · 3 O · **4 ?**.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함 (PubMed count 0).
- 판정: 약함 (H_planned) / C (high).


## T085 Gemcitabine – atypical teratoid rhabdoid tumor
- test 근거: NCT07447076. 재발·진행성 ATRT platform, Arm A gemcitabine+paxalisib. Phase 2, 시작 2026-06-17 (ACTUAL), RECRUITING.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: PMID 33976041(Gan To Kagaku Ryoho 2021 Apr)은 재발·불응 MRT 4명에게 salvage GEM/DTX를 쓴 증례군이고, 그중 2명이 ATRT다. CT.gov hit NCT03434262(SJDAWN)의 gemcitabine 조합 Stratum A는 medulloblastoma G3/4와 ependymoma만 받아서 ATRT 근거가 아니다.
- 판정: 타당 / D, high.


## T086 Simvastatin – capillary hemangioma
- test 근거: NCT06273111 (등록 2024-02-15, 시작 2026-11-01 ESTIMATED, NOT_YET_RECRUITING, Early Phase 1). Superficial infantile hemangioma 영아에 5% simvastatin 연고.
- 체크: 1 O · 2 O (infantile hemangioma = capillary hemangioma로 봄) · 3 O · 4 ? (시작 안 함).
- cutoff 이전 근거: PubMed 0건. CT.gov statin + hemangioma hit 2건(NCT01764451, NCT02603328)은 cerebral cavernous malformation이라 다른 질병.
- 판정: 약함 (H_planned) / C.


## T087 Puerarin – obesity disorder

- test 근거: NCT06968208 (등록 2025-05-05, 시작 2025-08-01 ESTIMATED, 현재도 NOT_YET_RECRUITING, Phase 2, 80명 예정). BMI ≥ 30 obesity에 puerarin 75 mg vs placebo 6개월.
- 체크: 1 O · 2 O · 3 O · 4 ? (계획).
- cutoff 이전 근거: CT.gov 0건. PubMed 6건(PMID 31233515 mice 등)은 동물·세포 연구.
- 판정: test 약함 (H_planned) · prior C.


## T088 Tretinoin – laryngeal squamous cell carcinoma
- test 근거: NCT06706401. lateralised oropharynx(p16-)·larynx·hypopharynx SCC에서 standard 또는 reduced RT를 ATRA(Vesanoid) 유무와 조합한 2×2 Phase 3. 시작 2025-02-20 (ACTUAL).
- 체크: 1 O · 2 O (larynx SCC가 포함 기준에 있음) · 3 O · 4 O.
- cutoff 이전: CT.gov hit NCT00002506은 isotretinoin이라 다른 화합물이다. PubMed ATRA laryngeal carcinoma 검색에서는 PMID 12764771(1999, nude mice)과 PMID 14656567(2003, in vitro)만 나온다.
- 판정: 타당 / C, high.


## T089 Tenofovir alafenamide – hepatocellular carcinoma
- test 근거: NCT07253220 (등록 2025-11-19, 시작 2025-12-01 ESTIMATED, NOT_YET_RECRUITING). HBV-related unresectable HCC에서 면역치료 중 TAF 단독 vs ETV + TAF. primary outcome = 24개월 OS.
- 체크: 1 O · 2 O · **3 X** (TAF는 두 arm 공통. 비교 대상은 ETV 추가 여부) · **4 ?** (시작 안 함).
- cutoff 이전: NCT04290936 (등록 2020-02-27, 시작 2020-10-16 ACTUAL, UNKNOWN, Phase 4, 402명 예정) curative 치료 후 HCC 환자에서 TAF (EXPERIMENTAL) vs placebo, primary outcome = HCC recurrence.
- 판정: test **오류** (F_bg) · prior **A** (HCC 환자 대상 TAF 재발 예방 시험) · confidence med.


## T090 Levomefolic acid – type 1 diabetes mellitus
- test 근거: NCT06930144 (등록 2025-04-08, 시작 2025-04 ESTIMATED, NOT_YET_RECRUITING). 잔여 islet 기능이 있는 T1DM에 5-MTHF 보충 vs placebo.
- 체크: 1 O · 2 O · 3 O ("active folate" = 5-MTHF) · 4 ? (시작 안 함).
- cutoff 이전 근거: PubMed는 rat 연구 1건(PMID 9836532, 1998). CT.gov NCT03594240 (T1DM 소아 diabetic nephropathy, vitamin B complex, 2017)은 folate 성분 확인 안 됨. 5-MTHF 시험은 찾지 못함.
- 판정: 약함 (H_planned) / C.


## T091 Methylprednisolone – cognitive disorder
- test 근거: NCT05986422. post-COVID-19 syndrome에서 자가 보고한 cognitive deficits에 methylprednisolone과 placebo를 비교하는 Phase 2a. 시작 2023-10-01 (ACTUAL), 96명, DSMB 권고로 TERMINATED. arm 유형은 ACTIVE_COMPARATOR로 표기돼 있지만 설명은 "Tested IMP"다.
- 체크: 1 O · 2 ? (노드와 증상 수준으로만 맞음. conditions는 Post-COVID-19 Syndrome) · 3 O · 4 O.
- cutoff 이전: NCT02535039(등록 2015-05-29, 시작 2015-10, 시작일 유형 없음, UNKNOWN)는 고령 수술 환자의 postoperative cognitive dysfunction을 MP로 예방하는 시험이다. PMID 27775998(Anesthesiology 2017, SIRS RCT)은 cardiac surgery 후 delirium을 봤다. 둘 다 수술 합병증이다. NCT03340909는 prednisolone(다른 약)이다.
- 판정: 약함 (A_ot, 증상 수준 매핑) / F, low.


## T092 MRTX849 – biliary tract cancer
- test 근거: NCT06024174. KRAS G12C인 NSCLC·CRC·PDAC·BTC를 받는 basket이고, BMS-986466+adagrasib(±cetuximab)을 준다. Phase 1/2, 시작 2023-11-09 (ACTUAL). "Business objectives"로 TERMINATED.
- 게시된 결과에서 STARTED는 Part 1 DDI cohort 5명뿐이다. 이 중 BTC 환자 수는 baseline에 없어서 확인 안 됨.
- 체크: 1 O · 2 O (Part 1 포함 기준에 BTC) · 3 O · 4 O (5명 투약). 다만 BTC 환자가 투약받았는지는 확인 안 됨.
- cutoff 이전: KRYSTAL-1 NCT03785249(시작 2019-01-15)는 conditions가 Advanced/Metastatic Cancer이고 기록에 biliary라는 말이 없다. CT.gov adagrasib×biliary 0건, PubMed 0건.
- 판정: 약함 (D_multi) / C, med.


## T093 Bempedoic acid – coronary atherosclerosis

- test 근거: NCT07474649 (등록 2026-03-11, 현재 기록 시작 2026-09-14 ACTUAL, RECRUITING, Phase 3, 103명 예정). 지질저하제 무경험 coronary atherosclerosis 환자에서 bempedoic acid/ezetimibe FDC + high-intensity statin, primary는 plaque burden 변화.
- 체크: 1 O · 2 O · 3 O · 4 O (dossier의 벤치마크 값은 ESTIMATED/NOT_YET_RECRUITING이었으나 live 기록은 ACTUAL).
- cutoff 이전 근거: NCT02666664 (시작 2016-01-21), NCT02991118 (시작 2016-11-18), NCT03001076 (시작 2016-11-29, conditions에 Atherosclerosis). 모두 ASCVD·HeFH의 LDL-C 저하 시험으로 coronary atherosclerosis만 따로 대상으로 하지 않음. 벤치마크 train 상위 노드 coronary artery disease.
- 판정: test 타당 · prior F (상위 질병 ASCVD 대상 시험만 있음 → 노드와 같은 질병으로 볼지 사람 판단). 자동 코드 H_planned와 다름.


## T094 Telmisartan – Parkinson disease
- test 근거: NCT07207057. EJS ACT-PD MAMS platform Phase 3로, telmisartan은 Arm B에서 EXPERIMENTAL이다. 시작 2025-09-12 (ACTUAL), PD 환자 대상.
- 체크: 1 O · 2 O · 3 O · 4 O.
- cutoff 이전: CT.gov에서 telmisartan×parkinson 0건. PubMed 8건은 동물 연구와 review다.
- 판정: 타당 / C, high.


## T095 Montelukast – brain neoplasm

- test 근거: NCT06887673 (등록 2025-02-25, 시작 2025-03 ESTIMATED, 현재도 NOT_YET_RECRUITING, Early Phase 1, 56명 예정). colorectal, sarcoma, brain tumors, endometrial, ovarian cancer 수술 전 2주 montelukast(Arm 4, 5) 또는 SPM·almond. primary는 종양 조직 lipid mediator 양.
- 체크: 1 O · 2 O (conditions·포함 기준에 brain tumors) · 3 ? (arm이 암종별이 아니어서 brain tumor 환자가 montelukast arm에 배정되는지 확인 안 됨) · 4 ? (계획).
- cutoff 이전 근거: CT.gov 0건. PubMed 2건(PMID 28600709 glioblastoma 세포, PMID 29991719 동물)은 비임상.
- 판정: test 약함 (H_planned + D_multi) · prior C.


## T096 Thiotepa – hemoglobinopathy
- test 근거: NCT06872333. 고위험 hemoglobinopathy에 allogeneic HSCT를 하는 Phase 2, purpose=OTHER, 시작 2024-11-19 (ACTUAL). thiotepa는 Arm D(haplo/MMUD)의 ATG/Thiotepa/Cy/Flu/TBI conditioning에만 있다.
- 체크: 1 ? (purpose OTHER) · 2 O · 3 X (이식 전처치) · 4 O.
- cutoff 이전: NCT00744692(2008-10)와 NCT03513328(2018-06-15)도 모두 전처치 역할이라 3번 X다. 이 시험들은 벤치마크에 ev=False로 들어 있다. FDA TEPADINA(NDA208264, ORIG 2017-01-26)의 적응증도 class 3 beta-thalassemia allo-HSCT 전처치다.
- 판정: 오류 (F_cond) / −, high. 같은 역할의 근거가 cutoff 이전에 있는데도 2024 시험으로 test 정답이 됐다.


## T097 Thalidomide – PFAPA syndrome

- test 근거: NCT07476625 (등록 2026-03-09, 시작 2026-04-01 ESTIMATED, 현재도 NOT_YET_RECRUITING, 106명 예정). 소아 PFAPA에 thalidomide vs colchicine 12개월.
- 체크: 1 O · 2 O · 3 O · 4 ? (계획).
- cutoff 이전 근거: CT.gov 0건. PubMed PMID 17182263 (2007, 'Thalidomide for treatment of PFAPA syndrome', Case Reports·Letter).
- 판정: test 약함 (H_planned) · prior D.


## T098 Colchicine – Hashimoto thyroiditis

- test 근거: NCT07571681 (등록 2026-04-29, 시작 2026-06-15 ACTUAL, RECRUITING, Phase 2/3, 300명 예정). 새로 진단된 Hashimoto thyroiditis 또는 subacute thyroiditis에 colchicine vs prednisolone vs supportive care.
- 체크: 1 O · 2 O (conditions에 Hashimoto Thyroiditis) · 3 O · 4 O.
- cutoff 이전 근거: CT.gov 0건. PubMed 1건(PMID 34078428, 2021, T1DM + FMF 증례)은 관련 없음.
- 판정: test 타당 · prior C.


## T099 Sodium bicarbonate – malignant pancreatic neoplasm

- test 근거: NCT07504471 (등록 2026-03-20, 시작 2026-03-23 ESTIMATED, status RECRUITING, Phase 2, 50명 예정). pancreatic cancer 간전이에 5% NaHCO3 간동맥 주입 + NASOX HAIC + PD-1 inhibitor. arm 이름이 'pH-NASOX-Immune Group'이라 '*' 표시가 없지만 intervention 설명에 sodium bicarbonate가 있음.
- 체크: 1 O · 2 O · 3 O · 4 ? (현재 기록도 start ESTIMATED).
- cutoff 이전 근거: NCT01198821 'Gem-TABS in Unresectable Pancreatic Carcinoma' (시작 2010-08, COMPLETED, 8명 ACTUAL) — EXPERIMENTAL arm 'Oral sodium bicarbonate and Gemcitabine', primary는 sodium bicarbonate 안전성. PubMed PMID 32014931·32871792 (2020)은 alkalization therapy 후향 연구.
- 판정: test 약함 (H_planned) · prior A.


## T100 Gemcitabine – papillary carcinoma
- test 근거: NCT05714202 (SunRISe-3, 등록 2023-01-27, 시작 2023-03-23 ACTUAL, ACTIVE_NOT_RECRUITING, 실제 1135명, Phase 3). BCG-naive HR-NMIBC에 TAR-200(gemcitabine 방광 내 방출 장치) ± cetrelimab vs BCG. conditions는 Bladder Cancer만. 포함 기준은 high-grade Ta·T1·CIS, "papillary only disease" 환자 포함.
- 체크: 1 O · 2 ? (노드는 형태학적 papillary carcinoma 일반. 시험은 bladder cancer이고 CIS 단독 환자도 받음) · 3 O (TAR-200 = gemcitabine 제형) · 4 O.
- cutoff 이전 근거: NCT00445601 (SWOG S0337, low-grade Ta/T1 transitional cell bladder cancer TURBT 후 방광 내 gemcitabine vs placebo, Phase 3, 시작 2007-09, 등록 2007-03-07, COMPLETED). PMID 19735058 (2010, thyroid carcinoma of follicular epithelium에 paclitaxel + gemcitabine 임상시험)은 다른 하위 유형.
- 판정: 약함 (A_ot) / B. 노드 매핑 자체가 애매해서 confidence low.


## T101 Emtricitabine – obesity disorder

- test 근거: NCT07075146 (등록 2025-06-28, 시작 2025-05-05 ACTUAL, RECRUITING, Phase 3). ART-naive HIV + overweight/obesity에서 DOR/3TC/TDF (EXPERIMENTAL) vs BIC/FTC/TAF (ACTIVE_COMPARATOR, 'standard therapy').
- 체크: 1 O · 2 X (치료 대상은 HIV, obesity는 동반 상태) · 3 X (비교군에만 있음) · 4 O.
- cutoff 이전 근거: CT.gov 0건. PubMed PMID 28403619 (2017, RCT 2차 분석)은 ART 시작 후 체성분 변화와 IGF 연관으로 obesity 치료 근거 아님.
- 판정: test 오류 (F_comp, A_comorbid도 해당) · prior −.


## T102 Ketamine – coronary artery disease
- test 근거: NCT07248202. CAD·LV dysfunction 환자의 CABG 마취 유도에서 ketamine-lidocaine과 ketamine-fentanyl의 뇌 관류를 비교한다. purpose=PREVENTION, phase NA, COMPLETED 48명.
- 체크: 1 ? · 2 X (CAD는 수술 배경) · 3 X (ketamine은 두 arm 공통 마취 유도제) · 4 O.
- cutoff 이전: dossier hit NCT02113150(CABG 마취), NCT04016740(섬망), NCT04223219(수술 후 진통)는 제목상 모두 수술 중 마취·진통 역할이다. 세부 기록은 확인 안 됨.
- 판정: 오류 (E_periop) / −, high.


## T103 Osimertinib – ovarian cancer
- test 근거: NCT06630325 (SMMART ACT, 등록 2024-09-26, 시작 2025-06-24 ACTUAL, TERMINATED "Loss of support", 실제 6명, Phase 2). 여러 암종 basket. osimertinib은 Arm VII.
- 체크: 1 O · 2 O (Advanced Ovarian Carcinoma가 conditions에 있음) · 3 ? (Arm VII가 ovarian 환자를 받는지 확인 안 됨) · 4 X (결과 게시: Pre-Screening 6명, 모든 치료 arm STARTED 0, Arm VII 0).
- cutoff 이전 근거: weak hit NCT02465060 (NCI-MATCH)·NCT03989115는 basket·NSCLC 시험이라 ovarian 대상 osimertinib 근거로 확인 안 됨. PubMed는 review 1건.
- 판정: 오류 (D_zero) / −.


## T104 Memantine – atrial fibrillation (disease)
- test 근거: NCT06501638. 증상이 있고 24시간에 1000회 이상인 atrial premature beats에 memantine과 placebo를 비교하는 Phase 2. 시작 2024-08-29 (ACTUAL), COMPLETED 256명.
- 체크: 1 O · 2 X (대상이 PAC이지 atrial fibrillation이 아님) · 3 O · 4 O.
- cutoff 이전: CT.gov 0건. PubMed 3건은 무관하다.
- 판정: 오류 (A_trial) / −, high.


## T105 Nalbuphine – cleft lip/palate
- test 근거: NCT06100315 (등록 2023-10-14, 시작 2023-07-31 ACTUAL, COMPLETED, 60명). 소아 cleft palate 수술 시 suprazygomatic maxillary nerve block에 bupivacaine ± nalbuphine 보조제. conditions: Complication Following Peripheral Nerve Block.
- 체크: 1 O · 2 X (수술 마취·진통 관리, cleft palate 자체 치료 아님) · 3 X (진통 보조제, arm은 ACTIVE_COMPARATOR 표기) · 4 O.
- cutoff 이전 근거: PubMed 3건은 nerve block 마취 연구(PMID 30308523 2019 RCT 등), nalbuphine을 cleft 치료에 쓴 근거 없음.
- 판정: 오류 (E_periop) / −.


## T106 Esketamine – autism spectrum disorder
- test 근거: NCT05951465 (대장내시경 propofol + esketamine 용량 결정), NCT05960942 (colonic TET 마취 propofol-esketamine vs propofol-sufentanil), NCT07324057 (수술 전 intranasal esketamine, 수술 후 행동 변화). 모두 ASD 소아.
- 체크: 1 O · **2 X** (시술·수술 마취 관리) · **3 X** (마취·진정 약) · 4 O.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함.
- 판정: 오류 (E_periop) / − (high).


## T107 Tucidinostat – cancer

- test 근거: NCT05807659 (등록 2023-03-29, 시작 2023-03-16 ACTUAL, UNKNOWN, Phase 2, 18명 예정). 비관해 myeloid malignancies의 allo-HSCT conditioning: busulfan + fludarabine + cytarabine + chidamide (d-13~-3).
- 체크: 1 O · 2 O (myeloid malignancies는 cancer 하위 유형) · 3 X (이식 전처치) · 4 O.
- cutoff 이전 근거: NCT02482753 (chidamide + exemestane, advanced breast cancer, Phase 3, 시작 2015-07 ACTUAL), PMID 31036468 (Lancet Oncol 2019, ACE Phase III), NCT01836679 (NSCLC, 시작 2013-04) 등.
- 판정: test 오류 (F_cond) · prior A. 자동 코드 A_ot와 다름.


## T108 Sodium chloride – empyema
- test 근거: NCT06314620 (등록 2024-02-18, 시작 2024-03-15 ACTUAL, COMPLETED, 40명, purpose OTHER). pleural effusion 환자 small-bore chest catheter를 8시간마다 normal saline flush, heparin lock 유무 비교.
- 체크: **1 X** (치료 목적 아님, catheter 개통 유지) · **2 X** (conditions = Pleural Effusion, empyema 아님) · **3 X** (saline flush는 두 arm 공통) · 4 O.
- cutoff 이전: PMID 26022948 (2015 Eur Respir J, PIT, RCT 35명) pleural infection에서 saline pleural irrigation + 표준 치료 vs 표준 치료. MeSH는 Pleurisy이고 empyema 환자 명시는 확인 안 됨. NCT00468104·NCT01717742 등은 saline이 희석액·대조군.
- 판정: test **오류** (A_trial, F_bg 겹침) · prior **F** · confidence med.


## T109 Prednisolone – Hashimoto thyroiditis
- test 근거: NCT07571681 (등록 2026-04-29, 시작 2026-06-15 ACTUAL, Phase 2/3). Hashimoto·subacute thyroiditis에서 colchicine(EXPERIMENTAL) vs prednisolone(ACTIVE_COMPARATOR) vs supportive care.
- 체크: 1 O · 2 O · **3 X** (비교군만) · 4 O.
- cutoff 이전 근거: CT.gov NCT03289403 (등록 2017-09-17, 시작 2018-03-07 ACTUAL, Phase 2, COMPLETED 194명) — autoimmune thyroiditis 불임 여성에서 ICSI 전 prednisolone·HCQ·azathioprine·IVIG 묶음 EXPERIMENTAL. 목표는 ICSI 성공이라 thyroiditis 치료 근거인지 판단 필요. PubMed hit는 Hashimoto encephalopathy 증례 등.
- 판정: 오류 (F_comp) / F (low).


## T110 Pregabalin – head and neck cancer
- test 근거: NCT06766916 (등록 2025-01-05, 시작 2025-05-07 ACTUAL, RECRUITING, Phase 2). HNC 환자의 radiotherapy-related neuropathic pain에서 crisugabalin (EXPERIMENTAL) vs pregabalin (ACTIVE_COMPARATOR). conditions = Neuropathic Pain.
- 체크: 1 O · **2 X** (HNC 환자의 통증 합병증) · **3 X** (비교군) · 4 O.
- cutoff 이전: NCT02277548 (시작 2014-05, HNC 환자 mucositis pain), NCT02924675 (시작 2015-06-05, reflex earache), PMID 30457920 (2019 J Clin Oncol, RCT, RT-related neuropathic pain). 모두 통증 치료이고 HNC 자체 치료 근거는 찾지 못함.
- 판정: test **오류** (F_comp, A_comorbid 겹침) · prior **−** · confidence high.


## T111 Fentanyl – anxiety disorder
- test 근거: NCT06907277 (등록 2025-03-26, 시작 2024-08-30 ACTUAL, COMPLETED, 75명). CABG 환자에서 dexmedetomidine 기반 ERAS(Group D) vs fentanyl(Group F, ACTIVE_COMPARATOR). conditions: Post-cardiac Surgery. 벤치마크 근거 원문은 'sleep disorders'.
- 체크: 1 O · 2 X (대상은 수술 후 환자, anxiety disorder 아님. OT 원문도 sleep disorders) · 3 X (fentanyl은 수술 진통 비교군) · 4 O.
- cutoff 이전 근거: CT.gov strong hit는 pain anxiety(NCT00387010)·OSA 마취 시험이라 anxiety disorder 치료 근거 아님. PubMed 임상시험 0건.
- 판정: 오류 (E_periop, F_comp·C_mixed도 해당) / −.


## T112 Primaquine – anemia (disease)
- test 근거: NCT07389057 (등록 2026-01-12, 시작 2023-11-01 ACTUAL, RECRUITING, 9000명 예정). Ghana 고유행 지역 malaria mass drug administration, DHAP ± 저용량 primaquine vs 무처치. conditions는 malaria 관련 4개뿐.
- 체크: 1 O · 2 X (시험 대상은 malaria. anaemia가 어디서 연결됐는지는 확인 안 됨) · 3 O · 4 O.
- cutoff 이전 근거: CT.gov weak hit 7건은 G6PD deficiency 환자의 primaquine 용혈 안전성·PK 연구라 anemia 치료 근거 아님.
- 판정: 오류 (A_trial) / −.


## T113 Bictegravir – obesity disorder
- test 근거: NCT07075146 (등록 2025-06-28, 시작 2025-05-05 ACTUAL, Phase 3). ART 처음인 overweight/obesity HIV 환자에서 DOR/3TC/TDF(EXPERIMENTAL) vs BIC/FTC/TAF(ACTIVE_COMPARATOR).
- 체크: 1 O · **2 X** (치료 대상은 HIV, obesity는 동반 질환) · **3 X** (비교군) · 4 O.
- cutoff 이전 근거: CT.gov 0건. PubMed는 ART 후 체중 증가 review·분석으로 obesity 치료 근거 아님.
- 판정: 오류 (F_comp) / − (high).


## T114 Osimertinib – prostate cancer

- test 근거: NCT06630325 SMMART-ACT (등록 2024-09-26, 시작 2025-06-24 ACTUAL, TERMINATED 'Loss of support', 6명). 게시 결과 STARTED: Pre-Screening 6, Arm VII (osimertinib) 0.
- 체크: 1 O · 2 O (conditions에 Advanced Prostate Carcinoma) · 3 ? (arm 배정은 분자 기준) · 4 X (osimertinib arm 투약 0명).
- cutoff 이전 근거: NCI-MATCH NCT02465060 (시작 2015-08-17 ACTUAL) conditions에 Prostate Carcinoma가 있고 Subprotocol E가 EGFR T790M·rare activating mutation 환자에게 osimertinib. prostate cancer 환자가 이 arm에 배정됐는지는 확인 안 됨. PubMed 0건.
- 판정: test 오류 (D_zero) · prior F (basket 배정 확인 안 됨).


## T115 Ergometrine – uterine corpus leiomyoma
- test 근거: NCT07390864 (등록 2026-01-17, 시작 2026-01-18 ACTUAL, RECRUITING, purpose PREVENTION). abdominal myomectomy 중 출혈 감소를 위해 intramyometrial carbetocin (EXPERIMENTAL) vs methylergometrine (ACTIVE_COMPARATOR).
- 체크: 1 O · **2 X** (fibroid 수술 중 출혈 관리) · **3 X** (비교군. 또한 methylergometrine은 ergometrine과 다른 화합물) · 4 O.
- cutoff 이전: CT.gov 검색 0건. PubMed 1건(PMID 17578351)은 postpartum hemorrhage 예방.
- 판정: test **오류** (F_comp, G_drug 겹침) · prior **−** · confidence high.


## T116 Folic acid – sudden sensorineural hearing loss
- test 근거: NCT07113158. unilateral SSNHL에서 표준 corticosteroid에 aspirin+folic acid 또는 placebo를 더하는 Phase 3. NOT_YET_RECRUITING, 시작 2026-04-01 ESTIMATED. 실험 arm은 "Acid folic"으로 표기돼 '*' 표시가 없다.
- 체크: 1 O · 2 O · 3 O · 4 ? (계획).
- cutoff 이전: CT.gov hit NCT00110604(2000-09)는 고령자 folic acid 시험이고 age-related hearing loss를 봐서 SSNHL이 아니다. PubMed 3건은 관찰·유전자 연관 연구다.
- 판정: 약함 (H_planned) / C, high.


## T117 Mesalazine – gout
- test 근거: NCT06525974 (등록 2024-06-29, 시작 2024-09-01 ESTIMATED, NOT_YET_RECRUITING, Early Phase 1). ulcerative colitis에서 mesalamine + febuxostat vs mesalamine.
- 체크: 1 O · **2 X** (UC, gout 아님) · **3 X** (mesalamine은 대조군·공통 배경) · **4 ?** (시작 안 함).
- cutoff 이전: CT.gov·PubMed에서 찾지 못함.
- 판정: test **오류** (A_trial) · prior **−** · confidence high.


## T118 Levoleucovorin – esophageal adenosquamous carcinoma
- test 근거: NCT06469944. 1L gastroesophageal adenocarcinoma umbrella platform Phase 1/2, 시작 2024-09-20 (ACTUAL). levoleucovorin은 pembrolizumab+chemo 비교군(ACTIVE_COMPARATOR)을 포함한 모든 arm의 chemo backbone이다.
- 체크: 1 O · 2 X (adenocarcinoma 대상이고 노드 이름은 adenosquamous) · 3 X (공통 배경) · 4 O.
- cutoff 이전: dossier hit는 esophageal adenocarcinoma(다른 조직형) 시험이고, adenosquamous 근거는 없다. PubMed levoleucovorin 검색은 0건.
- 판정: 오류 (C_mixed, F_bg 동반) / −, high.


## T119 L-Glutamine – hepatocellular carcinoma
- test 근거: NCT06027086 (등록 2023-08-30, 시작 2024-02-12 ACTUAL, ACTIVE_NOT_RECRUITING, Phase 1b/2, 6명). fibrolamellar HCC에서 glutamine antagonist DRP-104 + durvalumab.
- 체크: 1 O · 2 O (FLC는 HCC 하위 유형) · **3 X** (DRP-104는 L-glutamine이 아님) · 4 O.
- cutoff 이전: PMID 30587616 (2019 In Vivo, Clinical Trial) sorafenib 치료 HCC 환자의 hand-foot skin reaction 예방에 HMB/Arg/Gln 보충. 합병증 관리라 HCC 치료 근거 아님. 그 외 찾지 못함.
- 판정: test **오류** (G_drug) · prior **−** · confidence high.


## T120 (6R)-Folinic acid – esophageal adenosquamous carcinoma

- test 근거: NCT06324357 Beamion BCGC-1 (시작 2024-06-28 ACTUAL). HER2+ 암 zongertinib 병용 시험. folinic acid는 Cohort M·N의 mFOLFOX6 구성 성분으로만 들어 있음. NCT07507968 (현재 기록 시작 2026-08-24 ACTUAL)은 FLOT + durvalumab, folinic acid는 FLOT 구성 성분. NCT02205463은 WITHDRAWN(0명).
- 체크 (NCT06324357): 1 O · 2 X (대상은 adenocarcinoma, 노드는 adenosquamous carcinoma. 노드가 adenocarcinoma를 포함한 묶음인지는 확인 안 됨) · 3 X (배경 항암 backbone; 시험 약은 zongertinib) · 4 O.
- cutoff 이전 근거: CT.gov·PubMed에서 찾지 못함 ('(6R)-Folinic acid' 검색 0건). (6R) 이성질체와 calcium folinate(라세미) 매핑이 맞는지도 확인 안 됨.
- 판정: test 오류 (C_mixed, F_bg도 해당) · prior −.


## T121 L-Lysine – anxiety disorder
- test 근거: NCT06580145 (등록 2024-08-29, 시작 2025-02-01 ACTUAL, RECRUITING, Phase 2). midlife major depression에서 L-leucine (EXPERIMENTAL) vs L-lysine (ACTIVE_COMPARATOR).
- 체크: 1 O · **2 X** (major depression, anxiety disorder 아님. 노드가 depression을 묶은 노드(C_mixed)인지는 확인 안 됨) · **3 X** (비교군) · 4 O.
- cutoff 이전: PMID 17510493 (2007 Biomed Res, RCT, healthy humans에서 L-lysine + L-arginine), PMID 16117182 (2005 Nutr Neurosci, RCT, high trait anxiety 대상자), PMID 15159538 (2004 PNAS, RCT, Syria 지역사회 lysine fortification). anxiety disorder 진단 환자 대상 시험은 찾지 못함. openFDA 'anxiousness' 문구는 homeopathic label(eff 2026-01-08)로 승인 근거 아님.
- 판정: test **오류** (F_comp) · prior **F** · confidence med.

## T122 Norepinephrine – brain neoplasm
- test 근거: NCT06083948 (등록 2023-09-26, 시작 2023-12-20 ACTUAL, Phase 2/3). supratentorial brain tumor 개두술 중 마취 관련 저혈압에 noradrenaline vs phenylephrine. conditions Hypotension. NCT05814601은 ev=False(abandoned).
- 체크: 1 O · **2 X** (수술 중 hypotension 관리) · **3 X** (마취 중 승압제) · 4 O.
- cutoff 이전 근거: CT.gov 0건. PubMed hit(PMID 12172288, 22428485 등)는 개두술 마취 관련.
- 판정: 오류 (E_periop) / − (high).

## T123 Tyrosine – renal cell carcinoma (disease)
- test 근거: NCT07175480. PET/CT 반응에 따라 ICI + VEGFR-TKI를 쉬는 전략을 보는 Phase 2, 시작 2025-01-24 (ACTUAL). 중재 이름은 "Intermittent PD-1/PD-L1 ICI + VEGFR-TKI"다.
- 체크: 1 O · 2 O · 3 X (tyrosine kinase inhibitor가 아미노산 tyrosine으로 잘못 연결됨) · 4 O.
- cutoff 이전: tyrosine 자체로 RCC를 시험한 근거는 없다. PubMed 2261건은 "tyrosine kinase" 검색어가 일치해서 나온 것이다.
- 판정: 오류 (G_drug) / −, high.

## T124 Ezetimibe – stroke disorder

- test 근거: NCT07432516 OPACT (등록 2025-11-14, 시작 2026-02 ESTIMATED, 현재도 NOT_YET_RECRUITING, 4400명 예정). ACS로 DES 받은 환자에서 항혈소판 전략 × 지질 전략(rosuvastatin 10 + ezetimibe vs rosuvastatin 20) 2×2. conditions = Coronary Artery Disease.
- 체크: 1 O · 2 X (대상은 ACS/CAD, stroke 아님) · 3 O (ezetimibe 병용이 시험 요인) · 4 ? (계획).
- cutoff 이전 근거: NCT03993236 (시작 2019-09-09 ACTUAL, COMPLETED, 584명, conditions 'Stroke, Ischemic', 목적 SUPPORTIVE_CARE, primary는 LDL-C 50% 감소 비율). openFDA ezetimibe/simvastatin 라벨에 stroke 위험 감소 문구 있음(승인 날짜 확인 안 됨).
- 판정: test 오류 (A_trial, 계획 시험이기도 함) · prior A.

## T125 Phenylephrine – delirium
- test 근거: NCT06711432 (PRECISION, 등록 2024-08-10, 시작 2024-09-18 ACTUAL, UNKNOWN, 214명 예정). Stroke 고위험 복부 종양 수술 환자에서 엄격한 MAP 목표(>80 mmHg, "norepinephrine or phenylephrine" 사용) vs 통상 관리. primary outcome은 postoperative delirium과 인지 기능.
- 체크: 1 O · 2 O (postoperative delirium 예방이 primary outcome. conditions는 Tumor, Stroke) · 3 X (시험하는 것은 혈압 목표 전략이고 phenylephrine은 norepinephrine과 택일하는 승압 도구. 실제 투여 여부 확인 안 됨) · 4 O.
- cutoff 이전 근거: NCT02857153 (고 vs 저 MAP, 시작 2016-07, all_arms)도 혈압 목표 전략 시험이라 phenylephrine 근거 아님. PubMed 1건은 clenbuterol 증례.
- 판정: 오류 (F_role) / −. 자동 코드 E_periop과 같은 계열(수술 중 관리)이지만 마취·진통·진정이 아니라 승압제라 F_role로 둠.
