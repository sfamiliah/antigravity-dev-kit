#!/usr/bin/env python3
"""Deterministic offline pre-launch HTML/SEO/placeholder audit (stdlib only)."""

import pathlib
import re
import sys
from html.parser import HTMLParser

GENERIC_TITLES = {
    "vite app",
    "home",
    "document",
    "react app",
    "create next app",
    "untitled",
}
PLACEHOLDERS = re.compile(
    r"\b(?:lorem\s+ipsum|example\.com|555-01\d{2}|TODO:|FIXME:)\b",
    re.IGNORECASE,
)


class HtmlAudit(HTMLParser):
    """Parse HTML file for basic SEO, accessibility, and dead-link checks."""

    def __init__(self) -> None:
        super().__init__()
        self.in_title = False
        self.title = ""
        self.has_meta_desc = False
        self.has_og = False
        self.has_favicon = False
        self.imgs_missing_alt = 0
        self.dead_links = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = dict(attrs)
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            content = (attr_map.get("content") or "").strip()
            if (attr_map.get("name") or "").lower() == "description" and content:
                self.has_meta_desc = True
            if (attr_map.get("property") or "").lower().startswith("og:") and content:
                self.has_og = True
        elif tag == "link" and "icon" in (attr_map.get("rel") or "").lower():
            self.has_favicon = True
        elif tag == "img" and "alt" not in attr_map:
            self.imgs_missing_alt += 1
        elif tag == "a" and (attr_map.get("href") or "").strip() in ("", "#"):
            self.dead_links += 1

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title += data


def audit_dir(root: pathlib.Path) -> list[str]:
    """Audit all static HTML files under root."""
    issues: list[str] = []
    htmls = sorted(root.rglob("*.html"))
    if not htmls:
        return ["INFO: No se encontraron .html estáticos (auditar contra servidor en vivo)."]
    if not (root / "sitemap.xml").is_file():
        issues.append("SEO: Falta sitemap.xml en la raíz de build/public.")
    for html_file in htmls:
        txt = html_file.read_text(encoding="utf-8", errors="replace")
        parser = HtmlAudit()
        parser.feed(txt)
        title = parser.title.strip()
        if not title or title.lower() in GENERIC_TITLES:
            issues.append(f"SEO ({html_file.name}): <title> ausente o genérico ({title!r}).")
        if not parser.has_meta_desc:
            issues.append(f"SEO ({html_file.name}): Falta meta description.")
        if not parser.has_og:
            issues.append(f"SEO ({html_file.name}): Faltan metadatos Open Graph (og:*).")
        if not parser.has_favicon:
            issues.append(f"SEO ({html_file.name}): Falta <link rel=icon>.")
        if parser.imgs_missing_alt:
            issues.append(f"A11Y/SEO ({html_file.name}): {parser.imgs_missing_alt} <img> sin atributo alt.")
        if parser.dead_links:
            issues.append(f"QA ({html_file.name}): {parser.dead_links} enlace(s) vacíos o href=#.")
        if PLACEHOLDERS.search(txt):
            issues.append(f"CONTENIDO ({html_file.name}): Placeholder detectado (lorem ipsum / example.com / TODO).")
    return issues


def main() -> None:
    target = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    findings = audit_dir(target)
    for line in findings:
        print(line)
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
