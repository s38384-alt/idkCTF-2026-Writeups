# Notes: Hash Puzzles 8 (600)

## Initial data
Second 262144-block message with same commitment; 17-stage certificate; j in 65536..131089; >=60000 differing positions.

## Timeline and commands
- Original commitment recomputed and asserted: 8b6844e8...d2.
- 17 stages computed; bridge found after 767128 tries: j=93320, bridge 000bb497.
- Rebuilt message: length 262144, differing positions 93320, commitment match True.
- solve.py: prints certificate; checks pass.

## Dead ends
- None
