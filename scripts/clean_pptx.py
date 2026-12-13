#!/usr/bin/env python3
"""Copy a built deck into a talk folder with everything the slides do not draw removed.

clean_pptx.py SRC.pptx OUT.pptx

A deck built from an older deck carries that deck's baggage: slide masters and layouts no
slide uses (with their logos and pictures), the document properties' list of every slide
title the deck ever had, editing time, author and timestamps, and a thumbnail of the first
slide as it once looked. None of it is visible in a slideshow, and all of it ships with the
file. This keeps the slides, their notes, and the one layout chain they use:

  - unused slide layouts and masters are unlinked, so their parts (and media) are not saved
  - docProps/core.xml and docProps/app.xml are replaced by minimal, dateless versions
  - the package thumbnail, custom document properties and custom XML parts are removed
  - date placeholders on the master, layouts and notes master are removed (their text is the
    date the template was last saved)
  - slide and notes parts are renumbered 1..N, so part names do not show which slides of a
    longer deck were kept

Needs python-pptx (slide-pipeline's .venv has it).
"""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

from pptx import Presentation
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.packuri import PackURI

CORE = (
    "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n"
    '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"'
    ' xmlns:dc="http://purl.org/dc/elements/1.1/"/>'
)
APP = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"/>'
)
THUMB_REL = (
    "http://schemas.openxmlformats.org/package/2006/relationships/metadata/thumbnail"
)


def drop_unused(prs) -> tuple[int, int]:
    used = {s.slide_layout.part.partname for s in prs.slides}
    layouts = masters = 0
    for master in list(prs.slide_masters):
        lst = master._element.get_or_add_sldLayoutIdLst()
        for entry in list(lst):
            rid = entry.rId
            if master.part.related_part(rid).partname not in used:
                lst.remove(entry)
                master.part.drop_rel(rid)
                layouts += 1
        if not len(lst):
            plst = prs.part._element.get_or_add_sldMasterIdLst()
            for entry in list(plst):
                if prs.part.related_part(entry.rId) is master.part:
                    plst.remove(entry)
                    prs.part.drop_rel(entry.rId)
                    masters += 1
    return layouts, masters


def strip_extras(prs) -> int:
    """Drop custom properties, custom XML and date placeholders; renumber slides and notes."""
    pkg_rels = prs.part.package._rels
    for rels, kinds in (
        (pkg_rels, {RT.CUSTOM_PROPERTIES}),
        (prs.part.rels, {RT.CUSTOM_XML}),
    ):
        for rid in [rid for rid, rel in rels.items() if rel.reltype in kinds]:
            rels.pop(rid)
    parts = [m.part for m in prs.slide_masters]
    parts += [lay.part for m in prs.slide_masters for lay in m.slide_layouts]
    parts += (
        [
            prs.notes_master.part
        ]  # only when a slide has notes: prs.notes_master would add one
        if any(s.has_notes_slide for s in prs.slides)
        else []
    )
    dates = 0
    for part in parts:
        for sp in part._element.xpath('.//p:sp[p:nvSpPr/p:nvPr/p:ph[@type="dt"]]'):
            sp.getparent().remove(sp)
            dates += 1
    for n, slide in enumerate(prs.slides, 1):
        slide.part.partname = PackURI(f"/ppt/slides/slide{n}.xml")
        if slide.has_notes_slide:
            slide.notes_slide.part.partname = PackURI(
                f"/ppt/notesSlides/notesSlide{n}.xml"
            )
    return dates


def scrub_package(data: bytes) -> bytes:
    """Zip-level pass: minimal docProps, no thumbnail part, rel or content-type override."""
    src = zipfile.ZipFile(io.BytesIO(data))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            name = info.filename
            if name.startswith("docProps/thumbnail"):
                continue
            body = src.read(name)
            if name == "docProps/core.xml":
                body = CORE.encode()
            elif name == "docProps/app.xml":
                body = APP.encode()
            elif name == "_rels/.rels":
                text = body.decode()
                start = text.find(f'Type="{THUMB_REL}"')
                if start != -1:
                    lo, hi = (
                        text.rfind("<Relationship ", 0, start),
                        text.find("/>", start) + 2,
                    )
                    text = text[:lo] + text[hi:]
                body = text.encode()
            elif name == "[Content_Types].xml":
                text = body.decode()
                start = text.find('PartName="/docProps/thumbnail')
                if start != -1:
                    lo, hi = (
                        text.rfind("<Override ", 0, start),
                        text.find("/>", start) + 2,
                    )
                    text = text[:lo] + text[hi:]
                body = text.encode()
            zi = zipfile.ZipInfo(
                name, date_time=(1980, 1, 1, 0, 0, 0)
            )  # no build time in the zip
            zi.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(zi, body)
    return out.getvalue()


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: clean_pptx.py SRC.pptx OUT.pptx", file=sys.stderr)
        return 2
    src, dst = Path(argv[0]), Path(argv[1])
    prs = Presentation(str(src))
    layouts, masters = drop_unused(prs)
    dates = strip_extras(prs)
    buf = io.BytesIO()
    prs.save(buf)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(scrub_package(buf.getvalue()))
    print(
        f"clean ......... {dst}  ({len(prs.slides)} slides; dropped {layouts} layouts, {masters} masters, {dates} date placeholders)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
