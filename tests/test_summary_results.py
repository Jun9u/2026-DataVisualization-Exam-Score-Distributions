"""Independent checks for equal weighting, missing years, source sensitivity and exam rounds."""
import csv
import unittest
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/summary"


def read(path):
    with path.open(encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class SummaryResults(unittest.TestCase):
    def test_periods_and_disallowed_years(self):
        annual = {(r["시험"], r["과목"], r["지표"], int(r["시행연도"])): float(r["값"])
                  for r in read(OUT / "annual.csv")}
        self.assertNotIn(("세무사 1차", "상법", "과락률", 2019), annual)
        self.assertIn(("세무사 1차", "상법", "평균", 2019), annual)
        for r in read(OUT / "periods.csv"):
            key = (r["시험"], r["과목"], r["지표"])
            a, b = (list(map(int, r[c].split())) for c in ("과거연도", "최근연도"))
            if r["자료범위"] == "2018·2019 제외":
                self.assertTrue({2018, 2019}.isdisjoint(a))
                self.assertEqual(r["수준"], "L2")
            if r["자료범위"] == "개편 포함 2016 제외":
                self.assertNotIn(2016, a)
            self.assertEqual(r["상태"], "산출")
            change = mean(annual[(*key, y)] for y in b) - mean(annual[(*key, y)] for y in a)
            self.assertAlmostEqual(float(r["차이"]), change, places=7)

    def test_history_and_single_year_omission(self):
        self.assertTrue(all(r["수준"] == "L1" and int(r["과거쌍수"]) >= 4
                            for r in read(OUT / "history.csv")))
        annual = {int(r["시행연도"]): int(r["평균"])
                  for r in read(ROOT / "data/processed/summary/toeic_annual.csv")}
        rows = [r for r in read(OUT / "omit_year.csv")
                if r["시험"] == "TOEIC L&R" and r["비교"] == "공통2024"]
        self.assertEqual({int(r["제외연도"]) for r in rows}, set(range(2020, 2025)))
        for r in rows:
            year = int(r["제외연도"])
            reference = mean(annual[y] for y in (2023, 2024) if y != year)
            reference -= mean(annual[y] for y in (2020, 2021, 2022) if y != year)
            self.assertAlmostEqual(float(r["제외후차이"]), reference, places=7)

    def test_round_statistics(self):
        src = {int(r["회차"]): r for r in read(ROOT / "data/processed/summary/dietitian.csv")}
        self.assertEqual(src[40]["표기연도"], src[41]["표기연도"])
        for r in read(OUT / "dietitian_periods.csv"):
            key = r["지표"]
            for col in ("과거", "최근"):
                rounds = r[col+"회차"].split()
                self.assertEqual(r[col+"시행연도"], " ".join(src[int(k)]["표기연도"] for k in rounds))
                values = [float(src[int(k)][key]) for k in rounds]
                self.assertEqual(float(r[col+"최소"]), min(values))
                self.assertEqual(float(r[col+"최대"]), max(values))
                if key == "표준편차":
                    self.assertEqual(r[col+"회차평균"], "")
                    self.assertEqual(r["차이_점"], "")
                else:
                    self.assertAlmostEqual(float(r[col+"회차평균"]), mean(values), places=7)
        pairs = read(OUT / "dietitian_pairs.csv")
        self.assertEqual(len(pairs), 2 * 7 * 3)
        for r in pairs:
            for col in ("과거", "최근"):
                self.assertEqual(r[col+"시행연도"], src[int(r[col+"회차"])]["표기연도"])
            diff = float(src[int(r["최근회차"])][r["지표"]]) - float(src[int(r["과거회차"])][r["지표"]])
            self.assertAlmostEqual(float(r["차이_점"]), diff)
