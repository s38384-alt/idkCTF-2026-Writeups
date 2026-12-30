# fortnite world tour 1 — working notes

## Initial data
- Handout: `chall.png`, 1206x657 RGB, no EXIF. Street-level view (Google Street View look) of a roadside STOP / right-turn-only sign next to a red freestanding sign with white capital letters reading `LUCK...` cut off by the right edge.
- Challenge dialog: `fortnite world tour 1.png`, 100 pts, author Velta. Flag format `idk{fortnite_location_state}`.
- Description: looking for a real place named after a Fortnite location near the camera; give the Fortnite location and the state.

## Observations
- Red sign with heavy white condensed uppercase `LUCK` — matches Lucky Strike bowling's red/white branding (formerly Bowlero; rebranded mid-2025).
- Tropical landscaping, palm/broadleaf trees, concrete curb, US roadside signs, no state text visible.
-phone-number-free; no readable address on the handout.

## Timeline
1. First guess was "Lucky Landing", a Fortnite location, and I checked real-world places with that name: Jacksonville FL, Atkins AR, Glenburn ME, Pierre SD, Lucky's Landing IL, Millsap TX. None matched the red sign or the tropical roadside.
2. Reconsidered the `LUCK` wordmark as a business name rather than the Fortnite name itself: Lucky Strike bowling. A Lucky Strike at 21046 Commercial Trail, Boca Raton FL 33486 (64 lanes, arcade, billiards, pro shop) has the same red signage and is a short drive from a Fortnite-named residential neighborhood.
3. Cross-checked the building: 62,146 sq ft, built 1981 as Don Carter's All-Star Lanes on a 4.2-acre lot; Bowlero took a lease in 2020, rebranded to Lucky Strike mid-2025, sold for $15M in Dec 2025. Street View at the plaza exit (26.36485, -80.12510) matches the STOP + right-turn-only sign beside the red `LUCK...` board; the alley itself is around 26.364342, -80.125305.
4. Looked ~1.2 km south of that point: Paradise Palms, at 26.353411, -80.126155, north of Palmetto Park Rd between Military Trail and St Andrews Blvd, ZIP 33433.

## Confirmation of Paradise Palms
- Boca Raton neighborhood, developed early 1960s by Dr. Ira Lee Eshleman, no master HOA, bordered by Cypress Knee Slough Preserve.
- Name is literally the Chapter 1 Season 1 Fortnite named location "Paradise Palms" (the famous one with the palm trees and pool).
- State is Florida, so `fortnite_location_state` = `Paradise_Palms_Florida`.

## Dead ends
- "Lucky Landing" reading of the cut-off sign: all six real-world Lucky Landing / Lucky's Landing sites are wrong (different signage or different landscape).
- The Fortnite location is not the sign's own name; the sign is a landmark telling you where you are, and the Fortnite-named place is nearby (about 1.2 km south).

## Verification
- Address confirmed on luckystrikeent.com/location/lucky-strike-boca-raton; building history on TAPinto / SFBJ; neighborhood boundaries on bocaratonrealestate.com/paradise-palms and paradisepalmsbocaratonneighborhood.org.
