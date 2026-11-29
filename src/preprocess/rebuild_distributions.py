"""Rebuild both distributions from the published XLS, XLSX, PDF and HWP tables."""
import argparse
import io
import re
import subprocess
from collections import defaultdict
from contextlib import closing
from xml.etree import ElementTree

import openpyxl
import xlrd
from hwp5.xmlmodel import Hwp5File
from source_io import ROOT, Sources, publish, read_rows

DATA = ROOT / "data/processed/distributions"
SOURCES = Sources(DATA)
SUBJECTS = ("언어이해", "추리논증")
PAGES = {
    "a171990bf0e56763": (2020, 42), "cfab48aa9706b84c": (2022, 8),
    "46b009e9371e09ef": (2018, 36), "6417abfe7aa034f3": (2019, 36),
    "93cf9dbb05b721bd": (2023, 30), "8220d21c1fb2556c": (2024, 13),
    "3622e1fea9ab89a6": (2025, 8),
}
BAND = re.compile(r"(\d+\.\d+)\s*이상\s*[∼～~〜–-]\s*(\d+\.\d+)\s*미만")


def july(original):
    path = SOURCES.path(original)
    year = int(path.stem.split("_")[1])
    if path.suffix == ".xls":
        book = xlrd.open_workbook(path)
        sheets = {s.name.replace(" ", ""): list(s.get_rows()) for s in book.sheets()}
        sheets = {k: [[c.value for c in row] for row in v] for k, v in sheets.items()}
    else:
        with closing(openpyxl.load_workbook(path, read_only=True, data_only=True)) as book:
            sheets = {s.title.replace(" ", ""): list(s.values) for s in book}
    grades = sheets["영역별등급구분점수"]
    means = next(v for k, v in sheets.items() if "평균" in k)
    output = []
    for subject in ("영어", "한국사"):
        total = next(int(row[3]) for row in means if row[1] == subject)
        data = [(i, r) for i, r in enumerate(grades, 1)
                if r[0] == subject and str(r[2]) in list("123456789")]
        assert len(data) == 9 and sum(int(r[4]) for _, r in data) == total
        for i, r in data:
            output.append((year, 7, subject, int(r[2]), int(r[3]), int(r[4]), total, original, i))
    return output


def pdf_groups(path, page):
    text = subprocess.check_output(["pdftotext", "-f", str(page), "-l", str(page), "-layout", str(path), "-"]).decode()
    totals = re.search(r"계\s+([\d,]+)\s+100\.0\s*[-–]?\s+([\d,]+)\s+100\.0", text)
    totals = [int(n.replace(",", "")) for n in totals.groups()]
    groups = defaultdict(list)
    for line in text.splitlines():
        band = BAND.search(line)
        if not band:
            continue
        values = list(re.finditer(r"(?<!\S)([\d,]+|-)\s+(\d+\.\d+|-)\s+(\d+\.\d+|-)(?!\S)", line[band.end():]))
        for value in values[:2]:
            if value.start() <= 82:
                index = int(value.start() > 30)
                groups[index].append((*map(float, band.groups()), int(value[1].replace(",", "").replace("-", "0")),
                                      totals[index], float(value[2]) if value[2] != "-" else 0))
    return groups


def hwp_groups(path):
    xml = io.BytesIO()
    with closing(Hwp5File(str(path))) as book:
        book.xmlevents().dump(xml)
    tables = []
    for table in ElementTree.fromstring(xml.getvalue()).iter("TableControl"):
        cells = ["".join(c.itertext()).strip() for c in table.iter("TableCell")]
        if cells[:2] == ["표준점수", "빈도(명)"]:
            assert len(cells) % 4 == 0 and cells[-4] == "계"
            total = int(cells[-3].replace(",", ""))
            rows = []
            for i in range(4, len(cells)-4, 4):
                bounds = BAND.fullmatch(cells[i]).groups()
                rows.append((*map(float, bounds), int(cells[i+1].replace(",", "")), total, float(cells[i+2])))
            tables.append(rows)
    assert [rs[0][3] for rs in tables] == [12595, 12571]
    return dict(enumerate(tables))


def main(write):
    july_rows = []
    for ref in sorted(read_rows(DATA / "july_sources.csv"), key=lambda r: r["파일"]):
        july_rows.extend(july(ref["파일"]))
    leet = []
    for stem, (year, page) in [*PAGES.items(), ("inus20210818095337", (2021, None))]:
        original = f"raw/web/{stem}.pdf" if page else f"raw/leet/{stem}.hwp"
        path = SOURCES.path(original)
        groups = pdf_groups(path, page) if page else hwp_groups(path)
        for index, rows in groups.items():
            assert sum(r[2] for r in rows) == rows[0][3]
            for record in rows:
                locator = page or ""
                leet.append(("2018 이전체계(별도)" if year == 2018 else "2019 이후체계", year,
                             SUBJECTS[index], *record, original, locator))
    publish(DATA / "july_grades.csv", "시행연도 월 과목 등급 구분점수 인원 과목응시자 원본 등급시트행".split(), july_rows, write)
    publish(DATA / "leet.csv", "점수체계 시행연도 과목 하한_포함 상한_미포함 인원 과목유효성적자 공표비율 원본 PDF쪽".split(), leet, write)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    main(parser.parse_args().write)
