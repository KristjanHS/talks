# talks

Talk material as published outputs: one folder per talk, each with the slides as a web page,
Markdown, PDF and PowerPoint. The decks are written elsewhere; this repo holds only what an
audience gets.

| Talk | Folder |
|---|---|
| Agents do the typing; I decide how it is checked | [`agentic-delivery-meetup/`](agentic-delivery-meetup/) |

## How a talk folder is built

```sh
make build TALK=<folder> SRC=<built deck.pptx>
```

1. `scripts/clean_pptx.py` copies the deck without what a slideshow never shows: unused slide
   layouts and masters (with their pictures), document properties, custom XML, date
   placeholders and the thumbnail. Slides and notes are renumbered 1..N.
2. [slide-pipeline](https://github.com/KristjanHS/slide-pipeline) validates the copy against
   the OOXML schemas (`validate.py`) and renders it to PDF and one PNG per slide
   (`proof.py --render`, LibreOffice). `scripts/scrub_pdf.py` drops the PDF's metadata.
3. `scripts/export_talk.py` writes `talk.md` and `index.html` from the slide text, the speaker
   notes and the slide images.
4. `make check` runs.

slide-pipeline is expected as a sibling checkout (`../slide-pipeline`, with its `.venv`);
override with `SP=<path>`. The PDF scrub needs `pypdf`; the check needs `pdftotext`, `pdfinfo`
and `qpdf`.

## The check

`make check` scans every file in the working tree that would be published (tracked or
untracked, not ignored) and exits non-zero on a hit. `make check-publish` scans every file
version in every commit instead, plus commit messages, author and committer names and emails,
tag messages and ref names, since a push publishes history, not the working tree:

- **public scan**: the patterns in `scripts/volume-patterns.json` (volume figures, email
  addresses, offer wording) plus absolute home paths. `.pptx` files are read member by
  member, speaker notes and document properties included; PDFs through `pdftotext`,
  `pdfinfo` and their uncompressed objects (`qpdf`); PNGs through their metadata chunks.
  Entities, tags splitting a word, soft hyphens and zero-width characters are undone before
  matching. A corrupt zip or PDF, or a zip nested too deep, is an error (exit 2), never a pass.
- **private scan**: a scan gate with a private term list that is never published. It runs
  when both are checked out beside this repo (or named by `SANITIZE_GATE` and
  `SANITIZE_DENYLIST`) and is reported as `SKIPPED` otherwise. `make check-publish` treats
  the skip as an error. The gate reads each file raw and also as the public scan's
  normalised text.

Slide images are not OCR'd: they are renders of `talk.pptx`, whose text both scans read.

`make test` plants a hit of each kind in a temporary tree and asserts the check fails on it;
the private-gate tests run the real gate (when checked out) with a made-up term.
