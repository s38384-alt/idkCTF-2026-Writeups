# Personal_Bombe — my working notes

## Handout
- `ciphertext.txt` — 3137 bytes: 2608 letters + 431 spaces, 28 commas, 20 periods, 30 digits,
  6 underscores, 5 newlines, 1 colon, 2 quotes, 3 apostrophes, 1 '?', one braced token near the end.
- Description hint: real Enigma from a German army veteran, "half of the plugboard cables lost".

## First checks
- Letter IoC = 0.0386 (English ≈ 0.066, random ≈ 0.0385), chi² far off English → flat periodic
  polyalphabetic → real stepping-rotor Enigma.
- 200-restart monoalphabetic substitution hill-climb → gibberish on all restarts. Abandoned.
- Non-letters preserved in the ct while py-enigma's process_text() would overwrite them with 'X'
  and step on them → author encrypted a letters-only stream: step per letter, re-insert the rest.

## Tooling
- Wrote a C Enigma engine (rotors I–VIII, UKW A/B/C, ETW straight/QWERTZ variants, 4 stepping
  styles). Validated byte-exact against py-enigma on 60 random configs AND against the real 1930
  Enigma manual message (UKW-A, II-I-III, rings XMV, plugs AM FI NV PS TU WZ →
  "feindliqeinfanteriekolonnebeobaqtet..." exact).
- Wrote a Bombe-lite plugboard hill-climber (Sullivan swap moves, incremental scoring,
  trigram score for search speed, quadgram for verification).
- Calibration on a self-made ciphertext with known key (II IV III / B / rings E,L,Z / pos Q,W,Z /
  5 plugs): true config ≈ −643, wrong configs −975…−1015 (prefix 220). Threshold −800.

## Dead ends (each ruled out by one number)
1. rings=AAA, no plugs, 16 model variants (etw 0/1/2 × stepall 0/1 × stepping styles), all
   orders/positions, IoC-scored → all flat: top IoC 0.0393.
2. rings=AAA WITH plugboard climb (rotors 1-5, UKW B/C, prefix 220, trigram) →
   #1 −799.98, top-25 packed −800…−815 = noise plateau → Ringstellung ≠ AAA.
3. rings≠AAA, no/light plugs (identity-plug IoC core sweep, rotors 1-8, UKW A/B/C, both step
   modes) → ceilings 0.055 / 0.053 vs ≈0.066 expected for a true cable-free config →
   plugboard is real and loaded (≥4 cables).
4. (trigram vs quadgram floor mismatch — mixing n-gram sizes with different floors poisoned one
   early run; keep floors consistent.)

## The winning search (ring-aware climb)
- Key insight: the core (rotors+reflector) only sees per-letter offsets k_i = pos_i − ring_i,
  so 26⁶ ring/start combos collapse to 26⁴: right ring, right start, middle start, left start.
  Left rotor never steps inside a short prefix → simple core stepping is exact there.
- 60 orders × 2 UKW × 26⁴ = 54.8M configs; plugboard climbed per config on 120-letter prefix,
  trigram score, adaptive abort. ~4.6 h on 2 cores.
- Result: #1 −312.96 vs noise floor −385…−391; #1–#6 = same physical state modulo ring/pos
  shifts (true-hit fingerprint). Rotors II-V-I, UKW C, right ring N, plugs ≈ {BM, CL, EG, HI}.

## Final stage
- Middle ring pinned by sweeping the middle display position φ over 26 values with a
  full-message quadgram plug climb: best −10972.70 at φ_M = R → ring M = M.
- 4-cable decrypt was readable English except a systematic t↔s scatter (~377 letters) =
  signature of exactly one missing plugboard cable → add ST.
- Final key: rotors II-V-I, UKW C, rings A M N, start C R A, plugs BM CL EG HI ST,
  letters-only stepping. Flavor text check: "half the cables lost" → 5 of 10 cables remain → 5 stecker pairs ✓.

## Verification
- Three independent engines byte-identical: custom C engine, py-enigma, solve.py (pure python).
- Plaintext: 3136 bytes, sha256 9adfc07692b9925c2fc2dfd583f73d273b9ba0c2bcac043b1f86737a532d188c.
- Plaintext is English prose about the Enigma machine; final line names the flag.
- Gotcha for re-implementors: the encrypting model follows py-enigma's rotor data, whose
  turnover letters for II–VIII are one earlier than the classic table (E,V,J,Z,ZM vs F,W,K,A,AN;
  rotor I matches at Q). A decryptor built from the classic table corrupts a 26-letter window at
  each of the four middle-rotor double-steps in this message.
