# 분석 자료 선정

## 1. 선정 기준

2016–2025년 국내 시험 성적 자료 중 2023년 전후의 성적 수준과 분포를 비교할 수 있는 지표를 선정한다. 성적의 상승·하락 방향은 선정 기준으로 사용하지 않는다. 상세 기준과 계산 방법은 [연구 및 분석 계획](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/blob/main/docs/research_plan.md)을 따른다.

| 기준 | 확인할 내용 |
| --- | --- |
| 관련성 | 평균, 점수 구간별 인원, 과락률, 표준편차처럼 전체 응시자의 성적을 보여 주는가 |
| 신뢰성 | 공식 자료 또는 대조한 사본에서 수치와 집계 대상을 확인할 수 있는가 |
| 비교 가능성 | 동일한 시험 체계·과목·점수 정의·집계 기준으로 비교할 수 있는가 |
| 자료 기간 | 과거(2016–2022년)와 최근(2023–2025년)에 충분한 자료가 있는가 |

| 구분 | 선정 조건 | 분석 범위 |
| --- | --- | --- |
| L1 장기 비교 | 과거 5년 이상, 최근 2년 이상, 과거 연속 전년차 4쌍 이상 | 전후 차이와 과거 변동 폭 비교 |
| L2 보조 비교 | 과거·최근 각각 2년 이상이나 L1 조건 미충족, 또는 회차별 비교만 가능 | 확보된 연도·회차의 전후 차이 및 분포 변화 |
| L3 제한 관찰 | 어느 한쪽 기간이 2년 미만 | 별도 참고 |
| P 보류 | 출처·수치·비교 조건 확인 미완료 | 검증 전 미사용 |
| X 부적합 | 연구 질문에 맞지 않는 지표·집단 | 제외 |

L1과 L2 모두 실제 분석 대상이다. L2에서는 과거보다 이례적인 변화인지 판단하지 않는다. 미확보는 조사에서 필요한 자료를 확보하지 못했다는 뜻이며, 자료가 존재하지 않거나 확보 불가능하다는 뜻은 아니다.

## 2. 분석 대상

88개 조사 항목에서 12개 항목(9개 시험·평가군)을 선정했다. 425개 검토 행 중 L1 45행, L2 10행을 선정했으며, L3 62행·P 291행·X 17행은 전후 비교에서 제외한다. 검토 행에는 여러 과목을 묶은 경우가 있어 독립적인 지표 또는 시험의 수와는 다르다.

| 시험·차수 | 사용 지표 | 시행연도 | 수준 및 비교 조건 |
| --- | --- | --- | --- |
| 수능 영어 | 등급분포·90점 이상 비율 | 2017–2025 | L1, 절대평가 도입 이후 |
| 수능 한국사 | 등급분포·40점 이상 비율 | 2016–2025 | L1 |
| 공인회계사 1차 | 10점 구간 분포·80점 이상 비율 | 2016–2024 | L1, 2025년 개편 후 별도 |
| 고3 7월 학력평가 | 영어·한국사 등급분포 및 1등급 비율 | 2017·2019·2020·2022–2025 | L2, 2018·2021 미반영 |
| LEET | 언어이해·추리논증 표준점수 분포 | 2019·2020·2022–2025 | L2, 2021 미반영·2018 구체계 분리 |
| 세무사 1차 | 과목별 평균·과락률 | 2017–2025 | L1, 상법 과락률만 2019 제외·L2 |
| 세무사 2차 | 과목별 평균·과락률 | 2016–2025 | L1, 과목별 응시자 기준 |
| 관세사 1차 | 과목별 평균·과락률 | 2016–2025 | L1 기간 충족, 2018·2019 출처 한계 아래 참조 |
| 관세사 2차 | 과목별 평균·과락률 | 2018–2025 | L1, 2016·2017 미사용 |
| 주택관리사보 1차 | 과목별 평균·과락률 | 2016–2025 | L1 |
| 주택관리사보 2차 | 과목별 평균·과락률 | 2020–2025 | L2, 상대 선발 전환 이전 분리 |
| TOEIC L&R | 공식 연간 환산점수 평균 | 2016–2025 | L1, 원점수와 구별 |
| 영양사 | 220점 체계 평균·표준편차 | 2017–2025 (10회) | L2, 회차별 비교 |

공통 기간은 2020–2022년 대비 2023–2024년이다. 다섯 해가 모두 확보된 동일 체계의 지표에만 적용한다. 학력평가·LEET는 현재 2021년 자료가 빠져 있어 실제 확보 연도끼리 비교한다. 영양사는 회차별 공표값을 비교하고 회차의 표준편차를 연간 값으로 합치지 않는다.

관세사 1차 2018·2019년은 당시 보도와 전재표의 평균·과락률을 대조했으나 일부 과목별 분모·과락 인원은 원첨부 파일 대조가 남아 있다. 두 해를 포함한 범위의 기간 기준은 L1이지만, 제외하면 L2다. [출처 대조 기록](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/blob/8e24d26547c69a5cd2948c0e6524ceeea520b2c0/data/processed/summary/recovered_sources.csv)을 참고하고 두 범위의 결과를 구분한다.

## 3. 미선정 자료

미선정 76개 조사 항목은 현재 전후 분석에서 제외한다. 주요 이유는 다음과 같다.

| 제외 이유 | 대표 사례 |
| --- | --- |
| 과거 또는 최근 자료 부족 | 변리사 2차, 행정사 1차, 평가원 모의평가, 한국사능력검정, 공무원 PSAT·9급 |
| 원문·수치 검증 미완료 | 감정평가사 1차, 수능 국어·수학·탐구 |
| 점수 체계나 집계 대상 비교 미확인 | KBS한국어, 간호사 등 일부 보건의료 시험, 해외 어학시험 |
| 성적 지표 부족 | 합격률·합격선만 확인된 지방직·경찰·소방·기술 및 데이터 자격시험 |

수능 국어·수학은 2021년 시행부터 선택형 체계의 표준점수 분포를 비교할 수 있는 후보다. 2021–2022년과 2023–2025년의 원표를 검증하면 L2로 분석할 수 있다. 현재 P 상태이며 선정 수에는 포함하지 않는다. LEET와 동일하게 표준점수 분포의 모양만 비교하고 원점수 상승을 판단하지 않는다. 교육부 채점 결과 게시글은 [2021 시행](https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=294&boardSeq=89967&lev=0&m=020404&opType=N&s=moe&statusYN=W), [2022 시행](https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=294&boardSeq=93325&lev=0&se=), [2023 시행](https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=294&boardSeq=97319&lev=0&m=020402&opType=N&page=2&s=moe&searchType=null&statusYN=W), [2024 시행](https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=294&boardSeq=101848&lev=0&m=020402), [2025 시행](https://www.moe.go.kr/boardCnts/viewRenew.do?boardID=294&boardSeq=104758&lev=0&m=020402)에서 확인할 수 있다. 첨부파일 수치 대조 완료와 게시글 확인은 구분한다.

## 4. 출처 및 상세 검토

| 파일 | 내용 |
| --- | --- |
| [indicator_coverage.md](indicator_coverage.md) | 지표별 분석 가능 자료와 분석 범위 |
| [exam_selection_summary.csv](../data/metadata/exam_selection_summary.csv) | 88개 조사 항목의 선정·제외 이유와 사용 기간 |
| [exam_indicator_review.csv](../data/metadata/exam_indicator_review.csv) | 425개 지표별 상세 판정 및 기존 검토 기록 |
| [exam_sources.csv](../data/metadata/exam_sources.csv) | 조사 항목별 발행기관·공개 URL·접근 결과·원자료 위치·수집 기록 |

선정 자료의 정제 방법과 구체적 출처는 각 데이터 문서에 기록한다.

- [수능·회계사 데이터](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/blob/df8aed11dbb6fd7b2916fd700a9fbef6dc848127/data/processed/primary/README.md) — [PR #4](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/pull/4)
- [학력평가·LEET 데이터](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/blob/ff875fbce956c362f61272c782c1e8abc802671b/data/processed/distributions/README.md) — [PR #2](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/pull/2)
- [전문자격·TOEIC·영양사 데이터](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/blob/8e24d26547c69a5cd2948c0e6524ceeea520b2c0/data/processed/summary/README.md) — [PR #5](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/pull/5)

출처 목록은 접근 실패 및 보류 자료도 포함한다. URL이 기록되어 있다는 사실만으로 원문 확보나 수치 검증이 완료되었다고 판단하지 않는다.
