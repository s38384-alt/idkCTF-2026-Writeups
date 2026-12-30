# Notes: Hash Puzzles 10 / Eightfold (800)

## Initial data
Pick one nonce per lane of 8 lanes (72-bit truncated SHA-256) so XOR is zero.

## Timeline and commands
- Three-level join (16/18/38-bit matches) in numpy; ~13 s; 56 level-3 candidates.
- First back-trace produced 'no valid solution in this batch' due to wrong index mapping; rewrote trace.
- Folder solve.py: nonces 4975, 77084, 56920, 143341, 216559, 230393, 39840, 235082; check passed.

## Dead ends
- None
