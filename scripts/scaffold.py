#!/usr/bin/env python3
"""Scaffold a new challenge: folders, template copies, challenges.json entry.

Discovery, not hardcoding: writeup styles are whatever lives in
writeups/_template/<style>/writeup.md and themes are whatever
assets/themes/*.css files exist. Adding a style or theme is dropping
a folder/file in place — no code edits.

Usage (from repo root):
    python scripts/scaffold.py "My Challenge" --category crypto --points 300
    python scripts/scaffold.py "Warmup" --style short --tags rsa,warmup
    python scripts/scaffold.py "Hard One" --style report --theme paper-light
    python scripts/scaffold.py --list        # show available styles/themes
"""
import argparse
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def discover_styles():
    base = os.path.join(ROOT, "writeups", "_template")
    if not os.path.isdir(base):
        return []
    return sorted(
        d for d in os.listdir(base)
        if os.path.isfile(os.path.join(base, d, "writeup.md"))
    )


def discover_themes():
    base = os.path.join(ROOT, "assets", "themes")
    if not os.path.isdir(base):
        return []
    return sorted(f[:-4] for f in os.listdir(base) if f.endswith(".css"))


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "challenge"


def main() -> None:
    styles = discover_styles()
    themes = discover_themes()
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("title", nargs="?")
    ap.add_argument("--category", default="misc",
                    help="display name or slug; added to categories if new")
    ap.add_argument("--points", type=int, default=0)
    ap.add_argument("--author", default="")
    ap.add_argument("--solves", type=int, default=None)
    ap.add_argument("--difficulty", default="",
                    help="free-form, e.g. easy/medium/hard or 1-5")
    ap.add_argument("--tags", default="",
                    help="comma-separated technique tags, e.g. rsa,prng")
    ap.add_argument("--style", default="dossier" if "dossier" in styles else (styles[0] if styles else None),
                    help=f"writeup format (available: {', '.join(styles) or 'none found'})")
    ap.add_argument("--theme", default=None,
                    help=f"site theme; sets event.theme (available: {', '.join(themes) or 'none found'})")
    ap.add_argument("--list", action="store_true",
                    help="list available styles and themes, then exit")
    args = ap.parse_args()

    if args.list:
        print("styles :", ", ".join(styles) or "(none in writeups/_template/)")
        print("themes :", ", ".join(themes) or "(none in assets/themes/)")
        return
    if not args.title:
        ap.exit(2, "error: title is required (or use --list)\n")
    if args.style not in styles:
        ap.exit(2, f"error: unknown style {args.style!r}; available: {', '.join(styles)}\n")
    if args.theme is not None and args.theme not in themes:
        ap.exit(2, f"error: unknown theme {args.theme!r}; available: {', '.join(themes)}\n")

    slug = slugify(args.title)
    wdir = os.path.join(ROOT, "writeups", slug)
    sdir = os.path.join(ROOT, "solve", slug)
    if os.path.exists(wdir):
        sys.exit(f"refusing to overwrite existing {wdir}")

    os.makedirs(os.path.join(wdir, "assets"))
    os.makedirs(sdir)
    tpl = os.path.join(ROOT, "writeups", "_template")
    text = open(os.path.join(tpl, args.style, "writeup.md"), encoding="utf-8").read()
    text = text.replace("<Challenge Title>", args.title)
    text = text.replace("<slug>", slug)
    open(os.path.join(wdir, "writeup.md"), "w", encoding="utf-8").write(text)
    notes_tpl = os.path.join(tpl, "notes.md")
    if os.path.exists(notes_tpl):
        notes = open(notes_tpl, encoding="utf-8").read()
        notes = notes.replace("<Challenge Title>", args.title)
        open(os.path.join(wdir, "notes.md"), "w", encoding="utf-8").write(notes)
    tpl_solve = os.path.join(ROOT, "solve", "_template", "solve.py")
    if os.path.exists(tpl_solve):
        shutil.copyfile(tpl_solve, os.path.join(sdir, "solve.py"))
    open(os.path.join(wdir, "assets", ".gitkeep"), "w").close()

    data_path = os.path.join(ROOT, "data", "challenges.json")
    data = json.load(open(data_path, encoding="utf-8"))
    if any(c.get("slug") == slug for c in data["challenges"]):
        sys.exit(f"slug {slug!r} already in challenges.json")

    # Categories are per-event and unbounded (AI/ML, hardware, warmup,
    # ...): accept any --category and register it if it is new.
    cat_slug = slugify(args.category)
    cats = data.setdefault("categories", [])
    if not any(c.get("slug") == cat_slug for c in cats):
        cats.append({"slug": cat_slug, "name": args.category.strip() or cat_slug})
        print(f"category {cat_slug!r} added to data/challenges.json")

    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    data["challenges"].append({
        "slug": slug,
        "title": args.title,
        "category": cat_slug,
        "points": args.points,
        "author": args.author,
        "solves": args.solves,
        "difficulty": args.difficulty,
        "tags": tags,
        "style": args.style,
        "solved": False,
        "solved_at": None,
        "writeup": False,
        "flag": "",
    })
    if args.theme:
        data.setdefault("event", {})["theme"] = args.theme
    json.dump(data, open(data_path, "w", encoding="utf-8"), indent=2)
    print(f"created writeups/{slug}/ (style={args.style}) and solve/{slug}/")
    if args.theme:
        print(f"site theme set to {args.theme} in data/challenges.json")
    print("next: fill writeups/%s/notes.md live, then promote to writeup.md" % slug)


if __name__ == "__main__":
    main()
