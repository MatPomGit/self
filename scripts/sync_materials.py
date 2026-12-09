#!/usr/bin/env python3
"""Reconcile the static materials page with the current repository inventory.

Preserve hand-written descriptions and ordering. New files are appended to their
subject card during CI; no GitHub credentials or repository commits are needed.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from html import escape, unescape
import os
from pathlib import Path
import re
from urllib.parse import quote, unquote, urlsplit

if __package__:
    from .public_materials import public_material_files
else:  # Direct CLI invocation: python scripts/sync_materials.py
    from public_materials import public_material_files

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "files" / "index.html"
CARD = re.compile(
    r'<section class="materials-group(?: materials-group--(?:wide|flow))*"'
    r'(?: data-materials-subject="[^"]+")?>[\s\S]*?</section>'
)
LINK = re.compile(r'(?P<before><a\b[^>]*\bhref=")(?P<href>[^"]+)(?P<after>")')
SINGLE_LINK_ITEM = re.compile(
    r'<li\b[^>]*>\s*<a\b[^>]*\bhref="[^"]+"[^>]*>[\s\S]*?</a>\s*</li>',
    re.I,
)
AUTO = re.compile(
    r'\n?<!-- AUTO MATERIALS BEGIN -->[\s\S]*?<!-- AUTO MATERIALS END -->\n?'
)
VERSION = re.compile(r'(?i)(?:[._-]v\d+(?:[._]\d+)*)


def inventory(materials: Path) -> dict[str, Path]:
    """Inventory regular public files, not the generated root index."""
    return {
        path.relative_to(materials).as_posix(): path
        for path in public_material_files(materials)
        if path != materials / "index.html"
    }


def file_key(name: str) -> str:
    stem = VERSION.sub("", Path(name).stem)
    return re.sub(r"[^a-z0-9]", "", stem.casefold()).replace("z2013", "2013")


def target_of(href: str, files: dict[str, Path]) -> str | None:
    part = urlsplit(unescape(href))
    if part.scheme or part.netloc or not part.path:
        return None
    relative = unquote(part.path).removeprefix("./")
    if relative.endswith("/"):
        relative += "index.html"
    return relative if relative in files else None


def relocation_candidates(href: str, files: dict[str, Path]) -> list[str]:
    """Return all plausible matches; ambiguity must not be silently repaired."""
    current = unquote(urlsplit(unescape(href)).path).removeprefix("./")
    parts = Path(current).parts
    if not parts:
        return []
    subject = parts[0]
    basename = Path(current).name.casefold()
    candidates = [
        name for name in files
        if Path(name).parts[0] == subject
        and Path(name).name.casefold() == basename
    ]
    if candidates:
        return candidates
    key = file_key(current)
    suffix = Path(current).suffix.casefold()
    return [
        name for name in files
        if Path(name).parts[0] == subject
        and Path(name).suffix.casefold() == suffix
        and file_key(name) == key
    ]


def relocated(href: str, files: dict[str, Path]) -> str | None:
    candidates = relocation_candidates(href, files)
    return candidates[0] if len(candidates) == 1 else None


def href_for(name: str) -> str:
    if name.endswith("/index.html"):
        name = name[:-len("index.html")]
    return quote(name, safe="/-._~()")


def label_for(name: str) -> str:
    path = Path(name)
    if path.name == "index.html":
        return "Strona przedmiotu"
    return path.stem.replace("_", " ").replace("-", " ").strip() or path.name


def render(
    source: str, materials: Path, *, repair_missing: bool = False,
    warnings: list[str] | None = None,
) -> tuple[str, list[str]]:
    """Regenerate HTML; optionally omit simple stale links in ephemeral CI builds."""
    files = inventory(materials)
    source = AUTO.sub("\n", source)
    failures: list[str] = []
    seen: set[str] = set()
    subjects: set[str] = set()

    def update_card(match: re.Match[str]) -> str:
        card = match.group(0)
        paths: set[str] = set()

        def fix_link(m: re.Match[str]) -> str:
            href = m.group("href")
            part = urlsplit(unescape(href))
            if part.scheme or part.netloc or part.path.startswith("../"):
                failures.append(f"Unsupported link in materials card: {href}")
                return m.group(0)
            path = target_of(href, files)
            if path is None:
                path = relocated(href, files)
                if path is None:
                    failures.append(f"Missing/ambiguous material: {href}")
                    return m.group(0)
                href = href_for(path)
            seen.add(path)
            paths.add(path.split("/", 1)[0])
            return m.group("before") + escape(href, quote=True) + m.group("after")

        if repair_missing:
            def remove_stale_item(m: re.Match[str]) -> str:
                item = m.group(0)
                link = LINK.search(item)
                if link is None:
                    return item
                href = link.group("href")
                part = urlsplit(unescape(href))
                if part.scheme or part.netloc or part.path.startswith("../"):
                    return item
                if target_of(href, files) or relocation_candidates(href, files):
                    return item
                if warnings is not None:
                    warnings.append(f"Removed missing standalone material link: {href}")
                return ""
            card = SINGLE_LINK_ITEM.sub(remove_stale_item, card)
        card = LINK.sub(fix_link, card)
        if len({path.casefold() for path in paths}) > 1:
            failures.append(f"Mixed subject paths in one materials card: {sorted(paths)}")
        subjects.update(paths)
        tag = re.search(r'data-materials-subject="([^"]+)"', card)
        subject = unescape(tag.group(1)) if tag else next(iter(paths), None)
        if subject:
            missing = sorted(
                (name for name in files
                 if name.split("/", 1)[0].casefold() == subject.casefold()
                 and name not in seen),
                key=str.casefold,
            )
            if missing:
                card = add_links(card, missing, subject)
                seen.update(missing)
        return card

    result = CARD.sub(update_card, source)
    remaining = sorted(
        (name for name in files if name not in seen), key=str.casefold
    )
    by_subject: dict[str, list[str]] = defaultdict(list)
    for name in remaining:
        by_subject[name.split("/", 1)[0]].append(name)
    if by_subject:
        new_cards = []
        for subject, names in sorted(by_subject.items(), key=lambda item: item[0].casefold()):
            title = escape(subject.replace("-", " ").replace("_", " ").capitalize())
            blank = (f'<section class="materials-group" '
                     f'data-materials-subject="{escape(subject, quote=True)}">\n'
                     f'<h4>{title}</h4>\n</section>')
            new_cards.append(add_links(blank, names, subject))
        # Locate the grid's matching closing div even with a surrounding main.
        grid = re.search(
            r'<div\b[^>]*class="[^"]*\bmaterials-grid\b[^"]*"[^>]*>', result
        )
        close = None
        if grid:
            depth = 1
            for tag in re.finditer(r'</?div\b[^>]*>', result[grid.end():], re.I):
                depth += -1 if tag.group().startswith("</") else 1
                if depth == 0:
                    close = grid.end() + tag.start()
                    break
        if close is None:
            failures.append("Cannot locate end of materials grid")
        else:
            result = result[:close] + "\n".join(new_cards) + "\n" + result[close:]
    if not CARD.search(source):
        failures.append("No materials cards found")
    result = USEFUL_LINKS.sub(lambda _: render_useful_links(files.get(LINKS_SOURCE), failures), result)
    return result, failures


def add_links(card: str, names: list[str], subject: str) -> str:
    grouped: dict[str, list[str]] = defaultdict(list)
    for name in names:
        remainder = Path(*Path(name).parts[1:])
        group = remainder.parent.as_posix()
        grouped[group].append(name)
    blocks = ["<!-- AUTO MATERIALS BEGIN -->"]
    for group, entries in sorted(grouped.items(), key=lambda item: item[0].casefold()):
        title = "Nowe materiały" if group == "." else group.replace("/", " / ").replace("-", " ").capitalize()
        blocks.extend([
            '<div class="materials-subgroup">',
            f"<h5>{escape(title)}</h5>",
            '<ul class="materials-list">',
        ])
        for name in entries:
            href = escape(href_for(name), quote=True)
            label = escape(label_for(name))
            download = "" if Path(name).suffix.casefold() == ".html" else " download"
            blocks.append(
                f'<li><a href="{href}"{download} '
                f'title="{escape(Path(name).name, quote=True)}">{label}</a></li>'
            )
        blocks.extend(["</ul>", "</div>"])
    blocks.append("<!-- AUTO MATERIALS END -->")
    # Canonicalize whitespace before the generated block for repeatable builds.
    position = card.rfind("</section>")
    card = card[:position].rstrip() + card[position:]
    return card.replace("</section>", "\n" + "\n".join(blocks) + "\n</section>", 1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--repair-missing", action="store_true",
                        help="Omit missing standalone links from temporary generated index")
    args = parser.parse_args()
    if args.repair_missing and not args.write:
        parser.error("--repair-missing is supported only with --write")
    source = INDEX.read_text(encoding="utf-8")
    warnings: list[str] = []
    output, failures = render(source, INDEX.parent,
                              repair_missing=args.repair_missing, warnings=warnings)
    for warning in warnings:
        print("[WARN] " + warning)
        safe = warning.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::warning::{safe}")
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if summary and warnings:
        with open(summary, "a", encoding="utf-8") as report:
            report.write(f"\n### Repaired {len(warnings)} missing material link(s)\n")
            for warning in warnings:
                report.write(f"- {warning}\n")
    for failure in failures:
        print("[FAIL] " + failure)
    if failures:
        print(f"[DONE] MATERIALS_INDEX_FAIL;issues={len(failures)}")
        return 1
    if args.check and output != source:
        print("[FAIL] MATERIALS_INDEX_STALE (run --write)")
        return 1
    if args.write and output != source:
        INDEX.write_text(output, encoding="utf-8")
    print(f"[DONE] MATERIALS_INDEX_PASS;files={len(inventory(INDEX.parent))};updated={output != source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
)
USEFUL_LINKS = re.compile(r'<!-- USEFUL LINKS BEGIN -->[\s\S]*?<!-- USEFUL LINKS END -->')
LINKS_SOURCE = "robocze/links.md"
MARKDOWN_LINK = re.compile(r'\[([^\]\n]+)\]\(([^)\s]+)\)')


def render_useful_links(path: Path | None, failures: list[str]) -> str:
    """Render the curated Markdown link list, separate from downloadable files."""
    start, end = "<!-- USEFUL LINKS BEGIN -->", "<!-- USEFUL LINKS END -->"
    if path is None:
        return start + "\n" + end
    blocks = [start, '<section class="materials-links-card">', "<h4>Przydatne linki</h4>"]
    opened = False
    for line in path.read_text(encoding="utf-8").splitlines():
        heading = re.fullmatch(r'\*\*(.+)\*\*', line.strip())
        if heading:
            if opened:
                blocks.append("</ul>")
            blocks.extend([f"<h5>{escape(heading[1])}</h5>", "<ul>"])
            opened = True
            continue
        for label, href in MARKDOWN_LINK.findall(line):
            try:
                parsed = urlsplit(href)
                allowed = parsed.scheme in {"http", "https"} and bool(parsed.hostname) and not parsed.username
            except ValueError:
                allowed = False
            if not allowed or not opened:
                failures.append(f"Invalid curated link: {href}")
                continue
            blocks.append(f'<li><a href="{escape(href, quote=True)}">{escape(label)}</a></li>')
    if opened:
        blocks.append("</ul>")
    blocks.extend(["</section>", end])
    return "\n".join(blocks)


def inventory(materials: Path) -> dict[str, Path]:
    """Inventory regular public files, not the generated root index."""
    return {
        path.relative_to(materials).as_posix(): path
        for path in public_material_files(materials)
        if path != materials / "index.html"
    }


def file_key(name: str) -> str:
    stem = VERSION.sub("", Path(name).stem)
    return re.sub(r"[^a-z0-9]", "", stem.casefold()).replace("z2013", "2013")


def target_of(href: str, files: dict[str, Path]) -> str | None:
    part = urlsplit(unescape(href))
    if part.scheme or part.netloc or not part.path:
        return None
    relative = unquote(part.path).removeprefix("./")
    if relative.endswith("/"):
        relative += "index.html"
    return relative if relative in files else None


def relocation_candidates(href: str, files: dict[str, Path]) -> list[str]:
    """Return all plausible matches; ambiguity must not be silently repaired."""
    current = unquote(urlsplit(unescape(href)).path).removeprefix("./")
    parts = Path(current).parts
    if not parts:
        return []
    subject = parts[0]
    basename = Path(current).name.casefold()
    candidates = [
        name for name in files
        if Path(name).parts[0] == subject
        and Path(name).name.casefold() == basename
    ]
    if candidates:
        return candidates
    key = file_key(current)
    suffix = Path(current).suffix.casefold()
    return [
        name for name in files
        if Path(name).parts[0] == subject
        and Path(name).suffix.casefold() == suffix
        and file_key(name) == key
    ]


def relocated(href: str, files: dict[str, Path]) -> str | None:
    candidates = relocation_candidates(href, files)
    return candidates[0] if len(candidates) == 1 else None


def href_for(name: str) -> str:
    if name.endswith("/index.html"):
        name = name[:-len("index.html")]
    return quote(name, safe="/-._~()")


def label_for(name: str) -> str:
    path = Path(name)
    if path.name == "index.html":
        return "Strona przedmiotu"
    return path.stem.replace("_", " ").replace("-", " ").strip() or path.name


def render(
    source: str, materials: Path, *, repair_missing: bool = False,
    warnings: list[str] | None = None,
) -> tuple[str, list[str]]:
    """Regenerate HTML; optionally omit simple stale links in ephemeral CI builds."""
    files = inventory(materials)
    source = AUTO.sub("\n", source)
    failures: list[str] = []
    seen: set[str] = set()
    subjects: set[str] = set()

    def update_card(match: re.Match[str]) -> str:
        card = match.group(0)
        paths: set[str] = set()

        def fix_link(m: re.Match[str]) -> str:
            href = m.group("href")
            part = urlsplit(unescape(href))
            if part.scheme or part.netloc or part.path.startswith("../"):
                failures.append(f"Unsupported link in materials card: {href}")
                return m.group(0)
            path = target_of(href, files)
            if path is None:
                path = relocated(href, files)
                if path is None:
                    failures.append(f"Missing/ambiguous material: {href}")
                    return m.group(0)
                href = href_for(path)
            seen.add(path)
            paths.add(path.split("/", 1)[0])
            return m.group("before") + escape(href, quote=True) + m.group("after")

        if repair_missing:
            def remove_stale_item(m: re.Match[str]) -> str:
                item = m.group(0)
                link = LINK.search(item)
                if link is None:
                    return item
                href = link.group("href")
                part = urlsplit(unescape(href))
                if part.scheme or part.netloc or part.path.startswith("../"):
                    return item
                if target_of(href, files) or relocation_candidates(href, files):
                    return item
                if warnings is not None:
                    warnings.append(f"Removed missing standalone material link: {href}")
                return ""
            card = SINGLE_LINK_ITEM.sub(remove_stale_item, card)
        card = LINK.sub(fix_link, card)
        if len({path.casefold() for path in paths}) > 1:
            failures.append(f"Mixed subject paths in one materials card: {sorted(paths)}")
        subjects.update(paths)
        tag = re.search(r'data-materials-subject="([^"]+)"', card)
        subject = unescape(tag.group(1)) if tag else next(iter(paths), None)
        if subject:
            missing = sorted(
                (name for name in files
                 if name.split("/", 1)[0].casefold() == subject.casefold()
                 and name not in seen),
                key=str.casefold,
            )
            if missing:
                card = add_links(card, missing, subject)
                seen.update(missing)
        return card

    result = CARD.sub(update_card, source)
    remaining = sorted(
        (name for name in files if name not in seen), key=str.casefold
    )
    by_subject: dict[str, list[str]] = defaultdict(list)
    for name in remaining:
        by_subject[name.split("/", 1)[0]].append(name)
    if by_subject:
        new_cards = []
        for subject, names in sorted(by_subject.items(), key=lambda item: item[0].casefold()):
            title = escape(subject.replace("-", " ").replace("_", " ").capitalize())
            blank = (f'<section class="materials-group" '
                     f'data-materials-subject="{escape(subject, quote=True)}">\n'
                     f'<h4>{title}</h4>\n</section>')
            new_cards.append(add_links(blank, names, subject))
        # Locate the grid's matching closing div even with a surrounding main.
        grid = re.search(
            r'<div\b[^>]*class="[^"]*\bmaterials-grid\b[^"]*"[^>]*>', result
        )
        close = None
        if grid:
            depth = 1
            for tag in re.finditer(r'</?div\b[^>]*>', result[grid.end():], re.I):
                depth += -1 if tag.group().startswith("</") else 1
                if depth == 0:
                    close = grid.end() + tag.start()
                    break
        if close is None:
            failures.append("Cannot locate end of materials grid")
        else:
            result = result[:close] + "\n".join(new_cards) + "\n" + result[close:]
    if not CARD.search(source):
        failures.append("No materials cards found")
    return result, failures


def add_links(card: str, names: list[str], subject: str) -> str:
    grouped: dict[str, list[str]] = defaultdict(list)
    for name in names:
        remainder = Path(*Path(name).parts[1:])
        group = remainder.parent.as_posix()
        grouped[group].append(name)
    blocks = ["<!-- AUTO MATERIALS BEGIN -->"]
    for group, entries in sorted(grouped.items(), key=lambda item: item[0].casefold()):
        title = "Nowe materiały" if group == "." else group.replace("/", " / ").replace("-", " ").capitalize()
        blocks.extend([
            '<div class="materials-subgroup">',
            f"<h5>{escape(title)}</h5>",
            '<ul class="materials-list">',
        ])
        for name in entries:
            href = escape(href_for(name), quote=True)
            label = escape(label_for(name))
            download = "" if Path(name).suffix.casefold() == ".html" else " download"
            blocks.append(
                f'<li><a href="{href}"{download} '
                f'title="{escape(Path(name).name, quote=True)}">{label}</a></li>'
            )
        blocks.extend(["</ul>", "</div>"])
    blocks.append("<!-- AUTO MATERIALS END -->")
    # Canonicalize whitespace before the generated block for repeatable builds.
    position = card.rfind("</section>")
    card = card[:position].rstrip() + card[position:]
    return card.replace("</section>", "\n" + "\n".join(blocks) + "\n</section>", 1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--write", action="store_true")
    action.add_argument("--check", action="store_true")
    parser.add_argument("--repair-missing", action="store_true",
                        help="Omit missing standalone links from temporary generated index")
    args = parser.parse_args()
    if args.repair_missing and not args.write:
        parser.error("--repair-missing is supported only with --write")
    source = INDEX.read_text(encoding="utf-8")
    warnings: list[str] = []
    output, failures = render(source, INDEX.parent,
                              repair_missing=args.repair_missing, warnings=warnings)
    for warning in warnings:
        print("[WARN] " + warning)
        safe = warning.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print(f"::warning::{safe}")
    summary = os.getenv("GITHUB_STEP_SUMMARY")
    if summary and warnings:
        with open(summary, "a", encoding="utf-8") as report:
            report.write(f"\n### Repaired {len(warnings)} missing material link(s)\n")
            for warning in warnings:
                report.write(f"- {warning}\n")
    for failure in failures:
        print("[FAIL] " + failure)
    if failures:
        print(f"[DONE] MATERIALS_INDEX_FAIL;issues={len(failures)}")
        return 1
    if args.check and output != source:
        print("[FAIL] MATERIALS_INDEX_STALE (run --write)")
        return 1
    if args.write and output != source:
        INDEX.write_text(output, encoding="utf-8")
    print(f"[DONE] MATERIALS_INDEX_PASS;files={len(inventory(INDEX.parent))};updated={output != source}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
