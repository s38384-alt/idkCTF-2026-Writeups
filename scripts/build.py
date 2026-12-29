#!/usr/bin/env python3
"""Build the static write-ups site into _site/ (clean rebuild each run).

Reads data/challenges.json and writeups/<slug>/writeup.md.
Requires only the `markdown` package (see requirements.txt).

Four independent axes — change any one without touching the others:

  event    data/challenges.json -> "event": name, tagline, handle,
           flag_format, url (optional, for sitemap), theme,
           index_layout ("board" tables | "cards" grid)
  theme    assets/themes/<theme>.css, selected by event.theme and
           loaded after assets/base.css. The built-in `signal-red`
           theme is an original reimplementation in the style of the
           idkCTF event website (near-black, red signal, mono labels);
           that visual language belongs to the idkCTF organizers and
           no CSS/logo/artwork was copied from their site. Other
           built-ins (deep-navy, paper-light) are generic looks.
           Add a theme by dropping a token file in assets/themes/.
  style    per-challenge "style" in challenges.json, template in
           writeups/_template/<style>/:
             dossier  investigative long-form
             steps    chronological steps + Steps box + pills + pager
             report   artifact/evidence report + pills + contents
             short    brief recon -> script -> flag
           Fenced ```flag blocks become a blurred spoiler with
           reveal/copy; ```kali blocks get labelled prompts.
  category per-challenge "category"; board groups follow the order
           in challenges.json "categories". Unknown categories are
           registered when a challenge is added, so new events with new
           category schemes need no builder changes.

Index extras are derived from the data, never hand-maintained:
stats strip, category filter chips, live search ("/" or Ctrl/Cmd-K),
prev/next pager in challenges.json (solving) order, plus 404.html,
robots.txt and (when event.url is set) sitemap.xml.

Run from the repo root:  python scripts/build.py
Then validate:           python scripts/check.py
"""
import html
import json
import os
import re
import shutil
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_site")

try:
    import markdown
except ImportError:
    raise SystemExit("missing dependency: pip install markdown (see requirements.txt)")


def esc(v) -> str:
    return html.escape(str(v))


def render_md(text: str):
    """Render markdown; return (html, toc_html)."""
    md = markdown.Markdown(extensions=["extra", "sane_lists", "tables", "toc"],
                           extension_configs={"toc": {"toc_depth": "2-3"}})
    body = md.convert(text)
    return body, md.toc


def enhance_html(body: str) -> str:
    """Add code labels, kali prompt highlighting, and flag spoilers.

    Operates on the plain <pre><code class="language-X"> output of
    python-markdown, so the patterns are stable and dependency-free.
    """

    def on_code(m):
        lang = m.group(1).lower()
        inner = m.group(2)
        if lang == "flag":
            return (
                '<div class="spoiler">'
                '<button class="spoiler-btn" type="button" aria-expanded="false">Reveal flag</button>'
                '<button class="copy-btn" type="button">Copy</button>'
                f"<pre><code>{inner}</code></pre></div>"
            )
        label = f'<div class="code-label">{html.escape(lang)}</div>'
        if lang == "kali":
            lines = inner.split("\n")
            for i, line in enumerate(lines[:2]):
                stripped = line.strip()
                if stripped.startswith("┌") or stripped.startswith("└"):
                    lines[i] = f'<span class="prompt-line">{line}</span>'
            inner = "\n".join(lines)
            return f'<div class="codeblock term">{label}<pre><code class="language-kali">{inner}</code></pre></div>'
        return f'<div class="codeblock">{label}<pre><code class="language-{html.escape(lang)}">{inner}</code></pre></div>'

    body = re.sub(r'<pre><code class="language-([\w-]+)">(.*?)</code></pre>',
                  on_code, body, flags=re.S)
    return body


def page(title: str, body: str, prefix: str = "", theme: str = "signal-red",
         description: str = "") -> str:
    desc = (f'<meta name="description" content="{html.escape(description, quote=True)}">\n'
            if description else "")
    return (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">\n"
        f"<title>{html.escape(title)}</title>"
        f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
        f"{desc}"
        f"<link rel=\"stylesheet\" href=\"{prefix}assets/base.css\">\n"
        f"<link rel=\"stylesheet\" href=\"{prefix}assets/themes/{html.escape(theme)}.css\">\n"
        f"<script src=\"{prefix}assets/site.js\" defer></script>\n"
        "</head><body>\n"
        f"{body}\n</body></html>\n"
    )


def search_text(c, cats) -> str:
    parts = [c.get("slug", ""), c.get("title", ""),
             cats.get(c.get("category", ""), c.get("category", "")),
             c.get("difficulty", "") or ""]
    parts += [str(t) for t in (c.get("tags") or [])]
    return esc(" ".join(str(p) for p in parts).lower())


def meta_line(c) -> str:
    bits = []
    if c.get("points"):
        bits.append(f"{esc(c['points'])} pts")
    if c.get("solves") not in (None, ""):
        bits.append(f"{esc(c['solves'])} solves")
    if c.get("difficulty"):
        bits.append(esc(c["difficulty"]))
    return " · ".join(bits)


def pills_for(c, cats, toc_heading=None, toc_html="") -> str:
    pills = [f'<span class="pill cat">{esc(cats.get(c.get("category", ""), c.get("category", "")))}</span>']
    if c.get("solves") not in (None, ""):
        pills.append(f'<span class="pill">{esc(c["solves"])} solves</span>')
    if c.get("points"):
        pills.append(f'<span class="pill">{esc(c["points"])} pts</span>')
    if c.get("difficulty"):
        pills.append(f'<span class="pill">{esc(c["difficulty"])}</span>')
    for t in (c.get("tags") or []):
        pills.append(f'<span class="pill">#{esc(t)}</span>')
    extra = '<div class="pills">' + "".join(pills) + "</div>"
    if toc_heading and toc_html:
        extra += f'<nav class="steps-box"><h2>{esc(toc_heading)}</h2>{toc_html}</nav>'
    return extra


def main() -> None:
    data = json.load(open(os.path.join(ROOT, "data", "challenges.json"), encoding="utf-8"))
    event = data.get("event", {})
    theme = str(event.get("theme", "signal-red") or "signal-red")
    theme = re.sub(r"[^a-z0-9-]", "", theme.lower()) or "signal-red"
    if not os.path.exists(os.path.join(ROOT, "assets", "themes", theme + ".css")):
        print(f"warning: theme {theme!r} not found, falling back to signal-red")
        theme = "signal-red"
    layout = str(event.get("index_layout", "board") or "board").lower()
    if layout not in ("board", "cards"):
        print(f"warning: index_layout {layout!r} unknown, using board")
        layout = "board"
    tagline = event.get("tagline") or (
        "Write-ups, solver scripts, and working notes for every "
        "challenge solved — with the dead ends kept in."
    )
    cats = OrderedDict((c["slug"], c["name"]) for c in data.get("categories", []))
    challenges = data.get("challenges", [])
    written = [c for c in challenges if c.get("writeup")]
    solved = [c for c in challenges if c.get("solved")]
    points = sum(int(c.get("points") or 0) for c in solved if str(c.get("points") or 0).isdigit())

    # Clean rebuild: removed/renamed challenges must not linger in _site.
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    by_cat = OrderedDict()
    for c in challenges:
        by_cat.setdefault(c.get("category", ""), []).append(c)

    chips = ['<button class="chip is-on" data-filter="all" type="button">All</button>']
    for slug, name in cats.items():
        if slug in by_cat:
            chips.append(
                f'<button class="chip" data-filter="{esc(slug)}" type="button">{esc(name)}</button>'
            )

    sections = []
    for cat_slug, items in by_cat.items():
        if layout == "cards":
            cards = []
            for c in items:
                if c.get("writeup"):
                    link = f'<a href="writeups/{esc(c["slug"])}/">{esc(c["title"])}</a>'
                else:
                    link = esc(c["title"])
                tag_html = "".join(
                    f'<span class="tag">#{esc(t)}</span>' for t in (c.get("tags") or [])
                )
                cards.append(
                    f'<article class="ch-row card" data-cat="{esc(cat_slug)}" '
                    f'data-search="{search_text(c, cats)}">'
                    f"<h3>{link}</h3>"
                    f'<p class="card-meta">{meta_line(c)}</p>'
                    + (f'<div class="card-tags">{tag_html}</div>' if tag_html else "")
                    + "</article>"
                )
            sections.append(
                f'<section class="board" data-cat="{esc(cat_slug)}">'
                f"<h2>{esc(cats.get(cat_slug, cat_slug))}</h2>"
                '<div class="cards">' + "".join(cards) + "</div></section>"
            )
        else:
            rows = []
            for c in items:
                if c.get("writeup"):
                    link = f'<a href="writeups/{esc(c["slug"])}/">{esc(c["title"])}</a>'
                else:
                    link = esc(c["title"])
                rows.append(
                    f'<tr class="ch-row" data-cat="{esc(cat_slug)}" data-search="{search_text(c, cats)}">'
                    f"<td>{link}</td>"
                    f'<td class="pts">{meta_line(c)}</td>'
                    f'<td class="done">{"✓" if c.get("solved") else ""}</td>'
                    "</tr>"
                )
            sections.append(
                f'<section class="board" data-cat="{esc(cat_slug)}">'
                f"<h2>{esc(cats.get(cat_slug, cat_slug))}</h2>"
                '<table class="board-table">'
                + "".join(rows)
                + "</table></section>"
            )

    handle_line = ""
    if event.get("handle"):
        handle_line = f' by {esc(event["handle"])}'
    index_body = (
        '<header class="site-head"><div class="wrap">'
        f'<p class="eyebrow">{esc(event.get("name", "CTF Write-ups"))}{handle_line}</p>'
        f"<h1>{esc(event.get('name', 'CTF Write-ups'))}</h1>"
        f'<p class="sub">{esc(tagline)}</p>'
        "</div></header>"
        '<main><div class="wrap">'
        '<div class="stats">'
        f'<div class="stat"><span class="stat-num">{len(solved)}</span>'
        '<span class="stat-label">challenges solved</span></div>'
        f'<div class="stat"><span class="stat-num">{points}</span>'
        '<span class="stat-label">points</span></div>'
        f'<div class="stat"><span class="stat-num">{len(written)}</span>'
        '<span class="stat-label">writeups published</span></div>'
        "</div>"
        '<div class="tools">'
        + "".join(chips)
        + '<input class="search" id="wp-search" type="search" '
          'placeholder="Search challenges…  ( / )" aria-label="Search challenges">'
        + '<span class="count" id="wp-count"></span>'
        + '<p class="empty" id="wp-empty">Nothing matches — clear the search or pick another category.</p>'
        + "</div>"
        + "".join(sections)
        + "</div></main>"
    )
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(
        page(event.get("name", "CTF Write-ups"), index_body, prefix="",
             theme=theme, description=tagline)
    )

    # Themed 404.
    not_found = (
        '<main><div class="wrap"><article class="panel">'
        "<h1>404 — not found</h1>"
        '<p>That page does not exist (yet). '
        '<a href="index.html">Back to the index</a>.</p>'
        "</article></div></main>"
    )
    open(os.path.join(OUT, "404.html"), "w", encoding="utf-8").write(
        page("404 — not found", not_found, prefix="", theme=theme)
    )

    # Shared assets (base css, themes, js).
    assets_src = os.path.join(ROOT, "assets")
    if os.path.isdir(assets_src):
        shutil.copytree(assets_src, os.path.join(OUT, "assets"), dirs_exist_ok=True)

    # Writeup pages (challenges.json order = solving order = pager order).
    built_slugs = []
    for idx, c in enumerate(written):
        slug = c["slug"]
        src = os.path.join(ROOT, "writeups", slug, "writeup.md")
        if not os.path.exists(src):
            print(f"warning: {src} missing, skipping")
            continue
        body_html, toc_html = render_md(open(src, encoding="utf-8").read())
        body_html = enhance_html(body_html)
        style = c.get("style", "dossier")

        extra = ""
        if style == "steps":
            extra = pills_for(c, cats, toc_heading="Steps", toc_html=toc_html)
        elif style == "report":
            extra = pills_for(c, cats, toc_heading="Contents", toc_html=toc_html)

        prev_link = ""
        next_link = ""
        if idx > 0:
            p = written[idx - 1]
            prev_link = f'<a href="../{esc(p["slug"])}/">← {esc(p["title"])}</a>'
        if idx < len(written) - 1:
            n = written[idx + 1]
            next_link = f'<a href="../{esc(n["slug"])}/">{esc(n["title"])} →</a>'
        pager = (
            f'<nav class="pager"><span>{prev_link}</span><span>{next_link}</span></nav>'
            if (prev_link or next_link) else ""
        )

        body = (
            '<main><div class="wrap">'
            '<p class="backlink"><a href="../../index.html">← all writeups</a></p>'
            f'<article class="panel">{extra}{body_html}{pager}</article>'
            "</div></main>"
        )
        dest_dir = os.path.join(OUT, "writeups", slug)
        os.makedirs(dest_dir, exist_ok=True)
        desc = f"{c['title']} — {cats.get(c.get('category',''), c.get('category',''))} writeup"
        if c.get("points"):
            desc += f" ({c['points']} pts)"
        open(os.path.join(dest_dir, "index.html"), "w", encoding="utf-8").write(
            page(c["title"], body, prefix="../../", theme=theme, description=desc)
        )
        built_slugs.append(slug)
        assets = os.path.join(ROOT, "writeups", slug, "assets")
        if os.path.isdir(assets):
            shutil.copytree(assets, os.path.join(dest_dir, "assets"), dirs_exist_ok=True)

    # robots.txt + sitemap.xml (sitemap only with an absolute event.url).
    base_url = str(event.get("url") or "").rstrip("/")
    robots = "User-agent: *\nAllow: /\n"
    if base_url:
        robots += f"\nSitemap: {base_url}/sitemap.xml\n"
        urls = [base_url + "/"] + [f"{base_url}/writeups/{s}/" for s in built_slugs]
        sm = ('<?xml version="1.0" encoding="UTF-8"?>\n'
              '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
              + "".join(f"  <url><loc>{html.escape(u)}</loc></url>\n" for u in urls)
              + "</urlset>\n")
        open(os.path.join(OUT, "sitemap.xml"), "w", encoding="utf-8").write(sm)
    open(os.path.join(OUT, "robots.txt"), "w", encoding="utf-8").write(robots)

    print(f"built {len(built_slugs)} writeup(s) into {OUT} (theme={theme}, layout={layout})")


if __name__ == "__main__":
    main()
