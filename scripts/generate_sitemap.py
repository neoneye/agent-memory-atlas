#!/usr/bin/env python3
"""Write docs/sitemap.xml from the rendered site.

Every page in docs/ is listed except the ones not meant to be found by search:
pages carrying <meta name="robots" content="noindex"> (the redirect stubs a
renamed project leaves behind) and the /map/ prototype, which is published for
feedback and reachable only by its address.

docs/ is a committed build that CI compares against a fresh one, so the output
must not depend on when or where the build ran. A system report's <lastmod> is
its `analyzed_at`, the date the report was last read against its source; other
pages carry no <lastmod>, because nothing in their source records a date, and a
guessed one teaches search engines to ignore the field.

Robots.txt is served from the domain root, so the Sitemap: line pointing here
lives in the neoneye.github.io repository, not in this one.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

BASE_URL = "https://neoneye.github.io/agent-memory-atlas/"
EXCLUDED_DIRS = {"map"}
NOINDEX = re.compile(r'<meta\s+name="robots"\s+content="[^"]*noindex', re.IGNORECASE)
ANALYZED_AT = re.compile(r'^analyzed_at:\s*"?(\d{4}-\d{2}-\d{2})"?\s*$', re.MULTILINE)


def analyzed_at(report: Path) -> str | None:
    if not report.is_file():
        return None
    match = ANALYZED_AT.search(report.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def main() -> int:
    project_dir = Path(__file__).resolve().parent.parent
    site_dir = project_dir / "docs"
    systems_dir = project_dir / "content" / "systems"

    entries: list[tuple[str, str | None]] = []
    for page in site_dir.rglob("index.html"):
        relative = page.parent.relative_to(site_dir)
        if relative.parts and relative.parts[0] in EXCLUDED_DIRS:
            continue
        if NOINDEX.search(page.read_text(encoding="utf-8")):
            continue
        path = "" if relative == Path(".") else relative.as_posix() + "/"
        lastmod = None
        if len(relative.parts) == 2 and relative.parts[0] == "systems":
            lastmod = analyzed_at(systems_dir / f"{relative.parts[1]}.md")
            if lastmod is None:
                print(f"generate_sitemap: no analyzed_at for systems/{relative.parts[1]}", file=sys.stderr)
                return 1
        entries.append((path, lastmod))

    entries.sort(key=lambda entry: entry[0])
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ]
    for path, lastmod in entries:
        lines.append("  <url>")
        lines.append(f"    <loc>{escape(BASE_URL + path)}</loc>")
        if lastmod:
            lines.append(f"    <lastmod>{lastmod}</lastmod>")
        lines.append("  </url>")
    lines.append("</urlset>")
    (site_dir / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote sitemap.xml with {len(entries)} URLs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
