"""Validate integrated CSAT standard-score frequency data."""
import csv
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data/processed/primary"


def read(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main():
    rows = read("csat_standard.csv")
    sources = {int(r["시행연도"]): r for r in read("csat_standard_sources.csv")}
    grades = defaultdict(list)
    for r in read("csat_standard_grade_checks.csv"):
        grades[(int(r["시행연도"]), r["과목"])].append(r)
    groups = defaultdict(list)
    for r in rows:
        y = int(r["시행연도"])
        assert int(r["학년도"]) == y + 1
        assert r["원본"] == sources[y]["원본"]
        assert r["시트"] == "국수"
        groups[y, r["과목"]].append(r)
    assert set(groups) == set(grades) == {
        (y, subject) for y in (2021, 2022, 2023, 2025)
        for subject in ("국어", "수학")
    }
    assert set(sources) == {2021, 2022, 2023, 2025}
    assert len(rows) == 750
    for (y, subject), rs in groups.items():
        rs.sort(key=lambda r: int(r["표준점수"]), reverse=True)
        scores = [int(r["표준점수"]) for r in rs]
        assert len(scores) == len(set(scores))
        assert all(0 <= s <= 200 for s in scores)
        total = int(sources[y][subject + "_공표응시자"])
        assert total > 0
        cum = 0
        for r in rs:
            male, female, count = (int(r[k]) for k in ("남자", "여자", "인원"))
            assert min(male, female, count) >= 0 and male + female == count
            cum += count
            assert int(r["누적인원"]) == cum
            assert int(r["과목응시자"]) == total
        assert cum == total
        gs = sorted(grades[y, subject], key=lambda r: int(r["등급"]))
        assert [int(r["등급"]) for r in gs] == list(range(1, 10))
        assert int(gs[0]["상한_미포함"]) == 201
        assert int(gs[-1]["하한_포함"]) == 0
        assert all(int(a["하한_포함"]) == int(b["상한_미포함"])
                   for a, b in zip(gs, gs[1:]))
        for g in gs:
            lo, hi = int(g["하한_포함"]), int(g["상한_미포함"])
            n = sum(int(r["인원"]) for r in rs if lo <= int(r["표준점수"]) < hi)
            assert n == int(g["공표인원"]) == int(g["도수_합산인원"])
        assert sum(int(g["공표인원"]) for g in gs) == total
    print("OK: 750 CSAT standard-score rows, 8 distributions, 72 grade checks")


if __name__ == "__main__":
    main()
