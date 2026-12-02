"""The child process consumes bounded bytes on stdin. Locations refer to extracted text."""

import json
import re
import resource
import sys
import zipfile
from io import BytesIO

from defusedxml import ElementTree as ET
from pypdf import PdfReader


class DocumentError(ValueError):
    """A safe operator-facing parser diagnostic."""


def extract(raw: bytes, ext: str, limit: int, pages: int) -> list[dict]:
    parts: list[dict] = []
    if ext == "pdf":
        if not raw.startswith(b"%PDF-"):
            raise DocumentError("Invalid PDF header")
        pdf = PdfReader(BytesIO(raw))
        if pdf.is_encrypted or len(pdf.pages) > pages:
            raise DocumentError("Encrypted PDF or page limit exceeded")
        length = 0
        for i, page in enumerate(pdf.pages, 1):
            s = page.extract_text() or ""
            length += len(s)
            if length > limit:
                raise DocumentError("Text limit exceeded")
            parts.append(dict(page=i, text=s))
    elif ext == "docx":
        with zipfile.ZipFile(BytesIO(raw)) as z:
            entries = z.infolist()
            if (
                len(entries) > 1000
                or sum(i.file_size for i in entries) > limit * 30
                or "[Content_Types].xml" not in z.namelist()
            ):
                raise DocumentError("Invalid or oversized DOCX package")
            types = ET.fromstring(z.read("[Content_Types].xml"))
            if not any(
                entry.get("PartName") == "/word/document.xml"
                and entry.get("ContentType")
                == "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"
                for entry in types
            ):
                raise DocumentError("Expected a DOCX main document part")
            root = ET.fromstring(z.read("word/document.xml"))
            w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
            if root.tag != w + "document":
                raise DocumentError("Invalid Word document")
            s = "\n\n".join(
                "".join(n.text or "" for n in p.iter(w + "t")) for p in root.iter(w + "p")
            )
            parts.append(dict(page=None, text=s))
    else:
        s = raw.decode("utf-8-sig")
        if re.search(r"[\x00-\x08\x0b\x0e-\x1f]", s) or raw.startswith((b"%PDF-", b"PK\x03\x04")):
            raise DocumentError("Expected UTF-8 text")
        parts.append(dict(page=None, text=s))
    if sum(len(p["text"]) for p in parts) > limit:
        raise DocumentError("Text limit exceeded")
    if not any(p["text"].strip() for p in parts):
        raise DocumentError("No extractable text; image-only PDFs require OCR")
    return parts


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_AS, (512 << 20, 512 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 11))
    try:
        print(
            json.dumps(
                extract(
                    sys.stdin.buffer.read(),
                    sys.argv[1],
                    int(sys.argv[2]),
                    int(sys.argv[3]),
                )
            )
        )
    except Exception as e:
        print(
            json.dumps(
                str(e) if isinstance(e, DocumentError) else "Invalid or unsupported document"
            ),
        )
        sys.exit(2)
