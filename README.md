# idkCTF 2026 — Write-ups

Write-ups by **s38384-alt** for challenges from
[idkCTF 2026](https://ctf.idktheflag.sh/challenges) — the path that
actually worked for each challenge, in order, with the real
commands, the checkpoints that mattered, and the dead ends kept in.

**Read them online:** _site link coming after the first Pages deploy_

Categories at this event: Crypto · Rev · Web · Pwn · Forensics ·
OSINT · Programming · Misc.

## Challenges

| # | Challenge | Category | Points | Author | Flag | Write-up |
|---|---|---|---|---|---|---|
| 1 | entropy | Forensics | 500 | Zemi | `idk{...}` | in progress — working notes in [`writeups/entropy/notes.md`](writeups/entropy/notes.md) |

_Status: 1 solved so far, first write-up in preparation._

## What's in here

- [`writeups/<challenge>/`](writeups/) — the final write-up
  (`writeup.md`) and the live working notes (`notes.md`) behind it,
  plus figures under `assets/`
- [`solve/<challenge>/`](solve/) — solver script per challenge,
  where one exists (input in, flag out, rerunnable)
- [`data/challenges.json`](data/challenges.json) — the event data
  (points, solves, flags, categories) the website index is built from

## Website

The rendered site is generated from the Markdown write-ups above
with a small Python builder — no framework, only
[`scripts/build.py`](scripts/build.py) and the `markdown` package:

```bash
pip install -r requirements.txt
python scripts/check.py && python scripts/build.py   # -> _site/
python -m http.server 8000 --directory _site          # preview
```

The `signal-red` theme is an original reimplementation in the style
of the **idkCTF event website** (near-black ground, single red
signal, monospace labels). That visual language belongs to the
idkCTF organizers; no CSS, logo, or artwork was copied from their
site.

_Maintainer notes (how new challenges are scaffolded and why the
site is structured this way) live in [`docs/DESIGN.md`](docs/DESIGN.md)
and [`scripts/scaffold.py`](scripts/scaffold.py) — deliberately not
the front page of the repo._

## Credits

Challenge names, descriptions, points, and authors belong to the
idkCTF organizers and their respective challenge authors. All
write-up prose, solver scripts, site code, and figures in this repo
are my own work from the event.
