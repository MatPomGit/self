"""Spójność indeksu materiałów z opublikowanymi plikami."""
from __future__ import annotations

import unittest
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "files"
SUBJECTS = (
    "psychoinformatyka",
    "robotyka-afektywna",
    "informatyka-poznawcza",
)


class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs).get("href"))


class MaterialsTests(unittest.TestCase):
    def test_material_directories_have_no_case_only_duplicates(self):
        """Własności zasobów nie mogą zależeć od wielkości liter systemu plików."""
        names = [path.name for path in MATERIALS.iterdir() if path.is_dir()]
        folded = [name.casefold() for name in names]
        self.assertEqual(len(folded), len(set(folded)),
                         "Katalogi materiałów różnią się tylko wielkością liter")
        self.assertTrue((MATERIALS / "robocze").is_dir())
        self.assertFalse((MATERIALS / "inne").exists())
        self.assertTrue((MATERIALS / "ignored/inne/analizy").is_dir())
        self.assertTrue((MATERIALS / "nowoczesne-technologie-w-psychologii").is_dir())
        self.assertFalse((MATERIALS / "Nowoczesne-technologie-w-psychologii").exists())
        for name in ("E-terapia.pdf", "E-terapia.pptx",
                     "intuicja_a_prbl.pdf", "intuicja_a_prbl.pptx"):
            with self.subTest(name=name):
                self.assertTrue((MATERIALS / "nowoczesne-technologie-w-psychologii" / name).is_file())

    def test_index_links_and_inventory(self):
        html = (MATERIALS / "index.html").read_text(encoding="utf-8")
        self.assertEqual(html.count("<script>"), 2)
        self.assertNotIn("<script src=", html)
        self.assertIn("self-theme", html)
        self.assertIn('id="theme-toggle"', html)
        self.assertIn("color-scheme:dark", html)
        self.assertIn("font:14px/1.5", html)
        self.assertIn("a:focus-visible", html)
        self.assertIn('class="materials-grid"', html)
        cards = re.findall(
            r'<section class="materials-group(?: materials-group--(?:wide|flow))*"'
            r'(?: data-materials-subject="[^"]+")?>'
            r'([\s\S]*?)</section>', html
        )
        self.assertGreaterEqual(len(cards), 17)
        for directory in (
            "narzędzia-dla-programistów",
            "wirtualna-i-rozszerzona-rzeczywistosc",
            "programowanie-aplikacji-mobilnych",
            "robotyka-afektywna",
            "informatyka-afektywna",
            "programowanie-gier-komputerowych",
            "psychoinformatyka",
            "informatyka-poznawcza",
            "seminaria-dyplomowe",
            "Kto-Co-Jak",
            "nowoczesne-technologie-w-psychologii",
            "analiza-eeg",
            "diagnoza-psychologiczna",
            "nawigacja-robotow-humanoidalnych",
            "neuropsychologia",
            "psychologia-poznawcza",
            "robocze",
        ):
            subject_cards = [c for c in cards if f'href="{directory}/' in c]
            self.assertEqual(len(subject_cards), 1, directory)
        self.assertIn('class="materials-columns"', html)
        self.assertIn('text-decoration:none', html)
        self.assertNotRegex(html, r'<a\b[^>]*>Laboratorium\s')
        self.assertIn("wirr_lab_08.pdf", html)
        self.assertIn("ndp__lab__09.pdf", html)
        self.assertIn("ra_w_07.pdf", html)
        self.assertNotIn('href="library/', html)

        parser = Anchors()
        parser.feed(html)
        self.assertTrue(parser.links)
        linked_files = set()
        curated = set(re.findall(r'\[[^\]\n]+\]\(([^)\s]+)\)',
                                 (MATERIALS / "robocze/links.md").read_text(encoding="utf-8")))
        external = set()
        for href in parser.links:
            with self.subTest(href=href):
                self.assertTrue(href)
                if urlsplit(href).scheme:
                    self.assertIn(urlsplit(href).scheme, {"http", "https"})
                    self.assertIn(href, curated)
                    external.add(href)
                    continue
                target = (MATERIALS / unquote(urlsplit(href).path)).resolve()
                self.assertTrue(target.is_relative_to(ROOT))
                if target.is_dir():
                    target /= "index.html"
                self.assertTrue(target.is_file(), href)
                linked_files.add(target)

        self.assertEqual(external, curated)
        public_files = {
            path.resolve() for path in MATERIALS.rglob("*")
            if path.is_file() and path != MATERIALS / "index.html"
            and path.relative_to(MATERIALS).parts[0] != "ignored"
        }
        self.assertFalse(
            public_files - linked_files,
            f"Pliki pominięte w indeksie: {sorted(public_files - linked_files)}",
        )


    def test_subject_order_and_file_colors(self):
        """Pokrewne przedmioty sąsiadują, a typ materiału ma własny kolor."""
        html = (MATERIALS / "index.html").read_text(encoding="utf-8")
        titles = re.findall(r"<h4>([^<]+)</h4>", html)
        self.assertEqual(titles[:18], [
            "Kto, co, jak",
            "Narzędzia dla programistów",
            "Programowanie aplikacji mobilnych",
            "Programowanie gier komputerowych",
            "Wirtualna i rozszerzona rzeczywistość",
            "Nawigacja robotów humanoidalnych",
            "Robotyka afektywna",
            "Informatyka afektywna",
            "Informatyka poznawcza",
            "Psychoinformatyka",
            "Analiza EEG",
            "Neuropsychologia",
            "Psychologia poznawcza",
            "Diagnoza psychologiczna",
            "Nowoczesne technologie w psychologii",
            "Seminaria dyplomowe",
            "Przydatne linki",
            "Robocze",
        ])
        for selector in (
            ".materials-list a.material-link--lecture",
            ".materials-list a.material-link--lab",
        ):
            self.assertIn(selector, html)
        for variable in ("--lecture:", "--lab:", "--heading:"):
            self.assertEqual(len(re.findall(re.escape(variable) + r"#[0-9a-fA-F]{6}", html)), 2)
        self.assertIn('font-size:.86rem;line-height:1.15;font-weight:700;color:var(--heading)', html)
        # Klasyfikacja wynika z geometrii. Test osobny sprawdza jej poprawność.
        self.assertIn('class="material-link--lecture"', html)
        self.assertIn('class="material-link--lab"', html)

    def test_working_analysis_pdfs_have_uniform_color_before_and_after_packaging(self):
        from scripts.build_short_links import rewrite_index

        html = (MATERIALS / "index.html").read_text(encoding="utf-8")
        style = html.split("<style>", 1)[1].split("</style>", 1)[0]
        direct = '.materials-list a[href^="robocze/analizy/"][href$=".pdf" i]'
        alias = ('.materials-list a[data-original-url^="robocze/analizy/"]'
                 '[data-original-url$=".pdf" i]')
        rule = direct + ",\n" + alias + "{color:var(--lab)}"
        self.assertIn(rule, style)
        self.assertGreater(style.index(rule),
                           style.index(".materials-list a.material-link--lab"))
        # Geometry-free PDF links must keep their color after short-link rewriting.
        source = '<li><a href="robocze/analizy/report.PDF" download>Report</a></li>'
        rendered, count = rewrite_index(source, {
            "robocze/analizy/report.PDF": "robocze/analizy/report/",
        })
        self.assertEqual(count, 1)
        self.assertIn('data-original-url="robocze/analizy/report.PDF"', rendered)
        self.assertIn('href="robocze/analizy/report/"', rendered)
        self.assertIn("<h4>Robocze</h4>", html)
        self.assertNotIn("<h4>Pozostałe</h4>", html)

    def test_pam_lecture_codes_and_hover_titles(self):
        """Wykłady PAM mają krótkie nazwy nawet przed uruchomieniem JavaScriptu."""
        html = (MATERIALS / "index.html").read_text(encoding="utf-8")
        lecture_links = re.findall(
            r'<a class="material-link--lecture" '
            r'href="programowanie-aplikacji-mobilnych/pam_w(\d{2})_[^"]+\.pdf" '
            r'download title="(w_\d{2} · [^"]+)">(w_\d{2})</a>',
            html,
        )
        self.assertEqual(len(lecture_links), 12)
        for number, full_title, short_title in lecture_links:
            self.assertEqual(short_title, f"w_{number}")
            self.assertTrue(full_title.startswith(short_title + " · "))

        modern = re.search(
            r"<h4>Nowoczesne technologie w psychologii</h4>(.*?)</section>",
            html, re.S,
        )
        self.assertIsNotNone(modern)
        modern_lectures = re.findall(
            r'href="[^"]+\.pdf" download title="(w_\d{2} · [^"]+)">(w_\d{2})</a>',
            modern.group(1),
        )
        self.assertEqual(len(modern_lectures), 7)
        self.assertEqual(
            [short for _, short in modern_lectures],
            [f"w_{n:02d}" for n in range(1, 8)],
        )

    def test_pptx_links_are_dark_orange_in_both_themes(self):
        html = (MATERIALS / "index.html").read_text(encoding="utf-8")
        style = html.split("<style>", 1)[1].split("</style>", 1)[0]
        self.assertIn("--pptx:#9b4400", style)
        self.assertIn("--pptx:#f0a14a", style)
        self.assertIn('a[href$=".pptx" i]:visited{color:var(--pptx)}', style)
        self.assertRegex(html, r'href="[^"]+\.pptx"')


    def test_format_colors_override_document_kind(self):
        """PPTX, TeX i HTML zachowują swoje kolory także z klasą wykład/lab."""
        html = (MATERIALS / "index.html").read_text(encoding="utf-8")
        style = html.split("<style>", 1)[1].split("</style>", 1)[0]
        lecture = style.index(".materials-list a.material-link--lecture")
        lab = style.index(".materials-list a.material-link--lab")
        for extension, variable, light, dark in (
            ("pptx", "pptx", "#9b4400", "#f0a14a"),
            ("tex", "tex", "#754a84", "#cbb0ea"),
            ("html", "html", "#1b6a75", "#83d6df"),
        ):
            with self.subTest(extension=extension):
                selector = (
                    f'.materials-list a[href$=".{extension}" i],'
                    f'.materials-list a[href$=".{extension}" i]:visited'
                    f'{{color:var(--{variable})}}'
                )
                self.assertIn(selector, style)
                self.assertGreater(style.index(selector), lecture)
                self.assertGreater(style.index(selector), lab)
                self.assertEqual(style.count(f"--{variable}:{light}"), 1)
                self.assertEqual(style.count(f"--{variable}:{dark}"), 1)
                self.assertRegex(html, rf'href="[^"]+\.{extension}"')

    def test_descriptive_material_headings_and_verified_tooltips(self):
        """Nagłówki typów materiałów i tytuły źródłowe nie są generyczne."""
        html = (MATERIALS / "index.html").read_text(encoding="utf-8")
        self.assertNotIn("<h5>Laboratoria PDF</h5>", html)
        self.assertNotIn("<h5>Labs PDF</h5>", html)
        self.assertNotIn("<h5>labs PDF</h5>", html)
        self.assertNotIn("<h5>PDF</h5>", html)
        self.assertIn("<h5>Wykłady</h5>", html)
        self.assertIn("<h5>Laboratoria</h5>", html)
        self.assertIn('data-material-title="Interakcja człowiek–system w XR"', html)
        self.assertIn('data-material-title="Śledzenie i rozumienie sceny"', html)
        self.assertIn("function tooltipFor(link)", html)
        self.assertIn("link.setAttribute('title', tooltip)", html)
        self.assertIn("subgroup.hidden = !subgroup.querySelector(", html)

    def test_compact_subgroups_have_no_fill_and_small_margins(self):
        """Nagłówki podgrup są mniejsze, a wewnętrzne ramki przezroczyste."""
        html = (MATERIALS / "index.html").read_text(encoding="utf-8")
        style = html.split("<style>", 1)[1].split("</style>", 1)[0]
        self.assertIn("h5{font-size:.5rem;", style)
        headings = re.findall(r'<div class="materials-subgroup">\s*<h([1-6])>', html)
        self.assertTrue(headings)
        self.assertEqual(set(headings), {"5"})
        self.assertIn("margin:0 0 1px}", style)
        subgroup = re.search(r"(?m)^\.materials-subgroup\{([^}]+)\}", style)
        self.assertIsNotNone(subgroup)
        self.assertIn("background:transparent", subgroup.group(1))
        self.assertIn("padding:2px 2px 2px", subgroup.group(1))
        self.assertIn("border:1px solid var(--subgroup-line)", subgroup.group(1))
        self.assertIn("margin-top:2px", subgroup.group(1))
        self.assertIn("--subgroup-line:rgba(70,80,90,.14)", style)
        self.assertIn("--subgroup-line:rgba(205,215,230,.13)", style)
        self.assertRegex(html, r"<h[2-5]>Wirtualna i rozszerzona rzeczywistość</h[2-5]>")
        self.assertNotIn("Wirtualna i rozszerzona rzeczywistość (WiRR)", html)
    def test_subject_pages_have_valid_navigation(self):
        """Strony przedmiotów nie odsyłają do pustych lub usuniętych zasobów."""
        for subject in SUBJECTS:
            page = MATERIALS / subject / "index.html"
            html = page.read_text(encoding="utf-8")
            parser = Anchors()
            parser.feed(html)
            self.assertNotIn('href="#"', html, subject)
            for href in parser.links:
                with self.subTest(subject=subject, href=href):
                    self.assertTrue(href)
                    parts = urlsplit(href)
                    if parts.scheme or parts.netloc:
                        continue
                    self.assertNotEqual(href, "#")
                    target = (page.parent / unquote(parts.path)).resolve()
                    self.assertTrue(target.is_relative_to(ROOT))
                    if target.is_dir():
                        target /= "index.html"
                    self.assertTrue(target.is_file(), href)
                    if parts.fragment:
                        target_html = target.read_text(encoding="utf-8")
                        self.assertIn(f'id="{unquote(parts.fragment)}"', target_html)
        robotics = (MATERIALS / "robotyka-afektywna" / "index.html")
        html = robotics.read_text(encoding="utf-8")
        for number in range(1, 8):
            filename = "ra_w_01.pdf" if number == 1 else f"ra_w_0{number}.pdf"
            self.assertIn(f'href="{filename}"', html)

    def test_expected_html_pages_exist(self):
        for subject in SUBJECTS:
            self.assertTrue((MATERIALS / subject / "index.html").is_file())
        ndp = MATERIALS / "narzędzia-dla-programistów"
        wirr = MATERIALS / "wirtualna-i-rozszerzona-rzeczywistosc"
        for number in range(2, 7):
            self.assertTrue((ndp / f"ndp_lab_{number:02}.html").is_file())
        for number in range(1, 5):
            self.assertTrue((wirr / f"wirr_blok_{number:02}.html").is_file())

    def test_removed_subject_pages_absent(self):
        for subject in ("bash", "latex", "git", "vim",
                        "algorytmy", "aplikacje-mobilne"):
            with self.subTest(subject=subject):
                self.assertFalse((MATERIALS / subject / "index.html").exists())
        for name in ("ascii_player", "student", "system_tui"):
            self.assertTrue(
                (MATERIALS / "narzędzia-dla-programistów" / name).is_file()
            )

    def test_legacy_scaffolding_absent(self):
        for path in ("wirr", "lectures", "library", "f", "h", "p",
                     "files/wirr", "assets/wirr.js",
                     "assets/library.json", "tools/build_library.py"):
            with self.subTest(path=path):
                self.assertFalse((ROOT / path).exists())


if __name__ == "__main__":
    unittest.main()
