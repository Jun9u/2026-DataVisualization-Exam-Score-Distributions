"""Extract only the selected aggregate statistics from a publisher's HTML response."""
import hashlib
import json
import re
from lxml import html


def normalized(value):
    return re.sub(r"\s+", "", value).replace(",", "").strip("%")


def parts(data):
    doc = html.fromstring(data.decode("utf-8", errors="replace"))
    return [[" ".join(cell.text_content().split()) for cell in row.xpath("./th|./td")]
            for row in doc.xpath("//tr")]


def professional_web(filename, data):
    doc = html.fromstring(data.decode("utf-8"))
    tables = doc.xpath("//table")
    result = {}
    if filename == "web_38.html":
        subjects = ["관세법개론","무역영어","내국소비세법","회계학"]
        for subject, table in zip(subjects, tables[2:6]):
            for cells in parts(html.tostring(table, encoding="utf-8")):
                if len(cells) == 6 and cells[1] in ("2018","2019"):
                    result[cells[1]+" "+subject] = [normalized(v) for v in cells[2:6]]
        if len(result) != 8:
            raise ValueError("Missing customs first-stage records")
    else:
        for cells in parts(html.tostring(tables[1], encoding="utf-8"))[1:]:
            if len(cells) == 5 and normalized(cells[1]).isdigit():
                result[normalized(cells[0])] = [normalized(v) for v in cells[1:]]
        if len(result) != 4:
            raise ValueError("Expected four subject rows")
    return result


def toeic_mean(year, data):
    doc = html.fromstring(data.decode("utf-8"))
    text = " ".join(" ".join(doc.xpath("//body//text()[not(ancestor::script) and not(ancestor::style)]")).split())
    if year == 2024:
        pattern = r"평균 성적은 과연 몇 점일까요\?\s*바로\s*(\d+)점"
    else:
        pattern = r"평균[^.]{0,70}?(?<!\d)([6-8]\d\d)\s*점"
    match = re.search(pattern, text)
    if not match or str(year) not in text:
        raise ValueError(f"No published TOEIC mean for {year}")
    return int(match[1])


def fingerprint(filename, data):
    if filename.startswith("web_"):
        facts = professional_web(filename, data)
    else:
        facts = [filename, toeic_mean(int(filename[5:9]), data)]
    return hashlib.sha256(json.dumps(facts, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
