"""Describe annual thresholds and score distributions, with comparable scales kept separate."""
from collections import defaultdict
from dataclasses import dataclass
from fractions import Fraction
from statistics import mean
import sys

from analyze_primary import CS, CPA, read_sources, thresholds
from period_stats import ROOT, period_info, read_table, save_tables, summarize_indicator, windows

sys.path.insert(0, str(ROOT / "src/preprocess"))
import check_csat_standard
import check_distributions
import check_primary

DATA = ROOT / "data/processed"
OUT = ROOT / "results/distributions"
JULY = "고3 7월 학력평가"
LEET = "LEET"
STANDARD = "수능 표준점수"


@dataclass(frozen=True, order=True)
class Band:
    low: int
    high: int
    end: str
    label: str


def score_band(low, width, maximum=None):
    high = low + width
    end = "이하" if high == maximum else "미만"
    return Band(low, high, end, f"{low} 이상 {high} {end}")


@dataclass
class Observation:
    n: int
    counts: dict
    indicators: dict
    observed: set

    def __post_init__(self):
        assert self.n > 0 and sum(self.counts.values()) == self.n
        assert min(self.counts.values()) >= 0 and self.observed <= self.counts.keys()
        assert all(0 <= n <= self.n for n in self.indicators.values())


def all_series():
    data = defaultdict(dict)
    for (exam, subject, y), rows in read_sources().items():
        n = rows[0][6]
        counts = {Band(lo, hi, end, label): count for _, lo, hi, end, label, count, *_ in rows}
        indicators = {label: sum(c for band, c in counts.items() if band.low >= cut)
                      for cut, label, _ in thresholds(exam, subject)}
        level = "별도" if exam == CPA and y == 2025 else "L1"
        grid = "10점" if exam == CPA else "9등급"
        data[exam, subject, level, grid][y] = Observation(n, counts, indicators, set(counts))

    grouped = defaultdict(list)
    for r in read_table(DATA / "distributions/july_grades.csv"):
        grouped[r["과목"], int(r["시행연도"])].append(r)
    for (subject, y), rows in grouped.items():
        cuts = check_distributions.JULY_CUTOFFS[subject]
        counts = {}
        for r in rows:
            grade = int(r["등급"])
            top = (100 if subject == "영어" else 50) if grade == 1 else cuts[grade-2]-1
            counts[Band(int(r["구분점수"]), top, "이하", f"{grade}등급")] = int(r["인원"])
        indicators = {label: sum(c for band, c in counts.items() if band.low >= cut)
                      for cut, label, _ in thresholds(CS, subject)}
        data[JULY, subject, "L1", "9등급"][y] = Observation(
            int(rows[0]["과목응시자"]), counts, indicators, set(counts))

    grouped.clear()
    for r in read_table(DATA / "primary/csat_standard.csv"):
        grouped[r["과목"], int(r["시행연도"])].append(r)
    for (subject, y), rows in grouped.items():
        scores = {int(r["표준점수"]): int(r["인원"]) for r in rows}
        n = int(rows[0]["과목응시자"])
        indicators = {"120점 이상": sum(c for s, c in scores.items() if s >= 120),
                      "140점 이상": sum(c for s, c in scores.items() if s >= 140),
                      "80점 이하": sum(c for s, c in scores.items() if s <= 80)}
        for width in (10, 5):
            counts = {score_band(lo, width, 200): 0 for lo in range(0, 200, width)}
            observed = set()
            for score, c in scores.items():
                lo = min(score // width * width, 200 - width)
                band = score_band(lo, width, 200)
                counts[band] += c
                observed.add(band)
            data[STANDARD, subject, "L2", f"{width}점"][y] = Observation(
                n, counts, indicators if width == 10 else {}, observed)

    grouped.clear()
    for r in read_table(DATA / "distributions/leet.csv"):
        grouped[r["과목"], int(r["시행연도"])].append(r)
    for (subject, y), rows in grouped.items():
        n = int(rows[0]["과목유효성적자"])
        observed = {score_band(int(Fraction(r["하한_포함"])), 5): int(r["인원"]) for r in rows}
        first, stop = check_distributions.LEET_BOUNDS[y][subject]
        assert {b.low for b in observed} == set(range(first, stop, 5)) and sum(observed.values()) == n
        bounds = [subjects[subject] for year, subjects in check_distributions.LEET_BOUNDS.items()
                  if (year == 2018) == (y == 2018)]
        lower, upper = min(b[0] for b in bounds), max(b[1] for b in bounds)
        counts = {band: observed.get(band, 0) for band in
                  (score_band(low, 5) for low in range(lower, upper, 5))}
        level = "별도" if y == 2018 else "L2"
        cut = 60 if subject == "언어이해" else 80
        indicators = {} if y == 2018 else {f"{cut}점 이상": sum(c for b, c in counts.items() if b.low >= cut)}
        data[LEET, subject, level, "5점"][y] = Observation(n, counts, indicators, set(observed))
    return data


def tvd(deltas):
    assert sum(deltas) == 0
    value = sum(map(abs, deltas)) / 2
    assert 0 <= value <= 100
    return value


def analyze_shapes(tables, base, observations):
    years = sorted(observations)
    bands = sorted(observations[years[0]].counts)
    shapes = {}
    for y in years:
        obs = observations[y]
        assert sorted(obs.counts) == bands
        shapes[y] = {b: Fraction(100 * obs.counts[b], obs.n) for b in bands}
        assert sum(shapes[y].values()) == 100
        for b in bands:
            source = "원표 집계"
            if b not in obs.observed:
                source = "원표 범위 밖·총계 검증" if base["시험"] == LEET else "해당 점수 관측 없음"
            tables["annual_bins"].append(dict(**base, 시행연도=y, 구간=b.label, 하한=b.low, 상한=b.high,
                상한조건=b.end, 인원=obs.counts[b], 분모=obs.n, 비율_pct=shapes[y][b], 집계=source))
    if base["수준"] == "별도":
        return

    annual_tv = {y: tvd([shapes[y][b]-shapes[y-1][b] for b in bands]) for y in years if y-1 in shapes}
    historical = [v for y, v in annual_tv.items() if y <= 2022] if base["수준"] == "L1" else []
    if historical:
        assert len(historical) >= 4
    for y, v in annual_tv.items():
        peak = max(historical) if historical and y >= 2023 else None
        tables["annual_tvd"].append(dict(**base, 이전연도=y-1, 시행연도=y, TVD_pp=v, 과거최대_pp=peak,
            과거최대비교=("초과" if v > peak else "동일" if v == peak else "이내") if peak is not None else None))

    for label, old, recent in windows(years):
        info = period_info(label, old, recent, shapes)
        changes = {}
        past_shape, recent_shape = {}, {}
        if info["상태"] == "산출":
            for b in bands:
                before = mean(shapes[y][b] for y in old)
                after = mean(shapes[y][b] for y in recent)
                past_shape[b], recent_shape[b] = before, after
                changes[b] = after-before
                tables["period_bins"].append(dict(**base, 비교=label, 구간=b.label, 과거평균_pct=before,
                                                  최근평균_pct=after, 차이_pp=changes[b]))
        peak = max(changes, key=changes.get) if changes else None
        trough = min(changes, key=changes.get) if changes else None
        tables["period_tvd"].append(dict(**base, **info, TVD_pp=tvd(list(changes.values())) if changes else None,
            최대증가구간=peak.label if peak else None, 증가_pp=changes.get(peak),
            최대감소구간=trough.label if trough else None, 감소_pp=changes.get(trough)))

        if changes and base["수준"] == "L1":
            for dropped in (*old, *recent):
                from_past = dropped in old
                size = len(old) if from_past else len(recent)
                original = past_shape if from_past else recent_shape
                reduced = {b: (size * original[b] - shapes[dropped][b]) / (size - 1) for b in bands}
                left, right = (reduced, recent_shape) if from_past else (past_shape, reduced)
                tables["omit_tvd"].append(dict(**base, 비교=label, 제외연도=dropped,
                    남은과거수=len(old)-int(from_past), 남은최근수=len(recent)-int(not from_past),
                    기준TVD_pp=tvd(list(changes.values())),
                    제외후TVD_pp=tvd([right[b] - left[b] for b in bands])))


def main():
    check_primary.main()
    check_csat_standard.main()
    check_distributions.main()
    tables = defaultdict(list)
    for (exam, subject, level, grid), observations in sorted(all_series().items()):
        base = dict(시험=exam, 과목=subject, 수준=level, 구간체계=grid)
        analyze_shapes(tables, base, observations)
        metrics = next(iter(observations.values())).indicators.keys()
        assert all(o.indicators.keys() == metrics for o in observations.values())
        for metric in metrics:
            series = {}
            for y, obs in sorted(observations.items()):
                count = obs.indicators[metric]
                series[y] = Fraction(100 * count, obs.n)
                tables["annual"].append(dict(**base, 지표=metric, 시행연도=y, 인원=count, 분모=obs.n,
                    비율_pct=series[y], 전년차_pp=series[y]-series[y-1] if y-1 in series else None))
            if level != "별도":
                summarize_indicator(tables, dict(**base, 지표=metric), series, omit=level == "L1")
    save_tables(OUT, tables)


if __name__ == "__main__":
    main()
