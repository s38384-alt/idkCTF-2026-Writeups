# Notes: Hash Puzzles 12 / Carry Chain (1000)

## Initial data
Pick one nonce per lane of 32 lanes (120-bit truncated SHA-256) so the sum mod 2^120 equals 0e7b7e0b...0c7f.

## Timeline and commands
- Target folded into lane 0 as a negation; five band-join levels; ~116 s; 4 candidates.
- Exact 120-bit sum check passed on the first candidate.
- Folder solve.py: 32 nonces; mod 2^120 sum check passed.

## Dead ends
- None
