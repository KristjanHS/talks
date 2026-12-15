#!/usr/bin/env python3
"""Write a talk's Markdown and web page from its deck and the rendered slide images.

export_talk.py DECK.pptx TALK_DIR

Reads every slide's text (groups and tables included) and speaker notes from DECK.pptx and
writes TALK_DIR/talk.md and TALK_DIR/index.html. Both show TALK_DIR/slides/slide-NN.png
(the renders `make build` copies in), the notes as the spoken text, and the slide text in a
collapsed block so it stays searchable. Needs python-pptx (slide-pipeline's .venv has it).
"""

from __future__ import annotations

import html
import re
import sys
from pathlib import Path

from pptx import Presentation

TITLE_SHAPE = "chrome:title"
MAX_TITLE = 60


def texts(shapes):
    """(top, left, name, lines) for every text-bearing shape, groups and tables walked."""
    out = []
    for sh in shapes:
        if sh.shape_type == 6:  # group
            out += texts(sh.shapes)
            continue
        lines = []
        if getattr(sh, "has_table", False) and sh.has_table:
            for row in sh.table.rows:
                cells = [c.text.strip() for c in row.cells]
                if any(cells):
                    lines.append(" | ".join(cells))
        elif sh.has_text_frame:
            lines = [ln.strip() for ln in sh.text_frame.text.splitlines() if ln.strip()]
        if lines:
            out.append((sh.top or 0, sh.left or 0, sh.name, lines))
    return out


def short(text: str) -> str:
    if len(text) <= MAX_TITLE:
        return text
    cut = text[:MAX_TITLE].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "…"


def slides(deck: Path):
    """[{n, title, lines, notes}] in deck order."""
    out = []
    for n, slide in enumerate(Presentation(str(deck)).slides, 1):
        shapes = sorted(texts(slide.shapes), key=lambda t: (t[0], t[1]))
        named = [t for t in shapes if t[2] == TITLE_SHAPE]
        # no title shape: the topmost text that is not slide chrome (a rung label, say)
        body = [t for t in shapes if not t[2].startswith("chrome:")]
        head = (named or body or shapes or [None])[0]
        full = head[3][0].strip('“”"') if head else f"Slide {n}"
        title = short(full)
        lines = []
        for t in shapes:  # a shortened title keeps its full text in the slide text
            lines += t[3][1:] if t is head and title == full else t[3]
        rest = [ln for t in shapes for ln in (t[3][1:] if t is head else t[3])]
        notes = []
        if slide.has_notes_slide:
            notes = [
                ln.strip()
                for ln in slide.notes_slide.notes_text_frame.text.splitlines()
                if ln.strip()
            ]
        out.append({"n": n, "title": title, "lines": lines, "notes": notes, "subtitle": rest[0] if rest else ""})
    return out


def image(n: int, width: int) -> str:
    return f"slides/slide-{n:0{width}d}.png"


PAGES = "https://kristjanhs.github.io/talks"  # GitHub shows index.html as source, so talk.md links here


def markdown(deck: list[dict], width: int, folder: str) -> str:
    first = deck[0]
    md = [f"# {first['title']}", ""]
    if first["subtitle"]:
        md += [first["subtitle"], ""]
    md += [
        "Slides as [PDF](talk.pdf) and [PowerPoint](talk.pptx); "
        f"the same talk as a [web page]({PAGES}/{folder}/).",
        "",
    ]
    for s in deck:
        md += [
            f"## {s['n']}. {s['title']}",
            "",
            f"![Slide {s['n']}: {s['title']}]({image(s['n'], width)})",
            "",
        ]
        for ln in s["notes"]:
            md += [ln, ""]
        if s["lines"]:
            md += ["<details><summary>Slide text</summary>", ""]
            md += [f"- {ln}" for ln in s["lines"]]
            md += ["", "</details>", ""]
    return "\n".join(md).rstrip() + "\n"


CSS = """
body{font:17px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#1d1d1f}
h1{font-size:1.9rem;margin-bottom:.2rem}.sub{color:#555;margin-top:0}
section{margin:2.5rem 0;border-top:1px solid #ddd;padding-top:1rem}
img{width:100%;height:auto;border:1px solid #ccc}
details{color:#444;font-size:.92rem}summary{cursor:pointer}
nav a{margin-right:1rem}
""".strip()


URL = re.compile(r'https://[^\s<"]*[^\s<".,;:)]')


def linked(escaped: str) -> str:
    """Escaped note text with each https URL made a link (talk.md gets this from GitHub's autolink)."""
    return URL.sub(lambda m: f'<a href="{m[0]}">{m[0]}</a>', escaped)


def page(deck: list[dict], width: int) -> str:
    e = html.escape
    first = deck[0]
    out = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{e(first['title'])}</title>",
        f"<style>{CSS}</style>",
        "</head>",
        "<body>",
        f"<h1>{e(first['title'])}</h1>",
    ]
    if first["subtitle"]:
        out.append(f'<p class="sub">{e(first["subtitle"])}</p>')
    out.append(
        '<nav><a href="talk.pdf">Slides (PDF)</a><a href="talk.pptx">PowerPoint</a><a href="talk.md">Markdown</a></nav>'
    )
    for s in deck:
        alt = e(f"Slide {s['n']}: {s['title']}")
        out += [
            f'<section id="slide-{s["n"]}">',
            f"<h2>{s['n']}. {e(s['title'])}</h2>",
            f'<img src="{image(s["n"], width)}" alt="{alt}" loading="lazy">',
        ]
        out += [f"<p>{linked(e(ln))}</p>" for ln in s["notes"]]
        if s["lines"]:
            out.append("<details><summary>Slide text</summary><ul>")
            out += [f"<li>{e(ln)}</li>" for ln in s["lines"]]
            out.append("</ul></details>")
        out.append("</section>")
    out += ["</body>", "</html>", ""]
    return "\n".join(out)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: export_talk.py DECK.pptx TALK_DIR", file=sys.stderr)
        return 2
    deck_path, talk = Path(argv[0]), Path(argv[1])
    deck = slides(deck_path)
    width = len(str(len(deck)))  # pdftoppm pads page numbers to the page count's digits
    missing = [
        image(s["n"], width)
        for s in deck
        if not (talk / image(s["n"], width)).is_file()
    ]
    if missing:
        print(f"error: slide image(s) missing under {talk}: {missing}", file=sys.stderr)
        return 1
    (talk / "talk.md").write_text(markdown(deck, width, talk.resolve().name))
    (talk / "index.html").write_text(page(deck, width))
    print(f"export ........ {talk}/talk.md, {talk}/index.html  ({len(deck)} slides)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
