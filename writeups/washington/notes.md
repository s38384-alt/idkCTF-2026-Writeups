# Washington — working notes

## Initial data
- Handout: `washington.png`, 3,782,076 B, 1886x834 8-bit RGB PNG, no EXIF. Photo of a $1 note on a wooden table.
- PNG chunks: `IHDR` (1), `IDAT` (922), `IEND` (1), 0 trailing bytes, no `tEXt`/`iTXt`/`zTXt`/`eXIf` — nothing hidden in the container.
- Challenge dialog: `washington-2.png`, 100 pts. Flag format `idk{sightings_cities_states_miles_days}`.
- Event hint: someone was altering the sighting logs.
- Question: how many times spotted, how many unique cities and states, how many miles, how many days.

## Reading the note
- Series 2017A $1 Federal Reserve Note.
- Serial `L 39718421J`, printed upper right and lower left.
- District letter `L` in the green seal (12th district, San Francisco) — not needed for the lookup, the whole serial is the key.
- Treasurer Jovita Carranza, Secretary Steven T. Mnuchin, plate `FW H72`.

## Timeline
1. Intended platform is Where's George (read-only Bill Lookup via a registered account, 50 lookups/week, querying $1 / 2017A / L39718421J). Constructing `https://www.wheresgeorge.com/b:L39718421J` -> `error.php?err=nokey`.
   - WG bill pages use opaque keys (`/b:Zvk4wKmsb`), so a serial cannot be turned into a page URL.
   - The public trap is `wild.php` ("Enter a WG Bill you found"): it takes serial, denomination, series and any ZIP and *writes* a new hit / Alt Entry to the live database — the sabotage mechanism.
   - WG's real-time hit feed showed a masked match `One:L3971---1J` at `wheresgeorge.com/b:Cvzh9bh5Bc` with an Alt Entry in Chicago, IL and note `"I found it in change in a coffee sho["`, while that report page shows `"No data or Map Suppressed for single entry bills."` without an authenticated session.
2. Searched the bare serial `L39718421J` -> TheCashTracker bill page `https://thecashtracker.com/bill/L39718421J`.
3. Opened the bill page. Headline on solve day: 39 sightings, and it kept growing while I worked.
4. Read the sighting log instead of the headline and checked the dates.

## Sighting log
Original four rows:
| # | place | date | traveled |
| - | ----- | ---- | -------- |
| 1 | Herriman, UT (84096) | 2020-03-03 | first entry, no travel |
| 2 | South Jordan, UT (84095) | 2021-06-06 | 2 mi / 460 days |
| 3 | Laie, HI (96762) | 2021-06-06 | 2,973 mi / 0 days |
| 4 | South Jordan, UT (84095) | 2021-06-06 | 2,973 mi / 0 days |

Rows 05 onward (up to 48 by 2026-12-30) are all dated 2026-12-25/26/27 — the
days of the event — with repeated junk ZIPs (10001, 20001, 12345, 09892,
96336, 96511, 96520, ...). Site headline by then: 48 sightings, 91,778 miles,
2,490 days. Everyone is logging hits on the same public bill.

## Counting (four original rows only)
- sightings 4 (the first entry counts as a sighting, it just has no travel yet)
- cities: Herriman, South Jordan, Laie = 3 (South Jordan appears twice)
- states: UT, HI = 2
- miles: 0 + 2 + 2973 + 2973 = 5948
- days: 0 + 460 + 0 + 0 = 460

The page rounds each leg before summing; rounded legs give the same totals.

## Dead ends
- Where's George serial URL -> `nokey` error page (see above).
- Using WG's "found a bill" form as a lookup — that is the write path, not a search.
- Trusting the headline: 39 sightings on solve day and 48 / 91,778 / 2,490 on
  2026-12-30 are both polluted.
- Site is a JS SPA with only `POST /api/backend.php?action=` behind
  `X-Site-Request: 1`; `/api/bill/*`, `/api/bills/*`, `/api/v1/bill/*` and
  `/bill/L39718421J.json` do not expose a public read API. Read the rendered log.

## Commands
```
python3 solve.py                   # embedded original four-row record
python3 solve.py sightings.tsv     # external snapshot, same TSV columns
```

## Verification
- `python3 solve.py` -> counts on stderr, flag on stdout.
- Re-read the bill page on 2026-12-30 before writing up; the four original rows
  are unchanged, the event-day rows are still there.
