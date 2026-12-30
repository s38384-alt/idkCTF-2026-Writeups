# Washington
**Category:** OSINT
**Points:** 100
**Author:** — · writeup by Zir (PJSEC)
**Tools:** eyes, web search, browser
**Original challenge description:** Money talks, but this one has quite the story. Find out how many times it was spotted, how many unique cities and states it visited, how many miles it reportedly traveled, and how many days its recorded journey lasted. Flag format: `idk{sightings_cities_states_miles_days}`

## Challenge
The only starting point is a photo of a US $1 bill. The five fields are all
counts from that specific note's tracking history, so the whole problem is
reading the note correctly and finding the right public record for it.

| Handout | Size | Observable contents |
| --- | --- | --- |
| `washington.png` | 1886x834, 3,782,076 B | $1 Federal Reserve Note, Series 2017A, serial `L 39718421J`, on a wooden surface; no EXIF |

![Washington challenge](assets/washington_screenshot.png)

## What I tried
First I ruled out hidden data in the PNG: its chunks are only `IHDR` (1),
`IDAT` (922) and `IEND` (1), with 0 trailing bytes and no `tEXt`, `iTXt`,
`zTXt` or `eXIf` chunks. So there is no embedded ZIP or comment — the solve
is reading the bill and doing external lookups.

The serial `L 39718421J` is what identifies the note. `L` is the Federal
Reserve district letter (12th district, San Francisco), and the rest is the
serial; the treasurer/secretary signatures and plate number are just Series
2017A boilerplate.

The phrasing of the five questions — and the event's hint that the sighting
logs were being altered — points at Where's George, the public US
currency-tracking project. Its read-only path is **Bill Lookup** from a
registered account (free accounts get 50 lookups a week), which queries `$1`,
Series `2017A`, `L39718421J` without touching the database. Constructing
`https://www.wheresgeorge.com/b:L39718421J` does not work: it returns
`error.php?err=nokey`, because WG addresses bill reports by an opaque key such
as `/b:Cvzh9bh5Bc`, not by serial.

The public trap is `wild.php`, "Enter a WG Bill you found": it accepts the
serial, denomination, series and any ZIP, and *writes* a new entry to the live
database (or an Alt Entry). One real-time feed hit matching this serial's
masked prefix/suffix (`One:L3971---1J`, `wheresgeorge.com/b:Cvzh9bh5Bc`)
carried an Alt Entry in Chicago, IL with the note `"I found it in change in a
coffee sho["` — exactly that kind of griefing — while the public report page
showed `"No data or Map Suppressed for single entry bills."` without an
authenticated session. I did not submit the logging form.

Searching the bare serial string landed on TheCashTracker:
`https://thecashtracker.com/bill/L39718421J`. That page has both a headline
summary and a full sighting table, and its four oldest rows preserve the
pre-event record the flag asks for.

The trap showed up immediately. On the day I opened it the headline read
39 sightings, and the number crept up while I was working — by a later check
it was 48 sightings, 91,778 miles, 2,490 days. Those numbers are not the
note's history, they are a live count of what visitors to the CTF entered
against the same public serial. I also checked for a read API behind the JS
bundle (`/api/bill/...`, `/api/bills/...`, `/api/v1/bill/...`, `.json`
variants); all 404 or return the SPA shell, so the rendered table is the
source of truth.

## Solution

### Stage 1 — Read the bill and find its tracker record
From `washington.png`: Series 2017A, serial `L 39718421J`. Googling that
exact string gives one relevant bill page, on TheCashTracker.

That confirmed the serial is the lookup key and the tracker is the right site.

### Stage 2 — Separate the real record from event-day noise
The sighting table starts with four old rows and then jumps to the CTF dates:

```
1  Herriman, UT     84096  2020-03-03     0 mi /    0 days
2  South Jordan, UT 84095  2021-06-06     2 mi /  460 days
3  Laie, HI         96762  2021-06-06  2973 mi /    0 days
4  South Jordan, UT 84095  2021-06-06  2973 mi /    0 days
5  ...               ...   2026-12-25    ...
```

Rows 05 onward (44 of them by the last check) are all dated 2026-12-25 to
2026-12-27, the event window, and reuse obviously made-up ZIPs like 10001,
12345, 09892 and 96336. They are players adding hits to the same bill, so
they get dropped. That confirmed the four rows above are the entire original
journey: UT to UT, then a jump to HI and back.

### Stage 3 — Count the five fields
The core calculation is a straight reduction over those four rows:

```python
rows = [("Herriman", "UT", 0, 0), ("South Jordan", "UT", 2, 460),
        ("Laie", "HI", 2973, 0), ("South Jordan", "UT", 2973, 0)]
counts = (len(rows), len({c for c, _, _, _ in rows}),
          len({s for _, s, _, _ in rows}),
          sum(m for _, _, m, _ in rows), sum(d for _, _, _, d in rows))
# (4, 3, 2, 5948, 460)
```

The first entry has no travel yet but still counts as a sighting. South Jordan
appears twice, so 4 sightings collapse to 3 cities and 2 states. The legs sum
to 0 + 2 + 2973 + 2973 = 5948 miles and 0 + 460 + 0 + 0 = 460 days; the site
rounds each leg before summing, so the rounded legs give the same totals.

So the five fields are 4, 3, 2, 5948, 460.

### Solver and verification
From the challenge directory:

```
python3 solve.py            # embedded four-row original record
python3 solve.py sightings.tsv   # optional TSV snapshot, rows >= 2026-12-25 dropped
```

`solve.py` takes no required arguments; the four genuine rows are embedded.
All progress and the row-by-row breakdown go to stderr, and only the flag
goes to stdout. With the embedded record it prints `sightings=4 cities=3
states=2 miles=5948 days=460` on stderr. Flag length 19 bytes,
SHA-256 `a90c645ac002e667…`. I re-read the bill page after the event's last
noise rows appeared and confirmed the four original entries never changed.

## Why it worked
- The full serial on the bill is the key to a public tracking database; the district letter is part of it, not a separate lookup.
- Where's George uses opaque bill keys and offers read-only Bill Lookup from a registered account; its `wild.php` "found a bill" form writes to the live database and is exactly how sighting logs get sabotaged.
- The headline counters are community-editable during the CTF. Reading the dated sighting log and filtering on the event window is what recovers the original journey.
- Unique cities/states are deduplicated sets while miles/days are sums, and the first sighting contributes 0 to both sums but 1 to the sighting count.

## Flag
```flag
idk{4_3_2_5948_460}
```
