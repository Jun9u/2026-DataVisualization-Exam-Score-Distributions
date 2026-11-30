"""Check the published, already transcribed CSAT/CPA input tables."""
import csv
import re
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data/processed/primary"


def read(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def check_cpa(rows, sources):
    files_by_year = {int(r["시행연도"]): r["원자료"] for r in sources}
    groups = defaultdict(list)
    for row in rows:
        year = int(row["시행연도"])
        if files_by_year.get(year) != row["원자료"]:
            raise ValueError(f"CPA {year}: source does not match the exam year")
        groups[year, row["과목_평균"]].append(row)

    common = {"경영학", "경제원론", "세법개론", "회계학", "전과목 평균"}
    expected = {(year, subject) for year in range(2016, 2026)
                for subject in common | {"기업법" if year == 2025 else "상법"}}
    if groups.keys() != expected:
        raise ValueError(f"CPA subject/year mismatch: missing={expected - groups.keys()}, "
                         f"unexpected={groups.keys() - expected}")

    # An empty exclusive upper bound denotes the final 90–100 inclusive bin.
    bounds = [(lo, str(lo + 10)) for lo in range(0, 90, 10)] + [(90, "")]
    for (year, subject), group in groups.items():
        group.sort(key=lambda r: int(r["하한_이상"]))
        if [(int(r["하한_이상"]), r["상한_미만"]) for r in group] != bounds:
            raise ValueError(f"CPA {year} {subject}: invalid 10-point bin boundaries")
        n = int(group[0]["응시자"])
        counts = [int(r["구간인원"]) for r in group]
        if n <= 0 or any(int(r["응시자"]) != n for r in group):
            raise ValueError(f"CPA {year} {subject}: inconsistent denominator")
        if min(counts) < 0 or sum(counts) != n:
            raise ValueError(f"CPA {year} {subject}: invalid bin counts")
        for i, row in enumerate(group):
            if sum(counts[i:]) != int(row["하한이상_누적인원"]):
                raise ValueError(f"CPA {year} {subject}: invalid cumulative count at {bounds[i][0]}")
            percent = round(Decimal(100 * counts[i]) / n, 6)
            if Decimal(row["구간비율_pct"]) != percent:
                raise ValueError(f"CPA {year} {subject}: incorrect percentage at {bounds[i][0]}")


def main():
    csat = read("csat.csv")
    refs = {(r["과목"], int(r["시행연도"])): int(r["대조값"])
            for r in read("denominators.csv")}
    csources = {r["출처ID"] for r in read("csat_sources.csv")}
    groups = defaultdict(list)
    for r in csat:
        y = int(r["시행연도"])
        assert r["회차_학년도"] == f"{y+1}학년도"
        assert r["출처ID"] in csources
        groups[(r["과목_모집단"], y)].append(r)
    assert len(csat) == 171 and len(groups) == len(refs) == 19
    for key, rs in groups.items():
        rs.sort(key=lambda r: int(r["원표내_순서"]))
        assert [int(r["원표내_순서"]) for r in rs] == list(range(1, 10))
        assert {int(r["분모"]) for r in rs} == {refs[key]}
        counts = [int(r["구간인원"]) for r in rs]
        assert min(counts) >= 0 and sum(counts) == refs[key]
        bounds = sorted(tuple(map(int, re.fullmatch(r"\d등급 \((\d+)~(\d+)점\)", r["구간"]).groups())) for r in rs)
        assert bounds[0][0] == 0
        assert all(left[1] + 1 == right[0] for left, right in zip(bounds, bounds[1:]))
    check_cpa(read("cpa.csv"), read("cpa_sources.csv"))
    print("OK: CSAT 19 distributions, CPA 60 distributions (2025 separate)")


if __name__ == "__main__":
    main()
