#!/usr/bin/env python3
"""Verify every internal link and asset reference in dist/ resolves.

Usage: python3 check_links.py   (run after build.py; exits 1 on any breakage)
"""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

DIST = Path(__file__).parent / "dist"
ATTRS = {"href", "src", "content"}


class Refs(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[tuple[str, str]] = []
        self.ids: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = dict(attrs)
        if i := d.get("id"):
            self.ids.add(i)
        if (n := d.get("name")) and tag == "a":
            self.ids.add(n)
        for key, value in d.items():
            if key in ATTRS and value:
                # only meta[property=og:*|twitter:*] content values are URLs
                if key == "content" and not value.startswith(("http", "/")):
                    continue
                self.refs.append((key, value))


def target_for(url_path: str) -> Path:
    rel = unquote(url_path.lstrip("/"))
    if rel == "" or rel.endswith("/"):
        return DIST / rel / "index.html"
    p = DIST / rel
    return p if p.suffix else DIST / rel / "index.html"


def main() -> None:
    if not DIST.exists():
        sys.exit("error: dist/ not found — run build.py first")

    pages = sorted(DIST.rglob("*.html"))
    ids_by_page: dict[Path, set[str]] = {}
    parsed: dict[Path, list[tuple[str, str]]] = {}

    for page in pages:
        p = Refs()
        p.feed(page.read_text())
        parsed[page] = p.refs
        ids_by_page[page] = p.ids

    problems: list[str] = []
    checked = 0

    for page, refs in parsed.items():
        here = page.relative_to(DIST)
        for _, raw in refs:
            u = urlparse(raw)
            if u.scheme in {"http", "https", "mailto", "tel", "data"}:
                continue
            if not u.path and u.fragment:  # same-page anchor
                checked += 1
                if u.fragment not in ids_by_page[page]:
                    problems.append(f"{here}: missing anchor #{u.fragment}")
                continue
            if not raw.startswith("/"):
                problems.append(
                    f"{here}: relative reference {raw!r} (use absolute paths)"
                )
                continue
            checked += 1
            target = target_for(u.path)
            if not target.exists():
                problems.append(f"{here}: -> {raw}  (no {target.relative_to(DIST)})")
            elif (
                u.fragment
                and target.suffix == ".html"
                and u.fragment not in ids_by_page[target]
            ):
                problems.append(
                    f"{here}: -> {raw}  (page exists, #{u.fragment} does not)"
                )

    # every nav destination should be reachable from the home page
    home = DIST / "index.html"
    home_links = {urlparse(v).path for k, v in parsed.get(home, []) if k == "href"}
    for must in ("/papers/", "/talks/", "/blog/"):
        if must not in home_links:
            problems.append(f"index.html: nav is missing a link to {must}")

    print(f"checked {checked} internal references across {len(pages)} pages")
    if problems:
        print(f"\n{len(problems)} problem(s):", file=sys.stderr)
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        sys.exit(1)
    print("all internal links resolve")


if __name__ == "__main__":
    main()
