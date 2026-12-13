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
    def export(self, text):
        deck = Presentation()
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.shapes.add_textbox(0, 0, 100, 100).text_frame.text = text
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


if __name__ == "__main__":
    unittest.main()
