"""Analyze the selected annual means, failure rates and round-level dietitian statistics."""
from collections import defaultdict
from fractions import Fraction
from statistics import mean

from period_stats import ROOT, read_table, save_tables, summarize_indicator, year_list

DATA = ROOT / "data/processed/summary"
OUT = ROOT / "results/summary"
RATE = "과락률"
MEAN = "평균"
SD = "표준편차"
IDS = {"EX-003", "EX-004", "EX-013", "EX-014", "EX-017", "EX-018", "EX-056", "EX-073"}


def selected_metrics():
    selected = {}
    for row in read_table(ROOT / "data/metadata/exam_indicator_review.csv"):
        if row["조사_ID"] not in IDS or row["선정_여부"] != "선정":
            continue
        exam, subject = row["시험_차수"], row["과목_집단"]
        if row["조사_ID"] == "EX-073":
            exam = "TOEIC L&R"
        label = row["분석_지표"]
        metric = SD if "표준편차" in label else RATE if "과락" in label else MEAN
        key = (exam, subject, metric)
        assert key not in selected
        selected[key] = (row["분석_수준"], set(map(int, row["확인_시행연도"].split("·"))))
    return selected


def annual_observations():
    series = defaultdict(dict)
    for row in read_table(DATA / "professional.csv"):
        exam = f'{row["시험"]} {row["차수"]}차'
        subject, year = row["과목"], int(row["시행연도"])
        n, fails = int(row["과목응시자"]), int(row["원표과락인원"])
        assert 0 <= fails <= n and n > 0 and not row["구분"]
        values = [(MEAN, Fraction(row["응시자평균"]))]
        if row["분석_과락률_pct"]:
            rate = Fraction(row["분석_과락률_pct"])
            assert abs(rate - Fraction(100 * fails, n)) <= Fraction(1, 2_000_000)
            values.append((RATE, rate))
        else:
            assert (exam, subject, year) == ("세무사 1차", "상법", 2019)
        for metric, value in values:
            cells = series[exam, subject, metric]
            assert year not in cells
            cells[year] = (value, n, fails if metric == RATE else None)
    for row in read_table(DATA / "toeic_annual.csv"):
        year = int(row["시행연도"])
        cells = series["TOEIC L&R", "국내 정기시험 연간", MEAN]
        assert year not in cells
        cells[year] = (Fraction(row["평균"]), None, None)
    return series


def rounds(tables, selected):
    rows = read_table(DATA / "dietitian.csv")
    by_round = {int(r["회차"]): r for r in rows}
    assert len(rows) == len(by_round) == 10 and set(by_round) == set(range(40, 50))
    expected_years = {int(r["표기연도"]) for r in rows}
    for metric in (MEAN, SD):
        assert selected["영양사", "영양사", metric] == ("L2", expected_years)
        values = {}
        for k, row in sorted(by_round.items()):
            assert row["만점"] == "220"
            values[k] = Fraction(row[metric])
            tables["dietitian_rounds"].append(dict(회차=k, 시행연도=row["표기연도"], 지표=metric,
                                                 값=values[k], 단위="점", 수준="L2"))
        for older, newer in ((a, b) for a in range(40, 47) for b in range(47, 50)):
            tables["dietitian_pairs"].append(dict(지표=metric, 과거회차=older, 최근회차=newer,
                                                과거시행연도=by_round[older]["표기연도"], 최근시행연도=by_round[newer]["표기연도"],
                                                과거값=values[older], 최근값=values[newer],
                                                차이_점=values[newer]-values[older]))
        for label, past in (("공통", range(44, 47)), ("전체과거", range(40, 47))):
            for end in (48, 49):
                recent = range(47, end + 1)
                a, b = [values[k] for k in past], [values[k] for k in recent]
                # Score means may be described at equal round weight. A pooled SD is unidentified.
                old_mean = mean(a) if metric == MEAN else None
                new_mean = mean(b) if metric == MEAN else None
                tables["dietitian_periods"].append(dict(비교=label + by_round[end]["표기연도"],
                    지표=metric, 과거회차=year_list(past), 최근회차=year_list(recent),
                    과거시행연도=year_list(by_round[k]["표기연도"] for k in past),
                    최근시행연도=year_list(by_round[k]["표기연도"] for k in recent),
                    과거최소=min(a), 과거최대=max(a), 최근최소=min(b), 최근최대=max(b),
                    과거회차평균=old_mean, 최근회차평균=new_mean,
                    차이_점=new_mean-old_mean if metric == MEAN else None))


def main():
    selected = selected_metrics()
    observations = annual_observations()
    assert set(observations) | {("영양사", "영양사", m) for m in (MEAN, SD)} == set(selected)
    tables = defaultdict(list)
    for key, cells in sorted(observations.items()):
        exam, subject, metric = key
        level, available = selected[key]
        assert set(cells) == available, key
        base = dict(시험=exam, 과목=subject, 지표=metric, 수준=level, 자료범위="기본",
                    차이단위="%p" if metric == RATE else "점")
        series = {y: cells[y][0] for y in sorted(cells)}
        for y, value in series.items():
            tables["annual"].append(dict(**base, 시행연도=y, 값=value, 과목응시자=cells[y][1],
                                         과락인원=cells[y][2],
                                         전년차=value-series[y-1] if y-1 in series else None))
        summarize_indicator(tables, base, series, omit=True)
        if exam == "관세사 1차":
            restricted = {y: v for y, v in series.items() if y not in (2018, 2019)}
            summarize_indicator(tables, dict(base, 수준="L2", 자료범위="2018·2019 제외"), restricted)
        if exam == "TOEIC L&R":
            restricted = {y: v for y, v in series.items() if y != 2016}
            summarize_indicator(tables, dict(base, 자료범위="개편 포함 2016 제외"), restricted)
    rounds(tables, selected)
    save_tables(OUT, tables)
    print(f"{len(observations)} annual indicators, 10 dietitian rounds, {len(selected)} selected metrics")


if __name__ == "__main__":
    main()
