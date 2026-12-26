#!/usr/bin/env python3
"""Fail fast on source syntax and validate the assembled publication artifact."""
from __future__ import annotations

import argparse
from html.parser import HTMLParser
from pathlib import Path
import subprocess
from urllib.parse import unquote, urlsplit

if __package__:
    from .public_materials import public_material_files
else:
    from public_materials import public_material_files

ROOT = Path(__file__).resolve().parents[1]
SCRIPT_TYPES = {"", "text/javascript", "application/javascript", "module"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.refs = []
        self.scripts = []
        self._script = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.refs.extend(value for key, value in attrs.items()
                         if key in {"href", "src", "poster", "data-original-url"} and value)
        if tag == "script" and not attrs.get("src"):
            kind = (attrs.get("type") or "").strip().lower()
            if kind in SCRIPT_TYPES:
                self._script = (kind, [])

    def handle_data(self, data):
        if self._script is not None:
            self._script[1].append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            kind, parts = self._script
            self.scripts.append((kind, "".join(parts)))
            self._script = None


def pages(site: Path):
    return [site / "index.html", site / "404.html", site / "a" / "index.html",
            *(p for p in public_material_files(site / "files") if p.suffix.lower() == ".html")]


def read_page(path: Path) -> Page:
    parser = Page()
    parser.feed(path.read_text(encoding="utf-8"))
    parser.close()
    if parser._script is not None:
        raise ValueError(f"Unclosed script in {path}")
    return parser


def syntax(site: Path):
    for path in sorted((site / "docs" / "assets" / "js").glob("*.js")):
        content = path.read_text(encoding="utf-8")
        mode = "module" if path.name == "anime-animations.js" else "commonjs"
        check_script(content, mode, str(path))
    for path in sorted((site / "tests").glob("*.js")):
        check_script(path.read_text(encoding="utf-8"), "commonjs", str(path))
    for path in pages(site):
        for number, (kind, content) in enumerate(read_page(path).scripts, 1):
            check_script(content, "module" if kind == "module" else "commonjs",
                         f"{path} inline script {number}")


def check_script(content: str, mode: str, label: str):
    result = subprocess.run(["node", "--check", "--input-type=" + mode],
                            input=content, text=True, capture_output=True)
    if result.returncode:
        raise ValueError(f"{label}:\n{result.stderr}")


def artifact(site: Path):
    site = site.resolve()
    if (site / "files" / "ignored").exists():
        raise ValueError("Archive included in publication")
    for path in pages(site):
        # The 404 page deliberately handles arbitrary incoming relative URLs.
        if path.name == "404.html" and path.parent == site:
            continue
        for href in read_page(path).refs:
            part = urlsplit(href)
            if part.scheme or part.netloc or not part.path:
                continue
            rel = unquote(part.path)
            if rel.startswith("/self/"):
                target = site / rel.removeprefix("/self/")
            elif rel.startswith("/"):
                target = site / rel.lstrip("/")
            else:
                target = path.parent / rel
            target = target.resolve()
            if (not target.is_relative_to(site)
                    or target.is_relative_to(site / "files" / "ignored")
                    or not (target.is_file() or (target / "index.html").is_file())):
                raise ValueError(f"{path}: invalid published reference {href}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--syntax", action="store_true")
    action.add_argument("--artifact", type=Path)
    args = parser.parse_args()
    if args.syntax:
        syntax(ROOT)
    else:
        artifact(args.artifact)
    print("[PASS] Site validation")


if __name__ == "__main__":
    main()
