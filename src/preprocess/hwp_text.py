"""Read paragraph text from the HWP and HWPX versions of the score reports."""
import re
import struct
import zipfile
import zlib
from xml.etree import ElementTree

import olefile


def paragraph(data):
    units = [v[0] for v in struct.iter_unpack("<H", data)]
    chars = []
    index = 0
    while index < len(units):
        char = units[index]
        if 1 <= char <= 9 or char in (11, 12) or 14 <= char <= 23:
            if char == 9:
                chars.append("\t")
            index += 8
        else:
            if char in (10, 13):
                chars.append("\n")
            elif char >= 32:
                chars.append(chr(char))
            index += 1
    return "".join(chars)


def extract(path):
    paragraphs = []
    if path.suffix == ".hwpx":
        with zipfile.ZipFile(path) as archive:
            for name in sorted(archive.namelist()):
                if re.fullmatch(r"Contents/section\d+\.xml", name):
                    section = ElementTree.fromstring(archive.read(name))
                    paragraphs.extend(e.text for e in section.iter() if e.tag.endswith("}t") and e.text)
    else:
        with olefile.OleFileIO(str(path)) as doc:
            compressed = struct.unpack_from("<I", doc.openstream("FileHeader").read(), 36)[0] & 1
            for entry in sorted(doc.listdir()):
                if len(entry) != 2 or entry[0] != "BodyText" or not entry[1].startswith("Section"):
                    continue
                data = doc.openstream(entry).read()
                if compressed:
                    data = zlib.decompress(data, -15)
                offset = 0
                while offset + 4 <= len(data):
                    header = struct.unpack_from("<I", data, offset)[0]
                    offset += 4
                    length = header >> 20
                    if length == 4095:
                        length = struct.unpack_from("<I", data, offset)[0]
                        offset += 4
                    if header & 1023 == 67:
                        paragraphs.append(paragraph(data[offset:offset + length]))
                    offset += length
    return "\n".join(paragraphs)
