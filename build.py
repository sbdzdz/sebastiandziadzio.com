#!/usr/bin/env python3
"""Build sebastiandziadzio.com.

Static pages live in src/ as HTML fragments; posts live in posts/ as Markdown
and are converted by pandoc (LaTeX -> MathML at build time, so no JS ships).
Everything is wrapped in templates/layout.html. Output goes to dist/.

Usage:  python3 build.py        then:  python3 -m http.server -d dist
"""

from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
from datetime import date, datetime, timezone
from itertools import groupby
from pathlib import Path

ROOT = Path(__file__).parent
SRC, POSTS, STATIC, DIST = ROOT / "src", ROOT / "posts", ROOT / "static", ROOT / "dist"
LAYOUT = (ROOT / "templates" / "layout.html").read_text()

SITE_URL = "https://sebastiandziadzio.com"
SITE_TITLE = "Sebastian Dziadzio"
SITE_DESC = "Sebastian Dziadzio is a PhD student at the University of Tübingen working on continual learning and evaluation at scale."

# label -> href. Order is the nav order.
NAV = [
    ("talks", "/talks/"),
    ("papers", "/papers/"),
    ("blog", "/blog/"),
    ("cv", "/cv/cv.pdf"),
]


# ---------------------------------------------------------------- helpers


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split leading `---` delimited `key: value` block from the body."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta = {}
    for line in text[3:end].strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[end + 4 :].lstrip("\n")


def nav_html(current: str) -> str:
    out = []
    for label, href in NAV:
        aria = ' aria-current="page"' if href == current else ""
        out.append(f'          <a href="{href}"{aria}>{label}</a>')
    return "\n".join(out)


def render(
    content: str,
    *,
    title: str,
    url: str,
    description: str = SITE_DESC,
    og_type: str = "website",
    nav_current: str = "",
) -> str:
    title_tag = SITE_TITLE if url == "/" else f"{title} · {SITE_TITLE}"
    subs = {
        "title_tag": html.escape(title_tag),
        "og_title": html.escape(title if url != "/" else SITE_TITLE),
        "description": html.escape(description),
        "canonical": SITE_URL + url,
        "og_type": og_type,
        # the wordmark is the home link, marked like any other current nav entry
        "home_current": ' aria-current="page"' if (nav_current or url) == "/" else "",
        "nav": nav_html(nav_current or url),
        "content": content,
        "year": str(datetime.now(timezone.utc).year),
    }
    page = LAYOUT
    for key, value in subs.items():
        page = page.replace("{{" + key + "}}", value)
    if leftover := re.findall(r"\{\{(\w+)\}\}", page):
        sys.exit(f"error: unreplaced template slots: {sorted(set(leftover))}")
    return page


def write(url: str, page: str) -> None:
    """URL '/papers/' -> dist/papers/index.html;  '/404.html' -> dist/404.html"""
    rel = url.lstrip("/")
    path = DIST / (rel if rel.endswith(".html") else rel + "index.html")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page)


def pandoc(md: Path) -> str:
    """Markdown -> HTML fragment. --mathml renders LaTeX at build time."""
    return subprocess.run(
        ["pandoc", str(md), "--from", "markdown", "--to", "html5", "--mathml"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout


def fmt_date(d: date) -> str:
    return f"{d.day} {d:%B %Y}"


# ---------------------------------------------------------------- build steps


def build_static_pages() -> None:
    for frag in sorted(SRC.glob("*.html")):
        meta, body = parse_frontmatter(frag.read_text())
        url = meta.get("url") or f"/{frag.stem}/"
        write(
            url,
            render(
                body,
                title=meta.get("title", frag.stem),
                url=url,
                description=meta.get("description", SITE_DESC),
                nav_current=meta.get("nav", url),
            ),
        )
        print(f"  page  {url}")


def build_posts() -> list[dict]:
    posts = []
    for md in sorted(POSTS.glob("*.md"), reverse=True):
        meta, _ = parse_frontmatter(md.read_text())
        missing = {"title", "date"} - meta.keys()
        if missing:
            sys.exit(f"error: {md.name} is missing frontmatter: {sorted(missing)}")
        slug = meta.get("slug") or re.sub(r"^\d{4}-\d{2}-\d{2}-", "", md.stem)
        try:
            d = datetime.strptime(meta["date"], "%Y-%m-%d").date()
        except ValueError:
            sys.exit(
                f"error: {md.name} has a bad date {meta['date']!r}; expected YYYY-MM-DD"
            )
        url = f"/blog/{slug}/"
        summary = meta.get("summary", "")

        header = (
            f'<div class="post-header">\n<h1>{html.escape(meta["title"])}</h1>\n'
            f'<p class="post-meta"><time datetime="{d}">{fmt_date(d)}</time></p>\n</div>'
        )
        write(
            url,
            render(
                header + '\n<div class="post-content">\n' + pandoc(md) + "</div>",
                title=meta["title"],
                url=url,
                description=summary or SITE_DESC,
                og_type="article",
                nav_current="/blog/",
            ),
        )
        posts.append({
            "title": meta["title"],
            "date": d,
            "url": url,
            "summary": summary,
        })
        print(f"  post  {url}")
    return posts


def build_blog_index(posts: list[dict]) -> None:
    """Same three-line shape as src/papers.html and src/talks.html: entries
    grouped under a year heading, then title / summary / date."""
    if posts:
        groups = []
        for year, group in groupby(
            sorted(posts, key=lambda p: p["date"], reverse=True),
            key=lambda p: p["date"].year,
        ):
            items = "\n".join(
                f'  <article class="entry">\n'
                f'    <h3 class="entry__title"><a href="{p["url"]}">{html.escape(p["title"])}</a></h3>\n'
                + (
                    f'    <p class="entry__meta">{html.escape(p["summary"])}</p>\n'
                    if p["summary"]
                    else ""
                )
                + f'    <p class="entry__venue"><time datetime="{p["date"]}">{fmt_date(p["date"])}</time></p>\n'
                + "  </article>"
                for p in group
            )
            groups.append(
                f'<h2 class="year">{year}</h2>\n<div class="entries">\n{items}\n</div>'
            )
        body = "<h1>Blog</h1>\n" + "\n\n".join(groups)
    else:
        body = '<h1>Blog</h1>\n<p class="muted">Nothing here yet.</p>'
    write(
        "/blog/",
        render(
            body, title="Blog", url="/blog/", description="Posts by Sebastian Dziadzio."
        ),
    )
    print("  page  /blog/")


def build_feed(posts: list[dict]) -> None:
    now = datetime.now(timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    items = "\n".join(
        f"    <item>\n"
        f"      <title>{html.escape(p['title'])}</title>\n"
        f"      <link>{SITE_URL}{p['url']}</link>\n"
        f'      <guid isPermaLink="true">{SITE_URL}{p["url"]}</guid>\n'
        f"      <pubDate>{p['date'].strftime('%a, %d %b %Y')} 00:00:00 +0000</pubDate>\n"
        + (
            f"      <description>{html.escape(p['summary'])}</description>\n"
            if p["summary"]
            else ""
        )
        + "    </item>"
        for p in posts
    )
    (DIST / "feed.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        f"  <channel>\n    <title>{SITE_TITLE}</title>\n"
        f"    <link>{SITE_URL}/</link>\n"
        f"    <description>{html.escape(SITE_DESC)}</description>\n"
        f"    <language>en-gb</language>\n    <lastBuildDate>{now}</lastBuildDate>\n"
        f'    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml"/>\n'
        f"{items}\n  </channel>\n</rss>\n"
    )
    print("  feed  /feed.xml")


def build_sitemap(posts: list[dict]) -> None:
    urls = ["/", "/papers/", "/talks/", "/blog/"] + [p["url"] for p in posts]
    body = "\n".join(f"  <url><loc>{SITE_URL}{u}</loc></url>" for u in urls)
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n</urlset>\n"
    )
    (DIST / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
    )
    print("  meta  /sitemap.xml, /robots.txt")


def main() -> None:
    if not shutil.which("pandoc"):
        sys.exit("error: pandoc not found. brew install pandoc")
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    shutil.copytree(STATIC, DIST, dirs_exist_ok=True)
    if (cname := ROOT / "CNAME").exists():
        shutil.copy(cname, DIST / "CNAME")
    print("building:")
    build_static_pages()
    posts = build_posts()
    build_blog_index(posts)
    build_feed(posts)
    build_sitemap(posts)
    print(f"\ndone -> {DIST}")


if __name__ == "__main__":
    main()
