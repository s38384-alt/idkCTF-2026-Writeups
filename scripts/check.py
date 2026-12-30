#!/usr/bin/env python3
"""Validate the repo before deploying. Run: python scripts/check.py

Errors (exit 1) — things that would publish broken/wrong pages:
  * duplicate slugs, unknown category referenced is only a warning,
    but a missing theme file is an error
  * solved challenge without a (non-placeholder) flag
  * published writeup with no writeup.md, or still containing the
    template placeholders <Challenge Title> / <flag{...}>
  * local images referenced from writeup.md that do not exist

Warnings — worth a look, not blocking:
  * category not registered in challenges.json categories[]
  * published writeup with no solver at solve/<slug>/solve.py
    (fine for pure-OSINT / manual challenges; noise otherwise)
  * points that are not a plain integer (stats strip will skip them)

The point of this script: metadata drives the whole site (stats,
search, pager, sitemap), so errors are cheapest to catch here,
before build/deploy, while the event is still fresh in memory.
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    errors, warnings = [], []

    data_path = os.path.join(ROOT, "data", "challenges.json")
    try:
        data = json.load(open(data_path, encoding="utf-8"))
    except Exception as e:  # noqa: BLE001 - top-level validator
        print(f"error: cannot parse {data_path}: {e}")
        return 1

    event = data.get("event", {})
    theme = str(event.get("theme", "signal-red") or "signal-red")
    if not os.path.isfile(os.path.join(ROOT, "assets", "themes", theme + ".css")):
        errors.append(f"event.theme {theme!r}: no assets/themes/{theme}.css")

    cat_slugs = {c.get("slug") for c in data.get("categories", [])}
    seen = set()
    for c in data.get("challenges", []):
        slug = c.get("slug", "?")
        if slug in seen:
            errors.append(f"{slug}: duplicate slug in challenges.json")
        seen.add(slug)
        if c.get("category") and c["category"] not in cat_slugs:
            warnings.append(f"{slug}: category {c['category']!r} not in categories[] "
                            "(register it in categories[])")
        pts = c.get("points")
        if pts not in (None, "") and not str(pts).isdigit():
            warnings.append(f"{slug}: points {pts!r} is not a plain integer")

        if c.get("solved"):
            flag = str(c.get("flag") or "")
            if not flag or "<" in flag or "{...}" in flag or flag == "...":  # "..." alone in a real flag body is fine (e.g. dot runs)
                errors.append(f"{slug}: marked solved but flag is missing/placeholder")

        if c.get("writeup"):
            src = os.path.join(ROOT, "writeups", slug, "writeup.md")
            if not os.path.isfile(src):
                errors.append(f"{slug}: writeup=true but {src} is missing")
            else:
                text = open(src, encoding="utf-8").read()
                for token in ("<Challenge Title>", "<flag{...}>"):
                    if token in text:
                        errors.append(f"{slug}: writeup.md still contains placeholder {token!r}")
                for m in re.finditer(r"!\[[^\]]*\]\(([^)]+)\)", text):
                    ref = m.group(1).strip()
                    if ref.startswith(("http://", "https://", "data:")):
                        continue
                    if not os.path.isfile(os.path.join(ROOT, "writeups", slug, ref)):
                        errors.append(f"{slug}: referenced image {ref!r} does not exist")
            if not os.path.isfile(os.path.join(ROOT, "solve", slug, "solve.py")):
                warnings.append(f"{slug}: no solver at solve/{slug}/solve.py "
                                "(ok for manual/OSINT challenges)")

    for w in warnings:
        print(f"warn : {w}")
    for e in errors:
        print(f"error: {e}")
    print(f"check: {len(seen)} challenge(s), {len(warnings)} warning(s), {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
