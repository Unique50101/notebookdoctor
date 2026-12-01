import json
import tempfile
import unittest
from pathlib import Path
from subprocess import CalledProcessError
from nbdoc import diagnose, repair
from nbdoc.cli import verify

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"

class NotebookTests(unittest.TestCase):
    def test_example_report(self):
        result = diagnose(EXAMPLES / "broken.ipynb")
        self.assertEqual(result["score"], 70)
        self.assertEqual([(f["rule"], f["cell"]) for f in result["findings"]],
                         [("name", 1), ("file", 3), ("gpu", 4)])

    def test_clean_run(self):
        self.assertEqual(diagnose(EXAMPLES / "healthy.ipynb")["score"], 100)
        verify(EXAMPLES / "healthy.ipynb")

    def test_execution_failure(self):
        with self.assertRaises(CalledProcessError):
            verify(EXAMPLES / "broken.ipynb")

    def test_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "model.ipynb"
            book = json.loads((EXAMPLES / "healthy.ipynb").read_text())
            book["cells"][0].update(source=["!pip install missingexample==1"], execution_count=8)
            book["cells"][1].update(source="import nbdoc_missing_example", execution_count=2)
            original = json.dumps(book)
            p.write_text(original)
            self.assertEqual({f["rule"] for f in diagnose(p)["findings"]}, {"version","pip","order","dependency"})
            fixed = repair(p)
            self.assertEqual(p.read_text(), original)
            cells = json.loads(fixed.read_text())["cells"]
            self.assertTrue(cells[0]["source"].startswith("%pip"))
            self.assertIsNone(cells[1]["execution_count"])
            with self.assertRaises(FileExistsError):
                repair(p)

    def test_visual_formats(self):
        from nbdoc.report import Report
        result = Report(score=90, findings=[dict(rule="file", cell=2, message="Missing <demo>.")])
        self.assertIn("ERROR  |  Cell 2", result.terminal(False))
        self.assertIn("\033[31m", result.terminal(True))
        self.assertIn("&lt;demo&gt;", result._repr_html_())
        self.assertNotIn("<demo>", result._repr_html_())
