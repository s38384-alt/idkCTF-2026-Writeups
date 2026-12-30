# Notes: Hash Puzzles 2 (300)

## Initial data
left_<n>|right_<m>, n,m in 0..9999999, equal first 9 hex chars of SHA-256.

## Timeline and commands
- C program: hashed both sides, sorted by 36-bit prefix; ~11 s; left_3412607|right_7594535 (prefix 000feb8f0).
- Folder solve.py: indexed 1048576 left strings, scanned right; left_199687|right_60438 (prefix eb655fd58). Assert passed.

## Dead ends
- Both pairs are valid; the solver's pair differs from the C pair.
