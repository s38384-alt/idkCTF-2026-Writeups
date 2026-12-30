# Notes: Hash Puzzles 9 (700)

## Initial data
Diamond of 15 collision merges over 16 states (HP9|prefix|i); all leaves must converge to one 40-bit root.

## Timeline and commands
- First version with an O(n) scan inside the loop: no output in 900 s (exit 124).
- Removed the scan; rerun ~47 s: 15 merges, root 2d2019aff1.
- Folder solve.py: all 16 leaves converge to 2d2019aff1.

## Dead ends
- Quadratic check inside the search loop.
