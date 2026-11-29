"""Compare user-held originals to the acquisition manifest and selected source cells."""
import argparse
import csv
import hashlib
from contextlib import closing
from pathlib import Path

import openpyxl
import xlrd


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sheets(path):
    if path.suffix == ".xls":
        workbook = xlrd.open_workbook(path)
        return {s.name: tuple(tuple(cell.value for cell in row) for row in s.get_rows()) for s in workbook.sheets()}
    with closing(openpyxl.load_workbook(path, read_only=True, data_only=True)) as workbook:
        return {s.title: tuple(s.values) for s in workbook}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("attachments", type=Path)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    with args.manifest.open(encoding="utf-8") as stream:
        for record in csv.DictReader(stream):
            supplied = args.attachments / record["attachment"]
            downloaded = args.root / record["path"]
            assert digest(supplied) == record["attachment_sha256"]
            assert digest(downloaded) == record["download_sha256"]
            test = record["compare"]
            if test == "bytes":
                assert supplied.read_bytes() == downloaded.read_bytes()
            else:
                original, mirror = sheets(supplied), sheets(downloaded)
                if test == "all_sheets":
                    assert original == mirror
                else:
                    assert original[test] == mirror[test]
            print(supplied.name, test, "OK")


if __name__ == "__main__":
    main()
