"""The output check must be able to fail: plant each kind of hit in a temp tree and watch it go red.

Planted phrases are assembled at run time, so this file never matches its own patterns
(the check scans the tests too).
"""

from __future__ import annotations

import io
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
CHECK = REPO / "scripts" / "check_outputs.py"
VOLUME = "built from 12 " + "commits"
NO_PRIVATE = {
    "SANITIZE_GATE": "/nonexistent/gate.py",
    "SANITIZE_DENYLIST": "/nonexistent/terms.txt",
}
# the real private gate, run with a made-up term: the owner's term list is never read here
GATE = Path(
    os.environ.get("SANITIZE_GATE")
    or REPO.parent / "claudeconf" / "scripts" / "sanitize" / "gate.py"
)
TERM = "Zor" + "blax"


def run(root: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(CHECK), str(root), *args],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        env={**os.environ, **(env or NO_PRIVATE)},
    )


def pptx_with_notes(*runs: str) -> bytes:
    """A zip shaped like a deck whose speaker notes hold `runs`, one <a:t> each."""
    body = "".join(f"<a:r><a:t>{r}</a:t></a:r>" for r in runs)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "ppt/slides/slide1.xml",
            "<p:sld><a:p><a:r><a:t>Title</a:t></a:r></a:p></p:sld>",
        )
        z.writestr(
            "ppt/notesSlides/notesSlide1.xml", f"<p:notes><a:p>{body}</a:p></p:notes>"
        )
    return buf.getvalue()


def pdf_with_text(text: str, catalog_extra: bytes = b"") -> bytes:
    """A one-page PDF whose page draws `text` in a Flate-compressed stream (so only real PDF
    extraction can read it), with `catalog_extra` added to the catalog dictionary."""
    stream = zlib.compress(f"BT /F1 12 Tf 72 720 Td ({text}) Tj ET".encode())
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R " + catalog_extra + b">>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R"
        b" /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(stream)
        + stream
        + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for n, obj in enumerate(objs, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % n + obj + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objs) + 1,
        xref,
    )
    return bytes(out)


def png_with_text(
    key: str, value: str, compressed: bool = False, itxt: bool = False
) -> bytes:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + kind
            + data
            + struct.pack(">I", zlib.crc32(kind + data))
        )

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    if itxt:  # key \0 flag method lang \0 translated-key \0 UTF-8 text
        text = chunk(b"iTXt", key.encode() + b"\x00\x00\x00en\x00\x00" + value.encode())
    elif compressed:
        text = chunk(
            b"zTXt", key.encode() + b"\x00\x00" + zlib.compress(value.encode())
        )
    else:
        text = chunk(b"tEXt", key.encode() + b"\x00" + value.encode("latin-1"))
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + text
        + chunk(b"IDAT", zlib.compress(b"\x00\x00"))
        + chunk(b"IEND", b"")
    )


def nested_zip(levels: int) -> bytes:
    """A clean zip holding a zip holding ... `levels` deep."""
    data = b"<p:sld/>"
    for _ in range(levels):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("inner", data)
        data = buf.getvalue()
    return data


def fake_tool(bindir: Path, name: str, code: int) -> None:
    """A `name` on PATH that fails with `code`: one extraction step failing alone."""
    tool = bindir / name
    tool.write_text(f"#!/bin/sh\nexit {code}\n")
    tool.chmod(0o755)


class CheckOutputs(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / "README.md").write_text("A talk about checks.\n")
        (self.root / "talk").mkdir()
        (self.root / "talk" / "talk.pptx").write_bytes(
            pptx_with_notes("A gate ", "that fails.")
        )
        (self.root / "talk" / "talk.pdf").write_bytes(pdf_with_text("Name the check."))
        (self.root / "talk" / "slide-1.png").write_bytes(
            png_with_text("Software", "renderer")
        )

    def tearDown(self):
        self.tmp.cleanup()

    def assertRed(self, r, rule):
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(f"public: {rule} ", r.stdout)
        self.assertIn("check: FAIL", r.stdout)

    def test_clean_tree_passes(self):
        r = run(self.root)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("private: SKIPPED", r.stdout)

    def test_volume_in_markdown(self):
        (self.root / "talk" / "talk.md").write_text(f"This was {VOLUME}.\n")
        self.assertRed(run(self.root), "commits")

    def test_volume_split_across_runs_in_pptx_notes(self):
        (self.root / "talk" / "talk.pptx").write_bytes(
            pptx_with_notes("It took 40 ses", "sions.")
        )
        r = run(self.root)
        self.assertRed(r, "sessions")
        self.assertIn("notesSlide1.xml", r.stdout)

    def test_volume_in_pdf_text(self):
        (self.root / "talk" / "talk.pdf").write_bytes(
            pdf_with_text("Done in 3 " + "weeks")
        )
        self.assertRed(run(self.root), "durations")

    def test_email_in_png_metadata(self):
        (self.root / "talk" / "slide-1.png").write_bytes(
            png_with_text("Author", "someone@" + "example.org")
        )
        self.assertRed(run(self.root), "email")

    def test_volume_in_pdf_outline_title(self):
        title = ("Done in 3 " + "weeks").encode("utf-16-be").hex().upper()
        pdf = pdf_with_text("Name the check.", b"/X <FEFF" + title.encode() + b"> ")
        (self.root / "talk" / "talk.pdf").write_bytes(pdf)
        r = run(self.root)
        self.assertRed(r, "durations")
        self.assertIn("<objects>", r.stdout)

    def test_email_in_compressed_png_text(self):
        png = png_with_text("Author", "someone@" + "example.org", compressed=True)
        (self.root / "talk" / "slide-1.png").write_bytes(png)
        self.assertRed(run(self.root), "email")

    def test_entity_and_soft_hyphen_in_markdown(self):
        (self.root / "talk" / "talk.md").write_text("12 &#99;" + "ommits\n")
        self.assertRed(run(self.root), "commits")
        (self.root / "talk" / "talk.md").write_text("12 com\u00admits\n")
        self.assertRed(run(self.root), "commits")

    def test_utf16_text_file(self):
        (self.root / "notes.txt").write_bytes(
            ("It took 40 " + "sessions").encode("utf-16")
        )
        self.assertRed(run(self.root), "sessions")

    def test_zip_comment(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("ppt/slides/slide1.xml", "<p:sld/>")
            z.comment = ("built from 12 " + "commits").encode()
        (self.root / "talk" / "talk.pptx").write_bytes(buf.getvalue())
        self.assertRed(run(self.root), "commits")

    def test_history_scans_committed_blobs_not_the_worktree(self):
        git = [
            "git",
            "-C",
            str(self.root),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t" + "@t.invalid",
        ]
        leak = self.root / "talk" / "talk.md"
        leak.write_text(f"This was {VOLUME}.\n")
        subprocess.run([*git, "init", "-q"], check=True)
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "x"], check=True)
        leak.write_text("Clean now, but not committed.\n")
        self.assertEqual(
            run(self.root).returncode, 0
        )  # ls-files path: the working tree is clean
        self.assertRed(run(self.root, "--history"), "commits")

    def test_home_path_in_html(self):
        (self.root / "talk" / "index.html").write_text(
            "<p>see /ho" + "me/someone/deck</p>\n"
        )
        self.assertRed(run(self.root), "home-path")

    def test_offer_wording(self):
        (self.root / "README.md").write_text("I give talks " + "and workshops.\n")
        self.assertRed(run(self.root), "talks-workshops")

    def test_private_gate_hit_fails(self):
        gate, terms = (
            self.root.parent / f"{self.root.name}-gate.py",
            self.root.parent / f"{self.root.name}-terms",
        )
        gate.write_text(
            "import sys\nprint('denylist x - term#1')\nprint('gate: FAIL (1)')\nsys.exit(1)\n"
        )
        terms.write_text("placeholder\n")
        try:
            r = run(
                self.root,
                env={"SANITIZE_GATE": str(gate), "SANITIZE_DENYLIST": str(terms)},
            )
        finally:
            gate.unlink()
            terms.unlink()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("private: gate: FAIL", r.stdout)

    def test_private_gate_error_is_tool_error(self):
        gate, terms = (
            self.root.parent / f"{self.root.name}-gate.py",
            self.root.parent / f"{self.root.name}-terms",
        )
        gate.write_text("import sys\nsys.exit(2)\n")
        terms.write_text("placeholder\n")
        try:
            r = run(
                self.root,
                env={"SANITIZE_GATE": str(gate), "SANITIZE_DENYLIST": str(terms)},
            )
        finally:
            gate.unlink()
            terms.unlink()
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)

    def test_corrupt_zip_is_tool_error(self):
        (self.root / "talk" / "talk.pptx").write_bytes(
            b"PK\x03\x04" + b"not a zip" * 20
        )
        r = run(self.root)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("unreadable zip", r.stderr)

    def test_corrupt_pdf_is_tool_error(self):
        (self.root / "talk" / "talk.pdf").write_bytes(b"%PDF-1.4\n" + b"not a pdf" * 20)
        self.assertEqual(run(self.root).returncode, 2)

    def test_each_pdf_tool_failing_alone_is_tool_error(self):
        for name, code in (("pdftotext", 1), ("pdfinfo", 1), ("qpdf", 2)):
            with self.subTest(tool=name), tempfile.TemporaryDirectory() as bindir:
                fake_tool(Path(bindir), name, code)
                path = f"{bindir}:{os.environ['PATH']}"
                r = run(self.root, env={**NO_PRIVATE, "PATH": path})
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertIn(name, r.stderr)

    def test_zip_nested_past_max_depth_is_tool_error(self):
        (self.root / "talk" / "talk.pptx").write_bytes(nested_zip(4))
        self.assertEqual(run(self.root).returncode, 0)  # the deepest zip still opened
        (self.root / "talk" / "talk.pptx").write_bytes(nested_zip(5))
        r = run(self.root)
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("nested deeper", r.stderr)

    def test_utf8_itxt_png_text_is_decoded(self):
        # UTF-8 text: a soft hyphen splits the phrase into two ASCII runs
        png = png_with_text("Description", "built from 12 com\u00admits", itxt=True)
        (self.root / "talk" / "slide-1.png").write_bytes(png)
        self.assertRed(run(self.root), "commits")
        png = png_with_text("Description", "built from 12\u00a0" + "commits")
        (self.root / "talk" / "slide-1.png").write_bytes(
            png
        )  # Latin-1 tEXt, no-break space
        self.assertRed(run(self.root), "commits")

    def git(self, *args: str, name: str = "t") -> None:
        subprocess.run(
            [
                "git",
                "-C",
                str(self.root),
                "-c",
                f"user.name={name}",
                "-c",
                "user.email=t" + "@t.invalid",
                "-c",
                "tag.gpgSign=false",
                "-c",
                "commit.gpgSign=false",
                *args,
            ],
            check=True,
            capture_output=True,
        )

    def test_history_scans_messages_idents_tags_and_refs(self):
        self.git("init", "-q", "-b", "main")
        self.git("add", "-A")
        self.git("commit", "-qm", f"This was {VOLUME}.", name="Done in 3 " + "weeks")
        self.git("tag", "-a", "v1", "-m", "I give talks " + "and workshops.")
        self.git("branch", "40" + "sessions")
        r = run(self.root, "--history")
        self.assertRed(r, "commits")
        self.assertIn("commits git-meta/commit/", r.stdout)
        self.assertIn("durations git-meta/ident/", r.stdout)
        self.assertIn("talks-workshops git-meta/tag/", r.stdout)
        self.assertIn("sessions git-meta/ref/", r.stdout)
        self.assertIn("email git-meta/ident/", r.stdout)

    def test_require_private_refuses_a_skip(self):
        r = run(self.root, "--require-private")
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)


@unittest.skipUnless(GATE.is_file(), f"private gate not checked out at {GATE}")
class PrivateGate(unittest.TestCase):
    """The real gate, with a temp term list holding one made-up term."""

    def setUp(self):
        CheckOutputs.setUp(self)  # the clean tree
        self.termdir = tempfile.TemporaryDirectory()  # outside the tree: never scanned
        self.terms = Path(self.termdir.name, "terms.txt")
        self.terms.write_text(TERM + "\n")
        self.env = {"SANITIZE_GATE": str(GATE), "SANITIZE_DENYLIST": str(self.terms)}

    def tearDown(self):
        self.tmp.cleanup()
        self.termdir.cleanup()

    def assertPrivateRed(self, r):
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("private: gate: FAIL", r.stdout)
        self.assertNotIn("public: " + TERM, r.stdout)

    def test_clean_tree_passes_the_real_gate(self):
        (self.root / "talk" / "index.html").write_text(
            "<p>A <b>gate</b> &amp; a check.</p>\n"
        )
        r = run(self.root, env=self.env)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("private: gate: PASS", r.stdout)

    def test_plain_term_fails(self):
        (self.root / "talk" / "talk.md").write_text(f"A {TERM} talk.\n")
        self.assertPrivateRed(run(self.root, env=self.env))

    def test_obfuscated_term_fails(self):
        half = TERM[:3], TERM[3:]
        cases = {
            "soft hyphen in talk.md": (
                "talk.md",
                f"A {half[0]}\u00ad{half[1]} talk.\n",
            ),
            "zero-width in talk.md": ("talk.md", f"A {half[0]}\u200b{half[1]} talk.\n"),
            "entity in talk.md": (
                "talk.md",
                f"A {half[0]}&#{ord(half[1][0])};{half[1][1:]} talk.\n",
            ),
            "tag in index.html": (
                "index.html",
                f"<p>A {half[0]}<b>{half[1]}</b> talk.</p>\n",
            ),
        }
        for label, (name, text) in cases.items():
            with self.subTest(label):
                (self.root / "talk" / name).write_text(text)
                try:
                    self.assertPrivateRed(run(self.root, env=self.env))
                finally:
                    (self.root / "talk" / name).unlink()

    def test_zero_width_term_in_pptx_notes_fails(self):
        (self.root / "talk" / "talk.pptx").write_bytes(
            pptx_with_notes(f"A {TERM[:3]}\u200b{TERM[3:]} talk.")
        )
        self.assertPrivateRed(run(self.root, env=self.env))

    def test_history_commit_message_term_fails(self):
        CheckOutputs.git(self, "init", "-q", "-b", "main")
        CheckOutputs.git(self, "add", "-A")
        CheckOutputs.git(self, "commit", "-qm", f"Add the {TERM} slide")
        r = run(self.root, "--history", env=self.env)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("private: gate: FAIL", r.stdout)
        self.assertIn("private: denylist raw/git-meta/commit/", r.stdout)


if __name__ == "__main__":
    unittest.main()
