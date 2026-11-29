"""Download selected source snapshots and verify their bytes, including ZIP members."""
import argparse
import csv
import hashlib
import io
import json
import os
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote, urljoin
from source_io import matches
from urllib.request import Request, urlopen
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[2]
LIMIT = 80 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def request_bytes(url, post=None):
    address = quote(url, safe=":/?&=+%#~$@!*'(),;-_")
    request = Request(address, data=post.encode() if post else None,
                      headers={"User-Agent": "Mozilla/5.0", "Accept": "*/*"})
    try:
        response = urlopen(request, timeout=25)
    except HTTPError as exc:
        if exc.code not in (429, 502, 503, 504):
            raise
        response = urlopen(Request(address, data=request.data), timeout=25)
    with response:
        data = response.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("download exceeds size limit")
    return data


def select_member(data, record):
    if matches(record, data):
        return data
    if zipfile.is_zipfile(io.BytesIO(data)):
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for member in archive.infolist():
                if member.is_dir() or member.file_size > LIMIT:
                    continue
                payload = archive.read(member)
                if digest(payload) == record["sha256"]:
                    return payload
    raise ValueError("SHA-256 mismatch")


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        handle.write(data)
    os.replace(handle.name, path)


def download_group(item):
    (url, post, marker), records = item
    try:
        body = request_bytes(url, post)
        if marker:
            from lxml import html
            links = {urljoin(url, href) for href in html.fromstring(body).xpath("//a/@href") if marker in href}
            if len(links) != 1:
                raise ValueError("Expected one source attachment link")
            body = request_bytes(links.pop())
    except Exception as exc:
        return [(r["path"], str(exc), "") for r in records]
    result = []
    for record in records:
        try:
            data = select_member(body, record)
            save(ROOT / record["path"], data)
            result.append((record["path"], "downloaded", digest(data)))
        except Exception as exc:
            result.append((record["path"], str(exc), ""))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--retry", action="store_true", help="test URLs even with a valid cache")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--allow-extracts", action="store_true",
                        help="use a verified public aggregate extract when the original is unavailable")
    args = parser.parse_args()
    groups = {}
    result = []
    with args.manifest.open(encoding="utf-8-sig") as f:
        records = list(csv.DictReader(f))
    for r in records:
        path = Path(r["path"])
        if path.is_absolute() or ".." in path.parts or path.parts[:2] != ("data", "raw"):
            raise ValueError(path)
        if not args.retry and (ROOT / path).is_file() and matches(r, (ROOT / path).read_bytes()):
            result.append((str(path), "cached", digest((ROOT / path).read_bytes())))
        else:
            groups.setdefault((r["download_url"], r.get("post", ""), r.get("attachment_link_contains", "")), []).append(r)
    with ThreadPoolExecutor(max_workers=6) as pool:
        for batch in pool.map(download_group, groups.items()):
            result.extend(batch)
    if args.allow_extracts:
        by_path = {r["path"]: r for r in records}
        allowed = []
        for path, status, checksum in result:
            row = by_path[path]
            if status not in {"downloaded", "cached"} and row.get("public_extract"):
                extract = ROOT / row["public_extract"]
                if extract.is_file() and digest(extract.read_bytes()) == row["extract_sha256"]:
                    status, checksum = "verified-extract", row["extract_sha256"]
            allowed.append((path, status, checksum))
        result = allowed
    if args.log:
        args.log.write_text(json.dumps({p: {"status": s, "sha256": h} for p, s, h in result}, ensure_ascii=False, indent=2), encoding="utf-8")
    for path, status, _ in result:
        print(status, path)
    raise SystemExit(any(s not in {"downloaded", "cached", "verified-extract"} for _, s, _ in result))


if __name__ == "__main__":
    main()
