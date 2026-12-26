"""Regression coverage for the Pages generator hardening."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from scripts.sync_materials import render, render_useful_links
from scripts.classify_materials import classify
from scripts.build_short_links import BASELINE, pdf_routes, rewrite_index
from scripts.validate_site import artifact, check_script

ROOT = Path(__file__).resolve().parents[1]


class PagesRegressionGuards(unittest.TestCase):
    def test_card_attributes_and_single_quotes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "course").mkdir()
            (root / "course" / "a.pdf").touch()
            html = """<div class="materials-grid"><section data-materials-subject='course' class='materials-group'><li><a href='course/a.pdf'>A</a></li></section></div>"""
            output, failures = render(html, root)
            self.assertEqual(failures, [])
            self.assertEqual(output, html)

    def test_marker_damage_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "robocze").mkdir()
            (root / "robocze" / "links.md").write_text("**Tools**\n- [A](https://example.org)\n")
            for markers in ("", "<!-- USEFUL LINKS BEGIN -->",
                            "<!-- USEFUL LINKS BEGIN --><!-- USEFUL LINKS END -->" * 2,
                            "<!-- AUTO MATERIALS END -->"):
                html = '<div class="materials-grid"><section class="materials-group"></section>' + markers + '</div>'
                output, failures = render(html, root)
                self.assertEqual(output, html)
                self.assertTrue(failures)

    def test_balanced_url_and_malformed_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "links.md"
            path.write_text("**Tools**\n- [A](https://example.org/a(b)c)\n- [Broken](https://example.org/a(b)\n")
            failures = []
            html = render_useful_links(path, failures)
            self.assertIn('href="https://example.org/a(b)c"', html)
            self.assertEqual(len(failures), 1)

    def test_classification_with_extra_attributes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.pdf").touch()
            html = """<li id="row"><a title="A" href='a.pdf' class="old">A</a></li>"""
            with patch("scripts.classify_materials.dimensions", return_value=(1920, 1080)):
                output, changes = classify(html, root)
                self.assertIn('class="old material-link--lecture"', output)
                self.assertEqual(len(changes), 1)
                self.assertEqual(classify(output, root)[1], [])

    def test_single_quote_short_link(self):
        html, count = rewrite_index("<a title='A' href = 'course/a.pdf' download>A</a>",
                                    {"course/a.pdf": "c/a/"})
        self.assertEqual(count, 1)
        self.assertIn('href="c/a/" data-original-url="course/a.pdf"', html)
        self.assertNotIn(" download", html)

    def test_published_baseline_and_stability(self):
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))
        self.assertEqual(len(baseline), 225)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in baseline:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            # Exact equivalence with the previous ranking for the frozen input.
            self.assertEqual(pdf_routes(root), baseline)
            before = pdf_routes(root, baseline=baseline)
            new = root / "psychoinformatyka" / "pi_w01.pdf"
            if new.exists():
                new = root / "psychoinformatyka" / "pi-w01.pdf"
            self.assertFalse(new.exists())
            new.touch()
            after = pdf_routes(root, baseline=baseline)
            self.assertTrue(all(after[name] == route for name, route in before.items()))
            self.assertEqual(len(after), len(set(after.values())))

    def test_artifact_missing_reference_and_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "files").mkdir()
            (root / "404.html").touch()
            (root / "a").mkdir()
            (root / "a" / "index.html").write_text('<a href="../files/dashboard.json">Dashboard</a>')
            (root / "files" / "dashboard.json").touch()
            (root / "index.html").write_text('<a href="/files/missing.pdf">missing</a>')
            with self.assertRaisesRegex(ValueError, "invalid published reference"):
                artifact(root)
            (root / "files" / "missing.pdf").touch()
            artifact(root)
            (root / "files" / "dashboard.json").unlink()
            with self.assertRaisesRegex(ValueError, "invalid published reference"):
                artifact(root)
            (root / "files" / "dashboard.json").touch()
            (root / "files" / "ignored").mkdir()
            with self.assertRaisesRegex(ValueError, "Archive"):
                artifact(root)

    def test_node_rejects_broken_script(self):
        import shutil
        if not shutil.which("node"):
            self.skipTest("Node unavailable")
        check_script("const x = 1;", "commonjs", "valid")
        with self.assertRaisesRegex(ValueError, "broken"):
            check_script("const x = '", "commonjs", "broken")
