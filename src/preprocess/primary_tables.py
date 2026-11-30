"""Readers for the published absolute grade and cumulative score tables."""
import csv
import re
import struct
import subprocess
import zlib

import olefile


def hwp_text(path):
    paragraphs = []
    with olefile.OleFileIO(str(path)) as document:
        compressed = document.openstream("FileHeader").read()[36] & 1
        for entry in document.listdir():
            if entry[0] != "BodyText" or not entry[1].startswith("Section"):
                continue
            data = document.openstream(entry).read()
            if compressed:
                data = zlib.decompress(data, -15)
            offset = 0
            while offset + 4 <= len(data):
                record = struct.unpack_from("<I", data, offset)[0]
                size = record >> 20
                offset += 4
                if size == 4095:
                    size = struct.unpack_from("<I", data, offset)[0]
                    offset += 4
                if record & 1023 == 67:
                    raw = data[offset:offset + size]
                    i = 0
                    letters = []
                    while i + 1 < size:
                        value = int.from_bytes(raw[i:i+2], "little")
                        i += 2
                        if value >= 32:
                            letters.append(chr(value))
                        elif value <= 9 or value in (11,12,14,15,16,17,18,19,20,21,22,23):
                            i += 14
                    paragraphs.append("".join(letters).strip())
                offset += size
    return "\n".join(paragraphs)


def published_rows(path, subject, year, transcriptions):
    if path.suffix == ".jpg":
        return [(int(r["등급"]),r["원표_등급구분점수"],int(r["인원"]),float(r["공표비율"]))
                for r in transcriptions if r["파일"] == path.name]
    title = r"<표\s*[ⅡII]+\s*-\s*\d+>\s*"+subject+r" 영역 등급 구분 원점수"
    if path.suffix == ".hwp":
        section = re.split(title,hwp_text(path))
        assert len(section) > 1, (path, subject)
        cells = re.findall(r"(?:^|\n)([1-9])\n(\d+(?:\s*미만)?)\n([\d,]+)\n(\d+\.\d+)",section[-1])[:9]
    else:
        document = subprocess.check_output(["pdftotext","-layout",str(path),"-"]).decode()
        section = re.split(title, document)
        assert len(section) > 1, (path,subject)
        cells = []
        for line in section[-1].splitlines():
            if year == 2026:
                line = line[:47] if subject == "한국사" else line[48:]
            m = re.match(r"\s*([1-9])\s+(\d+(?:\s*미만)?)\s+([\d,]+)\s+(\d+\.\d+)",line)
            if m and int(m[1]) == len(cells)+1:
                cells.append(m.groups())
            if len(cells) == 9:
                break
    return [(int(g),re.sub(r"\s+","",cut),int(c.replace(",","")),float(p)) for g,cut,c,p in cells]


def get_thresholds(path):
    if path.suffix == '.csv':
        with path.open(encoding='utf-8-sig') as f:
            rows = list(csv.reader(f))
    elif path.suffix == '.pdf':
        s = subprocess.check_output(['pdftotext','-layout',str(path),'-']).decode()
        rows = [[m[1],*m[2].split()] for m in re.finditer(r'^\s*(\d+점\s*이상)\s+([^\n]*)$',s,re.M)]
    else:
        s = hwp_text(path)
        lines = [l.strip() for l in s.splitlines() if l.strip()]
        rows = [[v,*lines[i+1:i+7]] for i,v in enumerate(lines) if re.fullmatch(r'\d+\s*점\s*이상',v)]
    limits = {}
    for row in rows:
        if len(row) != 7 or not re.fullmatch(r'\d+\s*점\s*이상',row[0]):
            continue
        cut = int(re.match(r'\d+',row[0])[0])
        values = [0 if v.strip() in ('-', '―', '–') else int(v.replace(',','')) for v in row[1:]]
        assert cut not in limits
        limits[cut] = values
    assert sorted(limits)==list(range(0,100,10)),path
    return limits
