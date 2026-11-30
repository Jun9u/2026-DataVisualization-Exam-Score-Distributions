"""Canonical presentation order, following docs/data_selection.md.

Used for output ordering only; never for selection or statistical calculations.
"""

EXAM_ORDER = ["수능 본시험","수능 표준점수","공인회계사 1차","고3 7월 학력평가","LEET","세무사 1차","세무사 2차","관세사 1차","관세사 2차","주택관리사보 1차","주택관리사보 2차","TOEIC L&R","영양사"]
SUBJECT_ORDER = ["영어","한국사","국어","수학","언어이해","추리논증"]
METRIC_ORDER = ["1등급","1–2등급","1–3등급","4–6등급","7–9등급","40점 미만","40점 이상 80점 미만","60점 이상","70점 이상","80점 이상","90점 이상","120점 이상","140점 이상","80점 이하","평균","과락률","표준편차"]
GRID_ORDER = ["9등급","10점","5점"]


def rank(order, value):
    return order.index(value) if value in order else len(order)


def presentation_key(exam, subject="", metric="", grid=""):
    subject_rank = len(SUBJECT_ORDER) + 1 if subject == "전과목 평균" else rank(SUBJECT_ORDER, subject)
    return (rank(EXAM_ORDER, exam), exam, subject_rank, subject,
            rank(METRIC_ORDER, metric), metric, rank(GRID_ORDER, grid), grid)


def row_key(row):
    return presentation_key(row.get("시험", ""), row.get("과목", ""),
                            row.get("지표", ""), row.get("구간체계", ""))
