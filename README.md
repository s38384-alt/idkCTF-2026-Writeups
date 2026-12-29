# CTF Write-ups

A small, dependency-light static-site template for CTF write-ups:
Markdown source per challenge, one JSON file driving the whole
index, a Python builder, deployable to Cloudflare Pages or GitHub
Pages. One repo per event — copy this template, swap the event
data and theme, and play.

For the thinking behind the structure (what changes between
events, what to capture live, what to build next), see
[`docs/DESIGN.md`](docs/DESIGN.md).

## Quick start — a new event in five steps

```bash
pip install -r requirements.txt
python scripts/scaffold.py --list        # available styles/themes
# 1. edit the "event" block in data/challenges.json (name, handle,
#    flag format, theme, index_layout, url if you want a sitemap)
python scripts/scaffold.py "Example Challenge" --category crypto --points 200 --style steps
# 2. solve: live notes in writeups/example-challenge/notes.md,
#    solver in solve/example-challenge/solve.py
# 3. mark solved + writeup:true + flag in data/challenges.json
python scripts/check.py                  # validate before deploy
python scripts/build.py                  # -> _site/ (clean rebuild)
python -m http.server 8000 --directory _site   # preview
# 4. deploy (see "Build & deploy")
```

Set up deployment once and test it with a dummy challenge *before*
the event, so the event itself is only solving + writing.

## The four axes

Change any one without touching the others:

| Axis | Lives in | Notes |
|---|---|---|
| Event | `data/challenges.json` → `event` | `name`, `handle`, `tagline`, `flag_format`, `url`, `start`/`end`, `theme`, `index_layout` (`board` \| `cards`) |
| Theme | `assets/themes/<theme>.css` | Token file loaded after `assets/base.css`. Built-ins: `signal-red`, `deep-navy`, `paper-light` |
| Style | `writeups/_template/<style>/`, per-challenge `style` | `dossier`, `steps`, `report`, `short` (discovered, not hardcoded) |
| Category | `challenges.json` → `categories[]` | Any scheme; `scaffold.py --category` registers new ones automatically |

### Themes

```jsonc
// data/challenges.json -> "event"
{ "theme": "paper-light", "index_layout": "cards" }
```

- `signal-red` — original reimplementation in the style of the
  **idkCTF event website**: near-black ground, single red signal,
  monospace labels, bordered cards. That visual language belongs
  to the idkCTF organizers; no CSS, logo, or artwork was copied.
- `deep-navy` — generic night-sky look: deep navy, signal blue,
  cream display type, CSS starfield.
- `paper-light` — light paper page, ink text, indigo accent,
  serif display. Proof the system is not dark-only.

New theme = new token file in `assets/themes/` setting the same
variables (`--bg`, `--panel`, `--line`, `--text`, `--muted`,
`--signal`, `--mono`, `--sans`, `--display`, …). No builder edits.

### Styles

Pick per challenge at scaffold time (`--style`); templates are
plain Markdown you can copy and rename freely:

| Style | Shape | Best for |
|---|---|---|
| `dossier` | Challenge → What I tried → Solution → Solver & verification → Why it worked → Flag | Long investigative challenges |
| `steps` | Overview → Initial Analysis → Step 1…N → Solution → Flag → Lessons → References; rendered with pills, Steps box, labelled terminal blocks, prev/next pager | Solves that unfold as a sequence of terminal steps |
| `report` | Objective → Artifacts (hashes) → Environment → Method → Evidence → Reproduction → Conclusions → Flag; rendered with pills + contents box | Forensics, OSINT, hardware, malware — artifact-heavy work |
| `short` | Recon → Script → Flag | Warmups and one-trick challenges |

In any style: ```` ```flag ```` renders as a blurred spoiler with
reveal/copy; ```` ```kali ```` blocks get a language label and
highlighted `┌──(…)─[…]` / `└─$` prompt lines.

## Layout

```
writeups/<slug>/    writeup.md, notes.md, assets/ (figures)
solve/<slug>/       solver script (see the contract in solve/_template/solve.py)
data/               challenges.json — the single source of truth for the index
assets/             base.css, site.js, themes/*.css
scripts/            scaffold.py, build.py, check.py
docs/DESIGN.md      design conclusions + roadmap
_site/              built output (gitignored, rebuilt clean each time)
```

## During the event

For every challenge you touch:

1. Scaffold it immediately — metadata (points, solves, author,
   flag format, handout hashes) is cheapest to record now.
2. Keep a live log in `notes.md`: commands + output, checkpoints
   that must match, dead ends (one line each), screenshots to take.
3. Screenshot as you go: challenge dialog, key terminal output,
   flag submission, final scoreboard.
4. Keep the solver standalone: handout path in, flag out.
5. After the solve (10 minutes, while fresh): promote `notes.md`
   into `writeup.md`, mark `solved`/`writeup`/`flag` in
   `challenges.json`, run `check.py`, rebuild, deploy.

Writing principles: start from the challenge as handed out; follow
the path that actually worked, in order, with real commands and
trimmed output; end each stage with a checkpoint; keep the dead
ends; name the key insight and the trap at the end; flag last.

## Build & deploy

```bash
python scripts/check.py && python scripts/build.py   # -> _site/
```

- **Cloudflare Pages (direct):**
  `npx wrangler pages deploy _site --project-name <your-unique-name> --branch main`
  (pick a name nobody has taken — the project name *is* the
  `*.pages.dev` subdomain).
- **Cloudflare Pages (GitHub-connected):** build command
  `pip install -r requirements.txt && python scripts/check.py && python scripts/build.py`,
  output directory `_site`. GitHub repo first, Pages second.
- **GitHub Pages:** publish the `_site` directory from a branch
  or artifact.

Dependencies: Python 3 + `markdown` only (see `requirements.txt`).
Optional tooling (image processing, highlighting experiments) is
never required by the builder.

## Credits

The `signal-red` theme follows the visual language of the idkCTF
event website, which belongs to the idkCTF organizers; this
repo's CSS, JS, builder, templates, and prose are original
implementations written for this template. Challenge names,
points, authors, and flag formats belong to their respective
CTF organizers.
