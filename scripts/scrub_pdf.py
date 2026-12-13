#!/usr/bin/env python3
"""Copy a rendered PDF without its document-info dictionary or XMP stream.

scrub_pdf.py SRC.pdf OUT.pdf

LibreOffice stamps the conversion time (CreationDate) into every PDF it writes. A talk
output carries no build time, so the info dictionary and any XMP metadata are dropped.
Needs pypdf.
"""

from __future__ import annotations

import sys

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: scrub_pdf.py SRC.pdf OUT.pdf", file=sys.stderr)
        return 2
    writer = PdfWriter(clone_from=PdfReader(argv[0]))
    writer.metadata = None
    writer._root_object.pop(NameObject("/Metadata"), None)
    with open(argv[1], "wb") as fh:
        writer.write(fh)
    print(f"scrub-pdf ..... {argv[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
