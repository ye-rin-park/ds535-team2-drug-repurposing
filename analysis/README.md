# analysis/ — 편향·ambiguity 분석과 사례 검토

**담당:** Dongbeen Kim (인기도·ambiguity), Jihyeon Ohk (임상 사례·실패 근거)

- train 기준 drug/disease 인기도 구간별 성능과 표본 수
- ambiguity proxy와 degree의 연관, N2 효과가 인기도·negative 수로 설명되는지
- 사후 future-positive overlap 진단 (실험 동결 후에만, 학습 설정에 다시 반영하지 않음)
- 성공/실패 사례: 원출처와 선택 기준을 함께 기록

입력은 `runs/`의 결과와 `reports/run_registry.csv`, 출력 표·그림은 `reports/`에 둔다.
