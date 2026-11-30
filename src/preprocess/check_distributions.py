"""Validate selected July grade and LEET score-frequency records."""
import csv
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data/processed/distributions"

JULY_CUTOFFS = {
    "영어": (90, 80, 70, 60, 50, 40, 30, 20, 0),
    "한국사": (40, 35, 30, 25, 20, 15, 10, 5, 0),
}

# First included lower edge and last exclusive upper edge in each published series.
# Explicit dashes retained as zero counts are included; blank outer cells are omitted.
LEET_BOUNDS = {
    2018: {"언어이해": (5, 80), "추리논증": (5, 80)},
    2019: {"언어이해": (5, 95), "추리논증": (5, 95)},
    2020: {"언어이해": (10, 80), "추리논증": (20, 100)},
    2021: {"언어이해": (10, 75), "추리논증": (10, 95)},
    2022: {"언어이해": (5, 75), "추리논증": (10, 95)},
    2023: {"언어이해": (5, 80), "추리논증": (10, 95)},
    2024: {"언어이해": (5, 75), "추리논증": (5, 95)},
    2025: {"언어이해": (5, 75), "추리논증": (5, 95)},
}


def read(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check_july(july, sources):
    groups = defaultdict(list)
    for r in july:
        assert r["원본"] in sources and r["월"] == "7"
        groups[(int(r["시행연도"]), r["과목"])].append(r)
    expected = {(y, subject) for y in range(2017, 2026) for subject in JULY_CUTOFFS}
    if groups.keys() != expected:
        raise ValueError(f"July subject/year mismatch: missing={expected - groups.keys()}, "
                         f"unexpected={groups.keys() - expected}")
    for (year, subject), rs in groups.items():
        actual = sorted((int(r["등급"]), int(r["구분점수"])) for r in rs)
        if actual != list(enumerate(JULY_CUTOFFS[subject], start=1)):
            raise ValueError(f"July {year} {subject}: incorrect grade or raw-score cutoff")
        n = int(rs[0]["과목응시자"])
        assert {int(r["과목응시자"]) for r in rs} == {n}
        counts = [int(r["인원"]) for r in rs]
        assert min(counts) >= 0 and sum(counts) == n > 0


def check_leet(leet, sources):
    groups = defaultdict(list)
    for r in leet:
        assert r["원본"] in sources
        groups[(int(r["시행연도"]), r["과목"])].append(r)
    expected = {(y, subject) for y, subjects in LEET_BOUNDS.items() for subject in subjects}
    if groups.keys() != expected:
        raise ValueError(f"LEET subject/year mismatch: missing={expected - groups.keys()}, "
                         f"unexpected={groups.keys() - expected}")
    for (y, subject), rs in groups.items():
        first, stop = LEET_BOUNDS[y][subject]
        actual = sorted((Decimal(r["하한_포함"]), Decimal(r["상한_미포함"])) for r in rs)
        if actual != [(lo, lo + 5) for lo in range(first, stop, 5)]:
            raise ValueError(f"LEET {y} {subject}: invalid published 5-point bin boundaries")
        n = int(rs[0]["과목유효성적자"])
        assert {int(r["과목유효성적자"]) for r in rs} == {n}
        counts = [int(r["인원"]) for r in rs]
        assert min(counts) >= 0 and sum(counts) == n > 0
        assert {r["점수체계"] for r in rs} == {"2018 이전체계(별도)" if y == 2018 else "2019 이후체계"}


def main():
    check_july(read("july_grades.csv"), {r["파일"] for r in read("july_sources.csv")})
    check_leet(read("leet.csv"), {r["파일"] for r in read("leet_sources.csv")})
    print("OK: 18 July and 16 LEET distributions (2018 separate)")


if __name__ == "__main__":
    main()
