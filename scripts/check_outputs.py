#!/usr/bin/env python3
"""Gate every file in a talks tree before it goes public. Exit 0 clean, 1 any hit, 2 tool error.

check_outputs.py [ROOT] [--require-private] [--history]

Two scans over one file set. The file set is what would be published: tracked and
untracked-but-not-ignored files in a git checkout (build/ is ignored), every file under ROOT
otherwise. With --history it is instead every file version in every commit reachable from any
ref, read from git objects, plus the history's own text written out as files under git-meta/:
commit messages and other commit headers (git-meta/commit/), author and committer names and
emails (git-meta/ident/), tag objects (git-meta/tag/) and ref names (git-meta/ref/). A push
publishes commits, not the working tree.

  public   scripts/volume-patterns.json: volume figures (commit, session, line counts,
           durations, hours per day), email addresses, offer wording, plus absolute home
           paths. Text is read the way a reader could reach it: Markdown and HTML as text,
           .pptx (any zip) member by member and its archive comment, slides, speaker notes,
           layouts and document properties included, with XML tags kept, removed and replaced
           by spaces (a phrase split across text runs still matches) and entities decoded; PDF
           via pdftotext, pdfinfo and its uncompressed object text (outline titles, link
           targets); PNG through its decoded tEXt/zTXt/iTXt chunks and the readable runs of
           its other non-pixel chunks; UTF-16 text decoded; any other binary through its
           readable ASCII and UTF-16LE runs. Soft hyphens and zero-width characters are
           removed before matching. A zip nested deeper than MAX_DEPTH is a tool error.

  private  the scan gate from claudeconf (scripts/sanitize/gate.py --dir) with the owner's
           private term list. Neither lives in this repo: the terms must never be published.
           Paths come from SANITIZE_GATE and SANITIZE_DENYLIST, defaulting to sibling
           checkouts (../claudeconf/scripts/sanitize/gate.py and
           ../dotfiles/claudeconf-publish/private-terms.txt). When either is missing the scan is
           SKIPPED and says so; --require-private turns that skip into exit 2. The gate gets
           each file twice: raw under raw/, and as the text the public scan reads (entities
           decoded, tags removed, soft hyphens and zero-width characters dropped, PDF objects,
           PNG text chunks) under text/. PNGs go under text/ only: the gate calls any image
           unreadable.
           Pixels are scanned by neither pass: the slide images are renders of talk.pptx,
           whose text both passes read in full.

A hit prints `<rule> <path> <member>`; the matched text is printed for the public scan only
(its patterns are public), never for the private one.
"""

from __future__ import annotations

import html
import io
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PATTERNS = HERE / "volume-patterns.json"
ZIP, PDF, PNG = b"PK\x03\x04", b"%PDF-", b"\x89PNG\r\n\x1a\n"
TAG = re.compile(r"<[^>]*>")
RUNS = re.compile(rb"[\x20-\x7e\t]{4,}")
RUNS16 = re.compile(rb"(?:[\x20-\x7e\t]\x00){4,}")
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f]")
INVISIBLE = dict.fromkeys(map(ord, "\u00ad\u200b\u200c\u200d\u2060\ufeff"))
HEX16 = re.compile(rb"<\s*FEFF([0-9A-Fa-f\s]*)>", re.I)
LIT16 = re.compile(rb"\((?:\xfe\xff|\\376\\377)((?:\\.|[^\\)])*)\)", re.S)
ESC = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}
# absolute home paths, as in claudeconf's identity gate (scripts/check-hardcoded-paths.sh)
HOME = {
    "id": "home-path",
    "kind": "path",
    "re": r"/home/[A-Za-z0-9._-]+/|/Users/[A-Za-z0-9._-]+/",
}
MAX_DEPTH = 4


class ToolError(Exception):
    pass


def load_patterns(path: Path = PATTERNS):
    spec = json.loads(path.read_text())
    allow = spec.get("allow", [])
    for a in allow:
        if not (a.get("pattern") and a.get("source") and a.get("reason")):
            raise ToolError("allow entry needs pattern, source and reason")
    rules = [(p["id"], re.compile(p["re"], re.I)) for p in [*spec["patterns"], HOME]]
    return rules, allow


def variants(text: str) -> list[str]:
    """The text with entities decoded, plus tags removed and tags replaced by a space;
    soft hyphens and zero-width characters dropped from all of them."""
    out = [text, html.unescape(text)]
    if "<" in text:
        out += [html.unescape(TAG.sub(sep, text)) for sep in ("", " ")]
    return [t.translate(INVISIBLE) for t in out]


def readable_runs(data: bytes) -> str:
    return "\n".join(
        [m.group().decode("ascii") for m in RUNS.finditer(data)]
        + [m.group().decode("utf-16-le") for m in RUNS16.finditer(data)]
    )


def pdf_objects(data: bytes) -> str:
    """The PDF's object text, streams uncompressed (qpdf --qdf), with UTF-16 strings decoded:
    outline titles and link targets that neither pdftotext nor pdfinfo prints."""
    with tempfile.TemporaryDirectory(prefix="talks-pdf-") as tmp:
        src, dst = Path(tmp, "in.pdf"), Path(tmp, "out.pdf")
        src.write_bytes(data)
        r = subprocess.run(
            ["qpdf", "--qdf", "--object-streams=disable", str(src), str(dst)],
            capture_output=True,
        )
        if r.returncode not in (0, 3):  # 3 = warnings, output written
            raise ToolError(f"qpdf failed (exit {r.returncode})")
        raw = dst.read_bytes()
    out = [readable_runs(raw)]
    for m in HEX16.finditer(raw):
        hexes = re.sub(rb"\s", b"", m.group(1))
        out.append(
            bytes.fromhex(hexes.decode()[: len(hexes) // 4 * 4]).decode(
                "utf-16-be", "replace"
            )
        )
    for m in LIT16.finditer(raw):
        body = re.sub(
            rb"\\([0-7]{1,3}|.)",
            lambda e: bytes([int(e[1], 8) & 0xFF])
            if e[1][:1].isdigit()
            else ESC.get(e[1], e[1]),
            m.group(1),
            flags=re.S,
        )
        out.append(body[: len(body) // 2 * 2].decode("utf-16-be", "replace"))
    # control characters out: the text is also handed to the private gate, which calls NULs unreadable
    # leading label: text starting "%PDF-" would be taken for a PDF again
    return "pdf objects:\n" + CONTROL.sub("", "\n".join(out))


def latin1_or_utf8(data: bytes) -> str:
    """tEXt/zTXt are Latin-1 by the spec, but writers put UTF-8 there too: valid UTF-8 wins."""
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("latin-1")


def text_chunk(kind: bytes, body: bytes) -> str | None:
    """A tEXt/zTXt/iTXt chunk's keyword and text, decoded; None = not a text chunk."""
    key, _, rest = body.partition(b"\x00")
    if kind == b"tEXt":
        return f"{latin1_or_utf8(key)} {latin1_or_utf8(rest)}"
    if kind == b"zTXt":  # key \0 method data
        try:
            return f"{latin1_or_utf8(key)} {latin1_or_utf8(zlib.decompress(rest[1:]))}"
        except zlib.error as e:
            raise ToolError(f"unreadable PNG zTXt: {e}") from None
    if kind == b"iTXt":  # key \0 flag method lang \0 translated-key \0 UTF-8 text
        flag, lang_key_text = rest[:1], rest[2:]
        lang, _, key_text = lang_key_text.partition(b"\x00")
        tkey, _, text = key_text.partition(b"\x00")
        if flag == b"\x01":
            try:
                text = zlib.decompress(text)
            except zlib.error as e:
                raise ToolError(f"unreadable PNG iTXt: {e}") from None
        return " ".join(
            t.decode("utf-8", errors="replace") for t in (key, lang, tkey, text)
        )
    return None


def png_text(data: bytes) -> str:
    """Every PNG chunk except the pixel data (IDAT is compressed noise that spells short words
    by chance): text chunks decoded (and inflated) with entities, tags, soft hyphens and
    zero-width characters handled as in any text; other chunks as their readable runs."""
    out, i = [], 8
    while i + 8 <= len(data):
        n, kind = struct.unpack(">I4s", data[i : i + 8])
        body = data[i + 8 : i + 8 + n]
        i += 12 + n
        if kind == b"IDAT":
            continue
        text = text_chunk(kind, body)
        out += [readable_runs(body)] if text is None else variants(text)
    return "\n".join(out)


def extract(data: bytes, depth: int = 0) -> list[tuple[str, str]]:
    """[(member, text)] a reader could reach in one file's bytes."""
    if data.startswith(ZIP):
        if depth >= MAX_DEPTH:
            raise ToolError(f"zip nested deeper than {MAX_DEPTH} levels")
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                out = [("<names>", "\n".join(z.namelist()))]
                out.append(("<comment>", z.comment.decode("utf-8", errors="replace")))
                for (
                    info
                ) in z.infolist():  # infolist: a duplicated member name is read twice
                    out += [
                        (f"{info.filename}{'!' + m if m != '-' else ''}", t)
                        for m, t in extract(z.read(info), depth + 1)
                    ]
                return out
        except (zipfile.BadZipFile, zlib.error, NotImplementedError, EOFError) as e:
            raise ToolError(f"unreadable zip: {e}") from None
    if data.startswith(PDF):
        out = []
        for cmd in (["pdftotext", "-", "-"], ["pdfinfo", "-"]):
            r = subprocess.run(cmd, input=data, capture_output=True)
            if r.returncode:
                raise ToolError(f"{cmd[0]} failed (exit {r.returncode})")
            out.append(("-", r.stdout.decode("utf-8", errors="replace")))
        out.append(("<objects>", pdf_objects(data)))
        return [(m, t.translate(INVISIBLE)) for m, t in out]
    if data.startswith(PNG):
        return [("-", png_text(data))]
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return [("-", t) for t in variants(data.decode("utf-16", errors="replace"))]
    if b"\x00" in data[:8192]:
        return [("-", readable_runs(data))]
    return [("-", t) for t in variants(data.decode("utf-8", errors="replace"))]


def files(root: Path) -> list[Path]:
    """What would be published: in a git checkout, tracked plus untracked-but-not-ignored files
    (so build/ stays out); elsewhere (a temp copy) every file but `.git/`."""
    if (root / ".git").exists():
        r = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
            ],
            capture_output=True,
        )
        if r.returncode:
            raise ToolError(f"git ls-files failed (exit {r.returncode})")
        out = [root / n for n in sorted(set(r.stdout.decode().split("\0")) - {""})]
        out = [
            p for p in out if p.exists() or p.is_symlink()
        ]  # a staged deletion is not published
    else:
        out = []
        for d, dirs, names in os.walk(root):
            dirs[:] = sorted(x for x in dirs if x != ".git")
            out += [Path(d, n) for n in sorted(names)]
    if bad := [p for p in out if p.is_symlink()]:
        raise ToolError(f"{bad[0]}: symlink: refusing to follow or skip")
    if not out:
        raise ToolError(f"{root}: no files: nothing to vouch for")
    return out


def materialize_history(repo: Path, tmp: Path) -> Path:
    """Every distinct (blob, path) in every commit reachable from any ref, written under
    tmp/<blob12>/<path>, so the walk-mode scans read exactly what a push would publish."""

    def git(*a: str) -> bytes:
        r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True)
        if r.returncode:
            raise ToolError(f"git {a[0]} failed (exit {r.returncode})")
        return r.stdout

    seen = set()
    for commit in git("rev-list", "--all").decode().split():
        for rec in git("ls-tree", "-r", "-z", commit).split(b"\0"):
            if not rec:
                continue
            meta, _, path = rec.partition(b"\t")
            mode, kind, sha = meta.decode().split()
            if kind == "commit":
                raise ToolError(f"{path.decode()}: submodule: nothing to vouch for")
            if mode == "120000":
                raise ToolError(f"{path.decode()}: symlink: refusing to follow or skip")
            seen.add((sha, path.decode()))
    if not seen:
        raise ToolError(f"{repo}: no commits: nothing to vouch for")
    for sha, path in sorted(seen):
        dst = tmp / sha[:12] / path
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(git("cat-file", "blob", sha))
    write_history_text(git, tmp / META)
    return tmp


META = "git-meta"  # never a blob12 directory: those are hex
IDENT = re.compile(rb"^(author|committer|tagger) (.*) <(.*)> \d+ [+-]\d{4}$")


def write_history_text(git, meta: Path) -> None:
    """The history's own text, which a push publishes beside the blobs: every commit's message
    and other headers (commit/), author and committer names and emails (ident/), every tag
    object, nested ones too (tag/, its tagger under ident/), and every ref name (ref/)."""

    def put(kind: str, name: str, data: bytes) -> None:
        dst = meta / kind / f"{name}.txt"
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(dst.read_bytes() + b"\n" + data if dst.exists() else data)

    def split(sha: str, raw: bytes) -> bytes:
        """Ident lines out to ident/; the rest (headers + message) returned."""
        head, sep, msg = raw.partition(b"\n\n")
        rest = []
        for line in head.split(b"\n"):
            if m := IDENT.match(line):
                put("ident", sha[:12], m[2] + b"\n" + m[3])
            else:
                rest.append(line)
        return b"\n".join(rest) + sep + msg

    for sha in git("rev-list", "--all").decode().split():
        put("commit", sha[:12], split(sha, git("cat-file", "commit", sha)))
    refs = git("for-each-ref", "--format=%(objectname) %(objecttype) %(refname)")
    put("ref", "refs", b"\n".join(r.split(b" ", 2)[2] for r in refs.splitlines()))
    tags = [
        r.split(b" ")[0].decode()
        for r in refs.splitlines()
        if r.split(b" ")[1] == b"tag"
    ]
    seen = set()
    while tags:
        sha = tags.pop()
        if sha in seen:
            continue
        seen.add(sha)
        raw = git("cat-file", "tag", sha)
        head = dict(
            ln.split(b" ", 1)
            for ln in raw.partition(b"\n\n")[0].split(b"\n")
            if b" " in ln
        )
        kind = head.get(b"type", b"").decode()
        if kind == "tag":
            tags.append(head[b"object"].decode())
        elif kind != "commit":
            raise ToolError(
                f"tag {sha[:12]} points at a {kind or 'nothing'}: not scanned"
            )
        put("tag", sha[:12], split(sha, raw))


def public_scan(root: Path, rules, allow, history: bool = False) -> list[str]:
    hits = set()
    for path in files(root):
        rel = path.relative_to(root).as_posix()
        top, _, below = rel.partition("/")
        if not history:
            source = rel
        elif top == META:  # git-meta/<kind>/<sha12>.txt: allow entries name <kind>
            source = f"<{below.split('/', 1)[0]}>"
        else:  # tmp/<blob12>/<path>
            source = below
        if source == PATTERNS.relative_to(HERE.parent).as_posix():
            continue  # the pattern file describes the patterns
        try:
            parts = extract(path.read_bytes())
        except ToolError as e:
            raise ToolError(f"{rel}: {e}") from None
        parts.append(("<path>", rel))
        for member, text in parts:
            for rid, rx in rules:
                for m in rx.finditer(text):
                    if any(
                        a["pattern"] == rid
                        and a["source"] == source
                        and a.get("match", m[0]) == m[0]
                        for a in allow
                    ):
                        continue
                    hits.add(f"{rid} {rel} {member} {m[0]!r}")
    return sorted(hits)


def private_paths(root: Path) -> tuple[Path, Path]:
    gate = (
        os.environ.get("SANITIZE_GATE")
        or root / "../claudeconf/scripts/sanitize/gate.py"
    )
    terms = (
        os.environ.get("SANITIZE_DENYLIST")
        or root / "../dotfiles/claudeconf-publish/private-terms.txt"
    )
    return Path(gate), Path(terms)


def private_scan(root: Path, require: bool, repo_root: Path | None = None) -> int:
    """The private gate's exit code over a copy of the file set (0 clean, 1 hit, 2 error); -1 = skipped."""
    gate, terms = private_paths(repo_root if repo_root else root)
    if not (gate.is_file() and terms.is_file()):
        print(
            "private: SKIPPED (scan gate or private term list not found; set SANITIZE_GATE, SANITIZE_DENYLIST)"
        )
        return 2 if require else -1
    pngs = 0
    with tempfile.TemporaryDirectory(prefix="talks-check-") as tmp:
        try:
            for path in files(root):
                rel = path.relative_to(root)
                data = path.read_bytes()
                # the text the public scan reads (entities, tags, soft hyphens and zero-width
                # characters undone; PDF objects, PNG text chunks), which the gate's own
                # extraction does not do; under text/, so no file name can collide with it.
                # Leading label: text starting "%PDF-" or "PK" would be taken for a container.
                text = "\n".join(t for _, t in extract(data))
                put = Path(tmp, "text", rel)
                put.parent.mkdir(parents=True, exist_ok=True)
                put.write_bytes(
                    ("text:\n" + CONTROL.sub("", text)).encode("utf-8", "replace")
                )
                if data.startswith(PNG):  # the gate calls any image unreadable
                    pngs += 1
                    continue
                dst = Path(tmp, "raw", rel)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, dst)
        except (ToolError, OSError) as e:
            print(f"private: ERROR {e}")
            return 2
        r = subprocess.run(
            [sys.executable, str(gate), "--dir", tmp, "--denylist", str(terms)],
            capture_output=True,
            text=True,
        )
    for line in r.stdout.splitlines():
        print(f"private: {line}")
    if pngs:
        print(
            f"private: {pngs} PNG(s) scanned as their metadata text; pixels are not OCR'd"
        )
    if r.returncode not in (0, 1):
        print(f"private: gate error (exit {r.returncode}): {r.stderr.strip()[-300:]}")
        return 2
    return r.returncode


def main(argv: list[str]) -> int:
    flags = {"--require-private", "--history"}
    require, history = "--require-private" in argv, "--history" in argv
    args = [a for a in argv if a not in flags]
    if len(args) > 1 or any(a.startswith("-") for a in args):
        print(
            "usage: check_outputs.py [ROOT] [--require-private] [--history]",
            file=sys.stderr,
        )
        return 2
    root = Path(args[0] if args else HERE.parent).resolve()
    with tempfile.TemporaryDirectory(prefix="talks-history-") as tmp:
        try:
            scan_root = materialize_history(root, Path(tmp)) if history else root
            rules, allow = load_patterns()
            hits = public_scan(scan_root, rules, allow, history)
        except (ToolError, OSError, json.JSONDecodeError, re.error) as e:
            print(f"check: ERROR {e}", file=sys.stderr)
            return 2
        for h in hits:
            print(f"public: {h}")
        print(f"public: {len(hits)} hit(s)")
        priv = private_scan(scan_root, require, root)
    if priv == 2:
        print("check: ERROR")
        return 2
    failed = bool(hits) or priv == 1
    print("check: FAIL" if failed else "check: PASS")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
