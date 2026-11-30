# 전체 분석 시각화

시험별 결과는 [전체 분석](../README.md), [안정성 평가](../stability/README.md)와 함께 확인. 아래 SVG는 확대 가능한 보고서용 그림이며 표기 순서는 선정표와 동일함.

## 핵심 그림

| 연구 질문 | 그림 | 확인할 내용 |
| --- | --- | --- |
| 자료 선정 | [01 선정 과정](01_selection.svg) · [02 연도 확보](02_coverage.svg) | 조사 항목·검토 행·계산 지표 구분 |
| 안정성 | [03 시험별 안정성](03_stability.svg) | 107개 지표의 분류 현황 |
| Q1 | [04 분포 지표 추이](04_annual_distributions.svg) · [05 요약 지표 추이](05_annual_summary.svg) | 2023년 전후 변화와 반례 |
| Q1 | [등급](06a_grade_changes.svg) · [회계사](06b_cpa_changes.svg) · [표준점수](06c_standard_changes.svg) · [평균](06d_mean_changes.svg) · [과락률](06e_failure_changes.svg) · [TOEIC](06f_toeic_change.svg) · [영양사](06g_dietitian_change.svg) | 106개 전후 차이와 관측 하나 제외 민감도. 나머지 1개는 영양사 표준편차(별도) |
| Q2 | [07 등급 히트맵](07_grade_heatmap.svg) · [08 회계사 히트맵](08_cpa_heatmap.svg) · [09 표준점수 분포](09_standard_distribution.svg) | 점수대별 비율 변화, TVD |
| Q3 | [11a 비율](11a_history_rates.svg) · [11b 평균](11b_history_means.svg) | 최근 연간 변화와 과거 관측 범위(L1) |
| Q4 | [10 영양사 회차별 평균·표준편차](10_dietitian_rounds.svg) | 산포 비교 및 회차·시행연도 |

## 대표 그림 미리보기

![선정 과정](01_selection.svg)

![시험별 안정성](03_stability.svg)

![등급별 분포 변화](07_grade_heatmap.svg)

![전년 대비 변화와 과거 범위](11a_history_rates.svg)

## 재현

저장소 루트에서 분석 CSV를 먼저 재생성한 뒤 실행. Node.js 20 이상, 외부 패키지 없이 SVG 생성.

```sh
node src/visualization/generate_figures.mjs
node src/visualization/generate_figures.mjs --check
```

선정 범위 및 106개 차이 지표 포함 여부, 히트맵 및 표준점수 분포의 TVD를 계산 코드에서 검산함. 그림의 모든 값은 해당 CSV에서 읽음. 그림별 비교 기간·단위·출처·한계는 그림 안에 표시. 보고서에 사용할 그림은 사용자 검토 후 확정. 동일 시험의 중첩 지표를 독립 증거로 합산하지 않으며, 결과로 AI 부정행위 발생이나 인과관계를 추론하지 않음.
