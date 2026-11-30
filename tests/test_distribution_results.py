"""Cross-check the published analysis against the preliminary results and complete histograms."""
import csv
import unittest
from collections import defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/distributions"


def read(path):
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class DistributionResults(unittest.TestCase):
    def test_preliminary_periods(self):
        labels = {"고정 과거": "공통2024", "전체 과거": "전체과거2024",
                  "고정 과거·2025 포함": "공통2025", "전체 과거·2025 포함": "전체과거2025"}
        actual = {(r["시험"], r["과목"], r["지표"], r["비교"]): r
                  for r in read(OUT / "periods.csv")}
        for r in read(ROOT / "results/primary/03_periods.csv"):
            row = actual[r["시험"], r["과목"], r["지표"], labels[r["비교"]]]
            self.assertEqual(row["차이"], r["차이_pp"])

    def test_tvd_as_histogram_intersection(self):
        annual = defaultdict(dict)
        for r in read(OUT / "annual_bins.csv"):
            key = (r["시험"], r["과목"], r["수준"], r["구간체계"], int(r["시행연도"]))
            self.assertNotIn(r["구간"], annual[key])
            annual[key][r["구간"]] = 100 * int(r["인원"]) / int(r["분모"])
        for bins in annual.values():
            self.assertAlmostEqual(sum(bins.values()), 100)
        for r in read(OUT / "period_tvd.csv"):
            if r["상태"] != "산출":
                self.assertEqual(r["TVD_pp"], "")
                continue
            key = (r["시험"], r["과목"], r["수준"], r["구간체계"])
            left, right = ([annual[(*key, int(y))] for y in r[col].split()]
                           for col in ("과거연도", "최근연도"))
            bands = left[0].keys()
            self.assertTrue(all(row.keys() == bands for row in left + right))
            overlap = sum(min(mean(a[b] for a in left), mean(a[b] for a in right)) for b in bands)
            self.assertAlmostEqual(float(r["TVD_pp"]), 100 - overlap, places=7)

    def test_standard_score_edges_and_resolution(self):
        source = read(ROOT / "data/processed/primary/csat_standard.csv")
        finer = defaultdict(int)
        for r in read(OUT / "annual_bins.csv"):
            if r["시험"] == "수능 표준점수" and r["구간체계"] == "5점":
                finer[r["과목"], r["시행연도"], int(r["하한"]) // 10] += int(r["인원"])
        for r in read(OUT / "annual_bins.csv"):
            if r["시험"] == "수능 표준점수" and r["구간체계"] == "10점":
                self.assertEqual(int(r["인원"]), finer[r["과목"], r["시행연도"], int(r["하한"]) // 10])
        for r in read(OUT / "annual.csv"):
            if r["시험"] == "수능 표준점수" and r["지표"] == "80점 이하":
                count = sum(int(s["인원"]) for s in source if s["과목"] == r["과목"]
                            and s["시행연도"] == r["시행연도"] and int(s["표준점수"]) <= 80)
                self.assertEqual(int(r["인원"]), count)

    def test_scope_and_omission(self):
        self.assertEqual({r["수준"] for r in read(OUT / "history.csv")}, {"L1"})
        self.assertTrue(all(r["수준"] != "별도" for r in read(OUT / "period_tvd.csv")))
        for r in read(OUT / "periods.csv"):
            if r["시험"] == "공인회계사 1차" and r["비교"].endswith("2025"):
                self.assertEqual(r["차이"], "")
        deltas = {r["제외연도"]: float(r["제외후차이"]) for r in read(OUT / "omit_year.csv")
                  if (r["시험"], r["과목"], r["지표"], r["비교"]) ==
                  ("고3 7월 학력평가", "영어", "1등급", "공통2024")}
        self.assertLess(deltas["2023"], 0)
        self.assertGreater(deltas["2024"], 0)
