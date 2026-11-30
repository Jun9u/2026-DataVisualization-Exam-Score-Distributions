"""Check shared presentation order without changing statistical data."""
import csv
import unittest
from pathlib import Path

from src.analysis.exam_order import presentation_key, row_key

ROOT = Path(__file__).resolve().parents[1]


class ExamOrderTests(unittest.TestCase):
    def test_exam_order(self):
        exams = ["영양사", "LEET", "공인회계사 1차", "수능 본시험", "TOEIC L&R", "세무사 1차"]
        self.assertEqual(sorted(exams, key=presentation_key),
                         ["수능 본시험", "공인회계사 1차", "LEET", "세무사 1차", "TOEIC L&R", "영양사"])
        self.assertLess(presentation_key("수능 본시험", "영어"), presentation_key("수능 본시험", "한국사"))
        self.assertLess(presentation_key("공인회계사 1차", "회계학"), presentation_key("공인회계사 1차", "전과목 평균"))
        self.assertLess(presentation_key("세무사 1차", "민법", "평균"), presentation_key("세무사 1차", "민법", "과락률"))

    def test_output_order(self):
        for folder in ("distributions", "summary", "stability"):
            for path in (ROOT / "results" / folder).glob("*.csv"):
                with path.open(encoding="utf-8-sig", newline="") as stream:
                    reader = csv.DictReader(stream)
                    if "시험" not in reader.fieldnames:
                        continue
                    rows = list(reader)
                self.assertEqual(rows, sorted(rows, key=row_key), str(path))
