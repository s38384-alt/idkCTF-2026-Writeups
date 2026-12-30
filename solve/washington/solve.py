#!/usr/bin/env python3
"""Washington (idkCTF 2026, OSINT 100) — recompute the flag from the sighting log.

The challenge asks for the numbers of one $1 note's journey: sightings,
unique cities, unique states, miles, days. The tracker page for serial
L39718421J mixes the original record with sightings added during the CTF,
so the counts only work out if event-day rows are filtered out first.

With no argument the four genuine rows of the bill's record are used.
An optional TSV snapshot (one row per sighting: seq, city, state, zip,
YYYY-MM-DD, miles, days) can be passed instead; rows dated on or after
2026-12-25 are discarded as event-day additions.
"""

import sys
from datetime import date

# Original four entries from https://thecashtracker.com/bill/L39718421J.
RECORD = """\
1\tHerriman\tUT\t84096\t2020-03-03\t0\t0
2\tSouth Jordan\tUT\t84095\t2021-06-06\t2\t460
3\tLaie\tHI\t96762\t2021-06-06\t2973\t0
4\tSouth Jordan\tUT\t84095\t2021-06-06\t2973\t0
"""

CTF_START = date(2026, 12, 25)


def parse(text):
    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        seq, city, state, zipp, when, miles, days = line.split("\t")
        rows.append(dict(
            seq=int(seq), city=city, state=state, zip=zipp,
            date=date.fromisoformat(when), miles=int(miles), days=int(days),
        ))
    return rows


def main(argv):
    if len(argv) > 2:
        print("usage: solve.py [sightings.tsv]", file=sys.stderr)
        return 2
    if len(argv) == 2:
        with open(argv[1], encoding="utf-8") as fh:
            rows = parse(fh.read())
        print(f"[*] log: {argv[1]} ({len(rows)} rows)", file=sys.stderr)
        rows = [r for r in rows if r["date"] < CTF_START]
        print(f"[*] kept {len(rows)} original sightings "
              f"(dropped rows dated >= {CTF_START})", file=sys.stderr)
    else:
        rows = parse(RECORD)
        print(f"[*] log: embedded original record ({len(rows)} rows)",
              file=sys.stderr)

    for r in rows:
        print(f"    {r['date']}  {r['city']}, {r['state']} ({r['zip']})  "
              f"{r['miles']} mi / {r['days']} days", file=sys.stderr)

    counts = (
        len(rows),
        len({r["city"] for r in rows}),
        len({r["state"] for r in rows}),
        sum(r["miles"] for r in rows),
        sum(r["days"] for r in rows),
    )
    print(f"[*] sightings={counts[0]} cities={counts[1]} states={counts[2]} "
          f"miles={counts[3]} days={counts[4]}", file=sys.stderr)
    print("idk{" + "_".join(map(str, counts)) + "}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
