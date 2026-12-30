# Sanity Check
**Category:** OSINT
**Points:** 200
**Author:** Qu1ck5h0t · writeup by Zir (PJSEC)
**Tools:** local file/image inspection and the supplied FlightAware/Airportinfo record review
**Original challenge description:** What's my flight number? Answer format: `idk{flightnumber}` e.g. `idk{JBU191}`

## Challenge

The handout is an airport photograph, and the task is to identify its flight number. I kept the challenge-page metadata separate from the photographic evidence.

| Handout | Size | Observable contents |
|---|---|---|
| `aeroplanee.jpg` | 4608 × 3456 px; 576,633 bytes | Laptop, keyboard, gate sign, luggage, and aircraft outside |

![](assets/sanity_check_screenshot.png)

## What I tried

I started with the JPEG itself. `file` reported `4608x3456`, `stat` reported `576633 bytes`, and `sha256sum` reported the fingerprint below. That confirmed the supplied handout was present; it did not identify a flight.

So the input was intact. That confirmed the starting evidence, not the answer.

I then inspected the laptop, gate, keyboard, and aircraft at native scale and in enlarged crops. The clock reads `Tuesday, June 30 20:31`; the gate sign appears to read `B47`; the keyboard has US-QWERTY-like legends; a blue/white four-engine aircraft is outside. No registration or flight number is readable in the photograph.

So the photograph supplied context rather than an identifier. That confirmed the need for an independent dated flight record.

I checked metadata, trailing data, enhanced crops, reflections, and simple hidden-data scans. The recorded result was no readable registration/year/flight.

So hidden-data inspection was not the trick. That ruled out claiming a direct text extraction.

I initially compared saved dated airport-board and tracker artifacts. The retained exact historical queries returned `Unknown Flight`; other saved pages were locked, current-data views, or had ignored dates. Those responses did not prove the photograph, so I did not treat a schedule or livery similarity as confirmation.

I also checked two crop paths used during the investigation. The filesystem reported `missing: new-gate.png` and `missing: new-aircraft.png`, while `new-gate.jpg` was present. This was a path issue, not evidence about the flight.

## Solution

### Stage 1 — Preserve the handout

I used this core inspection snippet from the handout directory; it is an evidence check, not a solver:

```python
from pathlib import Path
import hashlib

p = Path("aeroplanee.jpg")
data = p.read_bytes()
print(p.name, len(data))
print(hashlib.sha256(data).hexdigest())
```

The run produced:

```text
aeroplanee.jpg 576633
021453d7078bd1cb5f0aa0e3365633d3886cce5fda60f819c25955d7f153ea3d
```

So the JPEG was readable and its fingerprint was reproducible. That confirmed the input file, not the flight number.

### Stage 2 — Match the independent records

The event is **idktheCTF 2026**, so the photograph's `Tuesday, June 30` clock refers to **Tuesday, June 30, 2026**. I did not use the clock alone as a departure time.

The supplied record review then matched three independent clues: Air China's red-tail/blue livery, a Boeing 747-8, and IAD gate `B47`. [FlightAware](https://www.flightaware.com/live/flight/CCA818/history/20260701/0310Z/KIAD/ZBAA) records `CCA818 / CA818` for the June 30, 2026 IAD → PEK flight from gate `B47`, using a Boeing 747-8. [Airportinfo](https://airportinfo.live/flight/ca818?d=2026-06-30) identifies the same flight as registration `B-2486` with callsign `CCA818`. The supplied review also cites JetPhotos for `B-2486` at IAD on that date.

So the livery, aircraft type, gate, date, and registration records converge on one flight. That confirmed the `CA818 / CCA818` identification.

### Stage 3 — Resolve the direction and format

`CA817` was the inbound flight and its timing was a distractor. `CA818` was the later outbound `B47` departure, which fits the photograph's gate and outbound waiting context.

The challenge's `JBU191` example uses an ICAO-style identifier. Therefore I used the ICAO callsign form `CCA818`, rather than the IATA-style `CA818` form.

So the direction and identifier format are resolved. That confirmed the final answer form.

### Solver and verification

```text
file aeroplanee.jpg
stat -c '%s bytes' aeroplanee.jpg
sha256sum aeroplanee.jpg
```

Stdout contained the reported dimensions, byte count, and SHA-256; stderr was empty. Handout SHA-256: `021453d7078bd1cb5f0aa0e3365633d3886cce5fda60f819c25955d7f153ea3d`.

## Why it worked

- The event date and the three independent clues—livery, Boeing 747-8, and IAD gate `B47`—converged on the same flight.
- `CA817` was the inbound timing distractor; the outbound waiting context selected `CA818`.
- The `JBU191` example established the required ICAO-style `CCA818` form.
- Registration `B-2486` corroborated the aircraft record without serving as the flight identifier alone.

## Flag

```flag
idk{CCA818}
```
