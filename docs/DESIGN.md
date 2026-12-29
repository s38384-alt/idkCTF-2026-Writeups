# Design notes — why the template is shaped this way

These are the conclusions the template is built on. They come from
comparing several event write-up sites (built by different people,
for different events, with different stacks) and asking what survived
across all of them — and what would break at the next event.

## The four axes that actually change between events

Almost every failed or abandoned write-up site conflates things that
change at different rates. This template keeps them separate:

| Axis | Where it lives | Changes… | Examples |
|---|---|---|---|
| **Event data** | `data/challenges.json` → `event` + `challenges[]` | every event | name, dates, handle, flag format, points, solves, categories |
| **Theme** | `assets/themes/<theme>.css` | every event (look) | dark/red mono, navy night-sky, light paper, retro terminal |
| **Style** | `writeups/_template/<style>/writeup.md` + per-challenge `style` | per challenge | investigative long-form, chronological steps, artifact report, brief |
| **Category** | `categories[]` in `challenges.json` | every event | crypto/rev/web/pwn, or warmup/AI/hardware/forensics… |

Consequences:

- A new event is a data + theme change, not a rebuild. Copy the
  template, edit the `event` block, pick or write a theme, done.
- A new narrative need is a new template folder, auto-discovered by
  `scaffold.py --list` — no builder edits.
- The builder never hardcodes category names, theme names, or style
  names. Anything hardcoded there is a future event waiting to break.

## Conclusions from looking at many write-up sites

1. **Content outlives presentation.** The sites that were still
   useful months later were the ones where the Markdown + solver +
   metadata were clean enough to rebuild the presentation from
   scratch. HTML is a disposable rendering of `challenges.json` +
   `writeups/<slug>/writeup.md`. Never hand-edit generated HTML.
2. **Live notes beat post-hoc writing.** Write-ups written during the
   event (commands, hashes, dead ends, timestamps, dynamic points at
   solve time) are accurate; write-ups reconstructed afterwards are
   fiction with flag-shaped endings. Hence `notes.md` at first sight
   and `writeup.md` as the *promotion* of those notes.
3. **Metadata is the index.** Stats, search, filters, prev/next
   paging, and sitemap are all derived from `challenges.json`.
   Recording points/solves/author/flag format/tags *at solve time*
   costs ten seconds; reconstructing them later costs an evening
   and an afternoon of guessing. `scripts/check.py` exists to catch
   the gaps before deploy.
4. **The solver is evidence.** A write-up whose claims can be rerun
   (`python3 solve/<slug>/solve.py <handout>` prints the flag) ages
   far better than screenshots of a terminal. That is why solvers
   have a contract (input as argv, flag on stdout, diagnostics on
   stderr, dependencies declared) in `solve/_template/solve.py`.
5. **Dead ends are the valuable part.** Readers already know the
   intended solution was intended. What they cannot Google is which
   three hypotheses the data actually ruled out, and by what
   checkpoint. Every style template has a place for that
   (`What I tried`, dead-end notes, evidence stages).
6. **Themes are tokens, not layouts.** Events differ wildly in look
   (the idkCTF event website's near-black/red/mono style is one
   extreme; a light paper look is the other). If a theme is just
   CSS variables plus a header treatment — `base.css` +
   `assets/themes/<theme>.css` — the same content renders correctly
   in all of them, including print and `prefers-reduced-motion`.
7. **Small boards and big boards want different indexes.** Ten
   challenges is a showcase (cards); a hundred is a board (dense
   tables). `event.index_layout` switches between the two from the
   same data — pick per event, not per site rebuild.
8. **Dependencies are future breakage.** Builders that need font
   downloads, image pipelines, or a JS framework fail at the worst
   moment: the Sunday-night deploy. This builder needs Python +
   `markdown` and nothing else; syntax colour is a deliberate
   non-feature (labelled blocks + theme accent instead).
9. **One repo per event.** Multi-event monorepos look tidy and rot
   quietly (stale themes, half-migrated scripts). A fresh copy of
   this template per event, with the upgraded builder carried
   forward, is cheaper than maintaining one site forever.

## Choosing a style by challenge kind

| Challenge kind | Suggested style | Why |
|---|---|---|
| Long investigative (hard rev/forensics/pwn, staged crypto) | `dossier` | Room for hypotheses, dead ends, staged checkpoints |
| Terminal-driven sequence (web/pwn/crypto with clear steps) | `steps` | Steps box + pager match how the solve actually unfolded |
| Artifact-heavy (forensics, OSINT, hardware/RF, malware) | `report` | Artifacts table with hashes, environment, evidence chain |
| Warmup / one-trick / quote-and-script | `short` | Anything longer is padding; keep the trick visible |
| Pure math derivation | `dossier` or `steps` + tables | Headings become lemmas; checkpoints are numeric |

## Roadmap (in priority order, deliberately not yet built)

- **P1 — social card per event:** one generated `og.png` from the
  theme tokens, linked from every page. Cheap, no image pipeline.
- **P1 — Git-connected deploy as the default path:** repo first,
  Pages builds on push; direct `wrangler` upload stays as fallback.
- **P2 — CTFd/platform import:** a script that reads a *local*
  scoreboard export (JSON/CSV from the platform API) and fills
  `challenges.json` points/solves/authors, so metadata entry stops
  being manual. Input is a file you provide; no live scraping.
- **P2 — multi-event archive mode:** optional `events/<slug>/`
  sub-sites sharing one builder/themes, for players who want every
  season under one domain. Off by default (see conclusion 9).
- **P3 — optional syntax highlighting:** behind a flag in
  `requirements.txt`, only if plain labelled blocks ever feel poor.
- **Non-goals:** CMS/database, JS frameworks, copying event logos
  or artwork, hand-maintained indexes, per-page custom HTML.

## Credits

- The `signal-red` theme is an original reimplementation inspired
  by the **idkCTF event website style** (near-black ground, single
  red signal, monospace labels, bordered cards). That visual
  language belongs to the idkCTF organizers; no CSS, logo, or
  artwork from their site is used here.
- All other themes are generic original token sets. Challenge
  names, points, authors, and flag formats belong to their
  respective CTF organizers.
