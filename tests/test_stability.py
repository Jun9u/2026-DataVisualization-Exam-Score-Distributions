"""Check that stability selection uses only past observations."""
import copy
import unittest
from src.analysis.analyze_stability import baseline, classify, year_seq, base_row, recent_row, BASE_HEADER, REC_HEADER

def example(name, pre, post, level="L1"):
    return dict(exam="test", subject=name, metric="1등급", level=level, family="고정 기준 비율",
                unit="%", scale=100, obs=dict(zip(range(2016, 2016+len(pre)), pre)) |
                dict(zip(range(2023, 2023+len(post)), post)), aggregate=False, time="연도")

class StabilityTests(unittest.TestCase):
    def fixtures(self):
        return [example("low", [20,21,20,21,20,21,20], [25,25,25]),
                example("mid", [20,24,20,24,20,24,20], [15,15,15]),
                example("high", [5,40,5,40,5,40,5], [30,30,30]),
                example("rare", [.1,.2,.1,.2,.1,.2,.1], [1,1,1]),
                example("short", [20,21], [30,31,32], "L2")]

    def test_stability_screen(self):
        by = {r["subject"]: r for r in classify(self.fixtures())}
        self.assertEqual(by["low"]["label"], "저변동 후보")
        self.assertEqual(by["high"]["label"], "보조")
        self.assertEqual(by["rare"]["label"], "희소·포화 보조")
        self.assertEqual(by["short"]["label"], "기간 제한")
        self.assertEqual(by["low"]["pairs"], 6)

    def test_recent_does_not_select(self):
        orig = self.fixtures()
        changed = copy.deepcopy(orig)
        for r in changed:
            for y in r["obs"]:
                if y >= 2023:
                    r["obs"][y] = 99-r["obs"][y]
        fields = ("subject", "label", "peerSd", "peerVol", "relSd", "relVol")
        self.assertEqual([[r[k] for k in fields] for r in classify(orig)],
                         [[r[k] for k in fields] for r in classify(changed)])

    def test_round_calendar_years(self):
        r = dict(example("round", [20, 21], [25, 26], "L2"), exam="영양사",
                 metric="평균", unit="점", scale=220, time="회차",
                 obs={40: 20, 41: 21, 46: 23, 47: 25, 48: 26},
                 years={40: 2017, 41: 2017, 46: 2022, 47: 2023, 48: 2024})
        result = classify([r])[0]
        self.assertEqual(year_seq(result, result["past"]), "2017 2017 2022")
        self.assertEqual(dict(zip(BASE_HEADER, base_row(result)))["과거시행연도"], "2017 2017 2022")
        self.assertEqual(dict(zip(REC_HEADER, recent_row(result)))["최근시행연도"], "2023 2024")
        annual = self.fixtures()[0]
        self.assertEqual(year_seq(annual, [2016, 2017]), "2016 2017")

    def test_gaps_are_not_yearly_differences(self):
        r = self.fixtures()[0]
        del r["obs"][2019]
        self.assertEqual(baseline(r)["pairs"], 4)

if __name__ == "__main__":
    unittest.main()
