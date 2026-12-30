# Sanity Check — working notes

## Initial data

- Challenge: Sanity Check
- Event: idktheCTF 2026
- Relevant Tuesday: June 30, 2026
- Category: OSINT
- Points: 200
- Author: Qu1ck5h0t
- Writeup target: Best Technical Analysis
- Prompt: “What's my flight number?”
- Answer requested: the flight number in the format shown on the challenge page; the page example is only an example.
- Handout: `aeroplanee.jpg`

## Source inventory

- Handout: JPEG, 4608 × 3456 pixels, 576,633 bytes.
- Handout SHA-256: `021453d7078bd1cb5f0aa0e3365633d3886cce5fda60f819c25955d7f153ea3d`.

## Observations

- The laptop clock reads `Tuesday, June 30 20:31`.
- The event context supplies the year 2026 and makes June 30 the relevant Tuesday; the clock alone does not establish a timezone or departure time.
- The gate sign appears to read `B47`.
- The keyboard legends look US-QWERTY-like.
- The aircraft has Air China red-tail/blue livery and a Boeing 747-8 shape.
- I found no readable registration or flight number in the photograph.

## Commands and outputs

```text
file aeroplanee.jpg
stat -c '%s bytes' aeroplanee.jpg
sha256sum aeroplanee.jpg
```

The decisive reported fields were `4608x3456`, `576633 bytes`, and:

```text
021453d7078bd1cb5f0aa0e3365633d3886cce5fda60f819c25955d7f153ea3d  aeroplanee.jpg
```

## Timeline

1. I inventoried the supplied files and read the instruction and handout.
2. I inspected the photograph and native-scale crops.
3. I checked metadata, hidden data, OCR, and saved dated board/tracker artifacts.
4. I used the event context to fix the relevant date as Tuesday, June 30, 2026.
5. I matched the Air China livery, Boeing 747-8, and IAD gate `B47` to the supplied FlightAware and Airportinfo records.
6. I distinguished inbound `CA817` from the later outbound `CA818` departure.
7. I used the `JBU191` example to select the ICAO-style `CCA818` form.

Checkpoint: the independent records confirmed the flight and its format.

## Dead ends

- **Direct text or metadata extraction:** I checked metadata, trailing data, enhanced crops, reflections, and hidden-data scans. The recorded result was no readable registration/year/flight.
- **Initial historical tracker queries:** The retained exact historical queries returned `Unknown Flight`; other saved pages were locked, current-data views, or had ignored dates. I ruled out relying on those responses, then used the later direct record match.
- **Similarity-only identification:** A livery, aircraft, or gate resemblance alone was insufficient. I required the date, route, gate, aircraft, and registration records to agree.
- **Inbound/outbound confusion:** `CA817` was the inbound flight and its timing was a distractor. The photograph's gate and outbound waiting context pointed to `CA818`.

## Confirmed solve record

- Flight: `CA818`, with ICAO callsign `CCA818`.
- Route: IAD → PEK.
- Local date: Tuesday, June 30, 2026.
- Gate: `B47`.
- Aircraft: Boeing 747-8.
- Registration: `B-2486`.
- [FlightAware](https://www.flightaware.com/live/flight/CCA818/history/20260701/0310Z/KIAD/ZBAA) records the matching `CCA818 / CA818` flight, gate, and aircraft type.
- [Airportinfo](https://airportinfo.live/flight/ca818?d=2026-06-30) identifies the same flight as `B-2486` with callsign `CCA818`.
- The supplied review also cites JetPhotos for `B-2486` at IAD on that date.
- The `JBU191` example indicates the ICAO-style form, so the required identifier is `CCA818`, not `CA818`.

## Confirmed answer

```flag
idk{CCA818}
```
