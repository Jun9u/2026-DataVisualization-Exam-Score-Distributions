"""Exercise the validation rules on copies of the reviewed CSV rows."""
import unittest
from decimal import Decimal

from src.preprocess import check_distributions as distributions
from src.preprocess import check_primary as primary


class ScoreValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cpa_sources = primary.read("cpa_sources.csv")
        cls.july_sources = {r["파일"] for r in distributions.read("july_sources.csv")}
        cls.leet_sources = {r["파일"] for r in distributions.read("leet_sources.csv")}

    def test_valid_inputs_pass(self):
        primary.check_cpa(primary.read("cpa.csv"), self.cpa_sources)
        distributions.check_july(distributions.read("july_grades.csv"), self.july_sources)
        distributions.check_leet(distributions.read("leet.csv"), self.leet_sources)

    def test_cpa_rejects_wrong_subject_with_same_group_count(self):
        for year, original, replacement in [
            ("2024", "상법", "기업법"), ("2025", "기업법", "상법"),
            ("2016", "전과목 평균", "총점"),
        ]:
            with self.subTest(year=year, original=original):
                rows = primary.read("cpa.csv")
                for r in rows:
                    if r["시행연도"] == year and r["과목_평균"] == original:
                        r["과목_평균"] = replacement
                with self.assertRaisesRegex(ValueError, "CPA subject/year"):
                    primary.check_cpa(rows, self.cpa_sources)

    def test_cpa_rejects_wrong_edges(self):
        for lower, column, bad in [("20", "하한_이상", "21"), ("20", "상한_미만", "29"),
                                   ("90", "상한_미만", "100")]:
            with self.subTest(lower=lower, column=column):
                rows = primary.read("cpa.csv")
                row = next(r for r in rows if r["하한_이상"] == lower)
                row[column] = bad
                with self.assertRaisesRegex(ValueError, "10-point bin boundaries"):
                    primary.check_cpa(rows, self.cpa_sources)

    def test_cpa_rejects_one_unit_in_last_percentage_place(self):
        rows = primary.read("cpa.csv")
        rows[0]["구간비율_pct"] = str(Decimal(rows[0]["구간비율_pct"]) + Decimal("0.000001"))
        with self.assertRaisesRegex(ValueError, "incorrect percentage"):
            primary.check_cpa(rows, self.cpa_sources)

    def test_july_rejects_subject_substitution_in_one_year(self):
        rows = distributions.read("july_grades.csv")
        for r in rows:
            if r["시행연도"] == "2021" and r["과목"] == "영어":
                r["과목"] = "국어"
        with self.assertRaisesRegex(ValueError, "July subject/year"):
            distributions.check_july(rows, self.july_sources)

    def test_july_rejects_wrong_grade_cutoffs(self):
        for subject, grade in [("영어", "2"), ("한국사", "1"), ("한국사", "9")]:
            with self.subTest(subject=subject, grade=grade):
                rows = distributions.read("july_grades.csv")
                row = next(r for r in rows if r["과목"] == subject and r["등급"] == grade)
                row["구분점수"] = str(int(row["구분점수"]) + 1)
                with self.assertRaisesRegex(ValueError, "raw-score cutoff"):
                    distributions.check_july(rows, self.july_sources)

    def test_leet_rejects_subject_substitution_in_one_year(self):
        rows = distributions.read("leet.csv")
        for r in rows:
            if r["시행연도"] == "2021" and r["과목"] == "추리논증":
                r["과목"] = "논술"
        with self.assertRaisesRegex(ValueError, "LEET subject/year"):
            distributions.check_leet(rows, self.leet_sources)

    def test_leet_rejects_gap_overlap_and_off_grid_bin(self):
        for lower, upper in [("60", "64"), ("60", "66"), ("60.5", "65.5")]:
            with self.subTest(lower=lower, upper=upper):
                rows = distributions.read("leet.csv")
                row = next(r for r in rows if r["하한_포함"] == "60.0")
                row["하한_포함"], row["상한_미포함"] = lower, upper
                with self.assertRaisesRegex(ValueError, "5-point bin boundaries"):
                    distributions.check_leet(rows, self.leet_sources)

    def test_leet_rejects_whole_distribution_shift_on_valid_grid(self):
        rows = distributions.read("leet.csv")
        for r in rows:
            if r["시행연도"] == "2021" and r["과목"] == "언어이해":
                for edge in ("하한_포함", "상한_미포함"):
                    r[edge] = str(Decimal(r[edge]) + 5)
        with self.assertRaisesRegex(ValueError, "5-point bin boundaries"):
            distributions.check_leet(rows, self.leet_sources)


if __name__ == "__main__":
    unittest.main()
