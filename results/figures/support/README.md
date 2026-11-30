# 추가 탐색 분석의 계산 근거

| CSV | 내용 |
| --- | --- |
| [actual_distributions.csv](actual_distributions.csv) | 중심 분포 4개의 공식 구간별 과거·최근 평균 비율 및 낮은 점수대부터 누적한 비율. 동일 공통 기간, 연도 동일 가중. |
| [relative_change.csv](relative_change.csv) | 33개 중심 지표의 실제 전후 차이, 과거 연간 절대변동 중앙값 대비 배율, 성적 방향 및 두 민감도 조건의 방향 유지 여부 |
| [tvd_history.csv](tvd_history.csv) | 중심 분포 4개의 과거 최대 TVD와 최근 연간 TVD |
| [matched_periods.csv](matched_periods.csv) | 보고서 그림에서는 제외한 탐색 결과 보존(33개 × 두 기간 길이) |
| [tails.csv](tails.csv) | 9개 시험·과목의 상위권·하위권 비율 차이, 동일 기간 확인 및 분포·지표 선정 판정 |
| [mean_failure_pairs.csv](mean_failure_pairs.csv) | 동일 비교 연도의 평균·과락률 22과목 쌍 |
| [joint_direction.csv](joint_direction.csv) | 관련 지표 31쌍의 실제 변화량·단위·비교 기간 및 중심/보조·방향 판정 |
| [period_sensitivity.csv](period_sensitivity.csv) | 중심 지표 33개의 공통2024·공통2025·전체과거2024·전체과거2025 및 두 민감도 판정 |

기존 결과 CSV와 연도별 점수 자료를 읽어 `node src/visualization/generate_figures.mjs`로 SVG와 함께 생성함. 모든 부호 있는 차이는 최근 평균에서 과거 평균을 뺀 실제 수치임. 성적 방향 분류에만 지표 정의에 따른 부호를 적용함. 비교 기간을 새로 제한한 matched_periods 분석은 사후 탐색이며 최초 선정 방법·기준을 변경하지 않음. TVD의 방향을 상승·하락으로 해석하지 않음. 비교 연도가 다른 평균·과락률 쌍은 제외하고, 전체 평균 집계는 과목별 상·하위권 비교에서 제외함. 지표의 중첩 및 적은 과거 관측 수에 유의.

[본문](../main/README.md) · [부록](../appendix/README.md)
