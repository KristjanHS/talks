import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
try:
    from pptx import Presentation
    import export_talk
except ImportError:  # python-pptx lives in slide-pipeline's venv
    Presentation = None


@unittest.skipIf(Presentation is None, "python-pptx not installed")
class SlideText(unittest.TestCase):
    def export(self, *texts):
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        for top, text in enumerate(texts):
            slide.shapes.add_textbox(0, top, 100, 100).text_frame.text = text
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "d.pptx"
            deck.save(path)
            return export_talk.slides(path)[0]

    def test_shortened_title_keeps_full_text(self):
        quote = "A rule is an instruction, and an instruction is a request. A check is what refuses."
        out = self.export(quote)
        self.assertTrue(out["title"].endswith("…"))
        self.assertEqual(out["lines"], [quote])

    def test_short_title_is_not_repeated(self):
        self.assertEqual(self.export("Short title")["lines"], [])

    def test_shortened_first_title_does_not_replace_the_subtitle(self):
        title = "A very long title that certainly runs well past the sixty character limit here"
        deck = [self.export(title, "Real subtitle")]
        self.assertEqual(export_talk.markdown(deck, 2, "my-talk").splitlines()[2], "Real subtitle")
        self.assertIn("[web page](https://kristjanhs.github.io/talks/my-talk/)", export_talk.markdown(deck, 2, "my-talk"))
        self.assertIn('<p class="sub">Real subtitle</p>', export_talk.page(deck, 2))

    def test_note_url_is_a_link_without_its_trailing_period(self):
        deck = [{**self.export("Title"), "notes": ["The fix: https://github.com/o/r/commit/abc#L1."]}]
        self.assertIn(
            '<p>The fix: <a href="https://github.com/o/r/commit/abc#L1">https://github.com/o/r/commit/abc#L1</a>.</p>',
            export_talk.page(deck, 2),
        )


if __name__ == "__main__":
    unittest.main()
