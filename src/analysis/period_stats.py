"""Calendar-year comparisons for the selected series. Use exact values until CSV output."""
import csv
from fractions import Fraction
from pathlib import Path
from statistics import mean

if __package__:
    from .exam_order import row_key
else:
    from exam_order import row_key

ROOT = Path(__file__).resolve().parents[2]


def read_table(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def save_tables(directory, tables):
    directory.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        if "시험" in rows[0]:
            rows = sorted(rows, key=row_key)
        with (directory / (name + ".csv")).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            for row in rows:
                writer.writerow({k: f"{float(v):.8f}" if isinstance(v, Fraction) else v
                                 for k, v in row.items()})


def year_list(years):
    return " ".join(str(y) for y in years)


def windows(years):
    """A missing fixed year invalidates that window. The full baseline uses observed years."""
    past = tuple(sorted(y for y in years if y <= 2022))
    for label, old in (("공통", (2020, 2021, 2022)), ("전체과거", past)):
        for recent in ((2023, 2024), (2023, 2024, 2025)):
            yield label + str(recent[-1]), old, recent


def period_info(label, old, recent, series):
    missing = sorted((set(old) | set(recent)) - series.keys())
    status = "산출" if not missing else "비교 불가 (누락·체계 외 " + year_list(missing) + ")"
    return dict(비교=label, 과거연도=year_list(old), 최근연도=year_list(recent), 상태=status)


def history_rows(base, changes):
    past = {y: v for y, v in changes.items() if y <= 2022}
    assert len(past) >= 4, base
    lo, hi, peak = min(past.values()), max(past.values()), max(map(abs, past.values()))
    for y, value in changes.items():
        if y >= 2023:
            yield dict(**base, 이전연도=y-1, 시행연도=y, 전년차=value, 과거쌍수=len(past),
                       과거최소=lo, 과거최대=hi, 과거최대절대=peak,
                       방향판정="하회" if value < lo else "상회" if value > hi else "범위 내",
                       절대크기="초과" if abs(value) > peak else "동일" if abs(value) == peak else "이내")


def summarize_indicator(tables, base, series, *, omit=False):
    changes = {y: series[y] - series[y-1] for y in sorted(series) if y-1 in series}
    if base["수준"] == "L1":
        assert sum(y <= 2022 for y in series) >= 5 and sum(y >= 2023 for y in series) >= 2
        tables["history"].extend(history_rows(base, changes))
    for label, old, recent in windows(series):
        info = period_info(label, old, recent, series)
        valid = info["상태"] == "산출"
        before = mean(series[y] for y in old) if valid else None
        after = mean(series[y] for y in recent) if valid else None
        delta = after - before if valid else None
        tables["periods"].append(dict(**base, **info, 과거평균=before, 최근평균=after, 차이=delta))
        if not valid or not omit:
            continue
        for dropped in (*old, *recent):
            left = [series[y] for y in old if y != dropped]
            right = [series[y] for y in recent if y != dropped]
            if not left or not right:
                continue
            change = mean(right) - mean(left)
            tables["omit_year"].append(dict(**base, 비교=label, 제외연도=dropped,
                                            남은과거수=len(left), 남은최근수=len(right),
                                            기준차이=delta, 제외후차이=change))
