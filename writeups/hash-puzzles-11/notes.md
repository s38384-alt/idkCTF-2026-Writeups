# Notes: Hash Puzzles 11 / Sixteen Lanes (900)

## Initial data
Pick one nonce per lane of 16 lanes (96-bit truncated SHA-256) so XOR equals 817e51a5...d2db3b84a483da.

## Timeline and commands
- Target folded into lane 0; four join levels plus final 36-bit join; ~30 s; 17 candidates.
- First run: ValueError 'too many values to unpack (expected 2)' in join call; fixed by passing the two halves.
- Folder solve.py: 16 nonces; exact XOR check passed.

## Dead ends
- Tuple-unpacking bug in the join call.
