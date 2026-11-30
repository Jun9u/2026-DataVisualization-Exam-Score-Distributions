# 국내 주요 시험의 성적 분포

세종대학교 데이터시각화 기말 프로젝트 (2026년 2학기)

**[최종 연구보고서 (PDF)](report.pdf)**

AI 안경·생성형 AI를 이용한 시험 부정행위 논란을 계기로 국내 주요 시험의 공개 성적 통계를 분석함. 최근 성적 수준과 분포가 어느 시험·과목·점수대에서 달라졌는지, 그 변화가 과거 변동 및 비교 조건을 고려해도 유지되는지 확인함. 개별 적발 사례를 다른 시험에 일반화하거나 성적 통계만으로 부정행위 여부·원인을 판단하지 않음.

## 분석 범위

시행연도 2016–2025년을 기본 범위로 설정. 2023년을 기술적 비교 경계로 두되, 부정행위 발생 시점으로 해석하지 않음.

| 시험 | 지표 |
| --- | --- |
| 수능 영어·한국사 | 9등급 분포, 1등급 비중 |
| 수능 국어·수학 | 표준점수 분포 |
| 공인회계사 1차 | 10점 구간 분포, 80점 이상 비중 |
| 고3 7월 전국연합학력평가 | 영어·한국사 등급 분포 |
| LEET | 표준점수 구간 분포 |
| 세무사 1·2차 | 과목별 평균·과락률 |
| 관세사 1·2차 | 과목별 평균·과락률 |
| 주택관리사보 1·2차 | 과목별 평균·과락률 |
| TOEIC | 공식 연평균 |
| 영양사 | 회차별 평균·표준편차 |

시험 표시 순서는 [자료 선정표](docs/data_selection.md)와 결과 문서·CSV에서 동일하게 유지함. 시험별 점수체계와 응시집단을 구분하여 비교. 누락 연도를 임의 보간하지 않으며 제도 개편 전후는 분리함.

## 진행 상황

- [x] 연구 질문 설정
- [x] 88개 조사 항목의 지표별 검토 및 자료 선정
- [x] 수능·공인회계사 1차 예비 분석
- [x] 선정 시험의 분포·요약통계 분석 구현 ([통합 결과](results/README.md))
- [x] 통합 분석 재실행 및 검산
- [x] 지표 안정성 평가 ([상세 결과](results/stability/README.md))
- [x] 시각화 구현 ([전체 그림](results/figures/README.md))
- [x] 핵심 그림 사용자 검토 및 최종 자료 준비
- [x] 최종 보고서 작성 및 공개용 PDF 추가 ([보고서](report.pdf))

[통합 분석 결과](results/README.md) · [지표 안정성](results/stability/README.md) · [시각화 그림 목록](results/figures/README.md). 세부 결과는 각 문서에서 연결.

## 원자료와 재현 방법

선정 원자료 99개에 다운로드 코드를 실행해 97개를 확보함. 회계사 2019년 보도자료와 관세사 2016·2017년 XLS는 수동 보존 원본에서 추출한 집계표로도 정제 데이터를 재생성할 수 있음. 각 묶음의 README에 설치 환경, 다운로드 명령, 전처리·검산 순서를 기록함.

| 자료 및 코드 | 다운로드 확인 | 수동 원본 |
| --- | ---: | --- |
| [학력평가·LEET (PR #2)](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/pull/2) | 17/17 | — |
| [수능·회계사 (PR #4)](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/pull/4) | 27/28 | 회계사 보도자료 3쪽, 누적인원 60셀 |
| [전문자격·TOEIC·영양사 (PR #5)](https://github.com/Jun9u/2026-DataVisualization-Exam-Score-Distributions/pull/5) | 53/54 | 관세사 1차 두 해, 과목별 8행 |

출처 목록의 경로에 따라 자동 다운로드 파일은 `data/raw/`에서 읽고, 재배포 확인을 거친 수동 자료와 선정 통계 발췌는 `data/manual_sources/`에서 읽음. 재배포 조건이나 개인정보로 원본 공개가 제한되는 경우 원본·공개 발췌의 해시를 각각 기록. [연구 계획](docs/research_plan.md) · [선정 기준과 지표별 사용 범위](docs/data_selection.md)

### 1. 정제 데이터부터 분석 재현

Python 3.12 기준. 저장소 루트에서 아래 명령을 순서대로 실행. 커밋된 정제 CSV를 사용하므로 원자료 다운로드 및 별도 Python 패키지 설치 불필요.

```sh
python src/analysis/analyze_primary.py
python src/analysis/analyze_distributions.py
python src/analysis/analyze_summary.py
python src/analysis/analyze_stability.py
python -m unittest discover -s tests -v
```

통계 결과는 `results/primary/`, `results/distributions/`, `results/summary/`, `results/stability/`에 생성됨. 전체 분석과 검산 결과는 [통합 분석](results/README.md) 참조. 기존 결과와의 일치 여부는 다음 명령으로 확인.

```sh
git diff --exit-code -- results/primary results/distributions results/summary results/stability
```

[자동 검증](.github/workflows/analysis-reproducibility.yml)은 PR 또는 수동 실행 시 통합 분포·요약통계·안정성 분석을 재실행하고 단위 테스트 및 결과 차이를 확인함. 예비 분석 결과는 테스트의 비교 기준으로 사용하며, 예비 분석 재실행 및 원자료 다운로드·전처리는 자동 검증 범위에서 제외.

### 2. 원자료부터 전체 재현

아래 세 문서에 따라 환경 설정, 원자료 다운로드, 전처리 및 검산을 진행한 뒤 1단계의 분석 명령 실행.

| 자료 묶음 | 수집·정제·검산 절차 |
| --- | --- |
| 수능·회계사 | [primary/README.md](data/processed/primary/README.md) |
| 학력평가·LEET | [distributions/README.md](data/processed/distributions/README.md) |
| 전문자격·TOEIC·영양사 | [summary/README.md](data/processed/summary/README.md) |

검증 환경은 Python 3.12.14 및 Poppler pdftotext 25.03.0이며, HWP·Excel·HTML 처리에 필요한 패키지는 각 문서 참조. 공개 원자료의 접근 상태에 따라 다운로드 결과가 달라질 수 있음. 수동 보존 자료는 해시를 확인한 공개 통계 발췌로 재생성 가능하며, 원본 직접 재확보와 구분함. 정제 코드는 기본적으로 기존 CSV와의 일치 여부를 확인하고, 명시적으로 `--write`를 지정한 경우에만 정제표를 갱신함.
