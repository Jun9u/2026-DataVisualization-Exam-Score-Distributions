"""Rebuild the primary score tables. Without --write, compare against committed CSVs."""
import argparse
from contextlib import closing
from pathlib import Path

import openpyxl
from primary_tables import get_thresholds, published_rows
from source_io import ROOT, Sources, publish, read_rows

DATA = ROOT / "data/processed/primary"
SOURCES = Sources(DATA)


def absolute():
    images = read_rows(DATA / "transcriptions/csat_image_cells.csv")
    refs = {r["출처ID"]: r for r in read_rows(DATA / "csat_sources.csv")}
    result = []
    for year in range(2016, 2026):
        for subject in (["한국사"] if year == 2016 else ["영어", "한국사"]):
            academic = year + 1
            key = f"CS{academic}" + (f"_{subject}" if year in (2020, 2021) else "")
            rows = published_rows(SOURCES.path(refs[key]["자료경로"]), subject, academic, images)
            assert [r[0] for r in rows] == list(range(1, 10))
            total = sum(r[2] for r in rows)
            step = 10 if subject == "영어" else 5
            cuts = [90,80,70,60,50,40,30,20,0] if step == 10 else [40,35,30,25,20,15,10,5,0]
            for grade, cutoff, number, rate in rows:
                lo = cuts[grade-1]
                hi = (100 if step == 10 else 50) if grade == 1 else cuts[grade-2]-1
                assert cutoff == (str(lo) if grade < 9 else f"{cuts[7]}미만")
                result.append(("수능","본시험",year,f"{academic}학년도",subject,"절대평가 원점수",
                               grade,f"{grade}등급 ({lo}~{hi}점)",number,total,round(100*number/total,6),
                               rate,key,"등급 인원 합계·공표 비율 대조",""))
    return result


def cpa():
    result = []
    for r in read_rows(DATA / "cpa_sources.csv"):
        y = int(r["시행연도"])
        limits = get_thresholds(SOURCES.path(r["원자료"]))
        subjects = ("경영학","경제원론","기업법" if y == 2025 else "상법","세법개론","회계학","전과목 평균")
        for j, subject in enumerate(subjects):
            total = limits[0][j]
            for lower in range(0,100,10):
                count = limits[lower][j] - (limits[lower+10][j] if lower < 90 else 0)
                assert count >= 0
                result.append((y,subject,lower,lower+10 if lower<90 else "",limits[lower][j],
                               count,total,round(100*count/total,6),r["원자료"]))
    return result


def standard():
    freq, grades = [], []
    existing = read_rows(DATA / "transcriptions/published_standard_grades.csv")
    for ref in read_rows(DATA / "csat_standard_sources.csv"):
        y = int(ref["시행연도"])
        with closing(openpyxl.load_workbook(SOURCES.path(ref["원본"]), read_only=True, data_only=True)) as w:
            table = list(w["국수"].values)
        header = next(i for i,r in enumerate(table) if "누적(계)" in r)
        if y == 2024:
            with closing(openpyxl.load_workbook(SOURCES.path("raw/education/2025학년도_등급구분.xlsx"),
                                                read_only=True, data_only=True)) as w:
                official = list(w["등급구분점수"].values)[8:17]
        for subject in ("국어","수학"):
            col = table[header-1].index(subject)
            assert list(table[header][col:col+5]) == ["표준점수","남자","여자","계","누적(계)"]
            counts = {}
            total = int(ref[subject+"_공표응시자"])
            cumulative = 0
            for i,r in enumerate(table[header+1:],header+2):
                if r[col] == "계":
                    assert int(r[col+3]) == cumulative == total
                    break
                if r[col] in (None,"",subject,"표준점수"):
                    continue
                score,male,female,n,acc = [int(v or 0) for v in r[col:col+5]]
                assert score not in counts and male+female == n and acc == cumulative+n
                counts[score] = n
                cumulative = acc
                freq.append((y,y+1,subject,score,male,female,n,acc,total,ref["원본"],"국수",i))
            assert sum(counts.values()) == total
            if y == 2024:
                offset = 1 if subject=="국어" else 4
                checks = [(int(r[0]), int(r[offset]) if r[0]<9 else 0, int(r[offset+1])) for r in official]
            else:
                checks = [(int(g["등급"]),int(g["하한_포함"]),int(g["공표인원"])) for g in existing
                          if g["시행연도"] == str(y) and g["과목"] == subject]
            assert [g for g,_,_ in checks] == list(range(1,10))
            hi = 201
            for g,lo,n in checks:
                counted = sum(v for s,v in counts.items() if lo <= s < hi)
                assert counted == n
                grades.append((y,subject,g,lo,hi,n,counted,ref["등급인원_대조_URL"]))
                hi = lo
    return freq,grades


def main(write):
    freq,grades = standard()
    tables = [
        ("csat","시험 단계 시행연도 회차_학년도 과목_모집단 점수체계 원표내_순서 구간 구간인원 분모 계산비율_pct 공표비율_pct 출처ID 분모근거 비고",absolute()),
        ("cpa","시행연도 과목_평균 하한_이상 상한_미만 하한이상_누적인원 구간인원 응시자 구간비율_pct 원자료",cpa()),
        ("csat_standard","시행연도 학년도 과목 표준점수 남자 여자 인원 누적인원 과목응시자 원본 시트 행",freq),
        ("csat_standard_grade_checks","시행연도 과목 등급 하한_포함 상한_미포함 공표인원 도수_합산인원 대조_URL",grades),
    ]
    for file,header,rows in tables:
        publish(DATA/(file+".csv"),header.split(),rows,write)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    main(parser.parse_args().write)
