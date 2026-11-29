"""Rebuild selected professional, TOEIC and dietitian score statistics from source tables."""
import argparse
from functools import lru_cache
from pathlib import Path
import re
import subprocess

import xlrd
from hwp_text import extract
from source_io import ROOT, Sources, publish, read_rows
from summary_web import normalized, professional_web, toeic_mean

DATA = ROOT / "data/processed/summary"
LAYOUT = DATA / "source_layout"
SOURCES = Sources(DATA)


@lru_cache(maxsize=None)
def hwp_tokens(path):
    return [normalized(v) for v in extract(path).splitlines() if v.strip()]


@lru_cache(maxsize=None)
def web_table(path):
    return professional_web(path.name, path.read_bytes())


def professional():
    rows = []
    paths = {r["source_url"]: r["path"][5:] for r in SOURCES.records.values() if "/web_" in r["path"]}
    for layout in read_rows(LAYOUT / "professional.csv"):
        exam,stage,year,group,subject,mode,original,cell,fmt = layout.values()
        path = SOURCES.path(paths.get(original, original))
        if path.suffix == ".html":
            key = year+" "+subject if stage=="1" else subject
            values = web_table(path)[key]
        elif path.suffix == ".csv":
            sheet_name = year[2:] + "년"
            index = int(re.search(r"(\d+)행", cell)[1])
            record, = [row for row in read_rows(path) if row["시트"] == sheet_name and int(row["행"]) == index]
            assert normalized(record["과목"]) == normalized(subject)
            values = [float(record[key]) for key in ("응시자", "평균", "과락인원", "과락률")]
        elif path.suffix == ".xls":
            sheet = xlrd.open_workbook(path).sheet_by_name(year[2:]+"년")
            index = int(re.search(r"(\d+)행",cell)[1])-1
            line = sheet.row_values(index)
            assert normalized(line[1]) == normalized(subject)
            values = [line[i] for i in (4,11,14,18)]
        else:
            tokens = hwp_tokens(path)
            matches = [tokens[i+1:i+5] for i,x in enumerate(tokens)
                       if x==normalized(subject) and len(tokens)>i+4 and
                       all(re.fullmatch(r"\d+(?:\.\d+)?",t) for t in tokens[i+1:i+5])]
            if len(matches)!=1:
                raise ValueError((path.name, subject, matches))
            values = matches[0]
        n,mean,fails,rate = values
        if (exam,year,subject,n) == ("세무사","2022","행정소송법","6.977"):
            assert int(fails)==1364 and float(rate)==19.55
            n=6977
        n,fails = int(n),int(fails)
        assert 0<=fails<=n and n>0
        calc=round(100*fails/n,6)
        if fmt=="없음":
            reported=""
            status="인원범위 정상"
        else:
            reported=f"{float(rate):.2f}" if fmt=="두자리" else float(rate)
            digits=len(str(rate).split(".")[1]) if "." in str(rate) else 0
            status="일치" if abs(float(rate)-100*fails/n)<=0.5*10**-digits+1e-8 else "공표율과 재계산 차이"
        excluded=(exam,stage,year,subject)==("세무사","1","2019","상법")
        rows.append((exam,stage,year,group,subject,n,float(mean),fails,reported,calc,status,mode,original,cell,
                     "" if excluded else calc, "원표 불일치로 제외" if excluded else "인원기준 재계산"))
    return rows


def toeic():
    rows=[]
    for r in read_rows(LAYOUT/"toeic_annual.csv"):
        y=int(r["시행연도"])
        source=r["원본"] if y!=2016 else "raw/language/toeic2016.html"
        path=SOURCES.path(source)
        if y==2017:
            text=subprocess.check_output(["pdftotext","-layout",str(path),"-"]).decode()
            mean=int(re.search(r"TOEIC 평균\s*(\d+)점",text)[1])
        else:
            mean=toeic_mean(y,path.read_bytes())
        rows.append((y,mean,r["집단"],r["출처"],r["원본"],r["수집일"]))
    return rows


def dietitian():
    rows=[]
    for r in read_rows(LAYOUT/"dietitian.csv"):
        page=r["PDF쪽"]
        text=subprocess.check_output(["pdftotext","-f",page,"-l",page,"-layout",str(SOURCES.path(r["원본"])),"-"]).decode()
        pattern=rf"^\s*(?:제\s*)?{r['회차']}\s*회(?:※|\*)?\s+{r['표기연도']}[.\d]*\s+[\d.]+\s+([\d.]+)\s+([\d.]+)"
        match=re.search(pattern,text,re.MULTILINE)
        if not match:raise ValueError((r["원본"],page,r["회차"]))
        rows.append((r["직종"],r["표기연도"],r["회차"],r["만점"],*map(float,match.groups()),
                     r["원본"],page,r["출처"],r["원보고서"]))
    return rows


def main(write):
    tables = [
        ("professional","시험 차수 시행연도 구분 과목 과목응시자 응시자평균 원표과락인원 원표과락률 인원기준비율 검산 판독 원본 표위치 분석_과락률_pct 과락률_사용상태",professional()),
        ("toeic_annual","시행연도 평균 집단 출처 원본 수집일",toeic()),
        ("dietitian","직종 표기연도 회차 만점 평균 표준편차 원본 PDF쪽 출처 원보고서",dietitian()),
    ]
    for name,fields,rows in tables:
        publish(DATA/(name+".csv"),fields.split(),rows,write)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write",action="store_true")
    main(parser.parse_args().write)
