"""Shared source verification and CSV output; paths are relative to the repository."""
import csv
import hashlib
import io
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[2]


def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def matches(record, data):
    if hashlib.sha256(data).hexdigest() == record["sha256"]:
        return True
    if record.get("semantic_sha256"):
        from summary_web import fingerprint
        return fingerprint(Path(record["path"]).name, data) == record["semantic_sha256"]
    return False


class Sources:
    def __init__(self, directory):
        self.records = {r["path"]: r for r in read_rows(directory / "raw_sources.csv")}
        self.verified = {}

    def path(self, original):
        key = "data/" + original
        if key not in self.verified:
            candidates = [ROOT / key, ROOT / "data/manual_sources" / Path(original).relative_to("raw")]
            record = self.records[key]
            for path in candidates:
                if path.is_file() and matches(record, path.read_bytes()):
                    self.verified[key] = path
                    break
            else:
                extract = record.get("public_extract")
                if not extract or any(p.exists() for p in candidates):
                    raise ValueError(f"Missing source or SHA-256 mismatch: {key}")
                path = ROOT / extract
                if hashlib.sha256(path.read_bytes()).hexdigest() != record["extract_sha256"]:
                    raise ValueError(f"Extract SHA-256 mismatch: {path}")
                self.verified[key] = path
        return self.verified[key]


def publish(path, columns, rows, write):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(columns)
    writer.writerows(rows)
    data = buffer.getvalue().encode("utf-8")
    if write:
        with NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
            tmp.write(data)
        Path(tmp.name).replace(path)
    elif not path.exists() or path.read_bytes() != data:
        raise ValueError(f"Rebuilt CSV differs: {path}")
    print(f"{path.name}: {len(rows)} rows")
