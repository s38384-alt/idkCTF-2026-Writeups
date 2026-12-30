# Notes: Hash Puzzles 4 (400)

## Initial data
Order 9 leaves so SHA-256 Merkle root (0x00 leaf, 0x01 node, odd-level duplication) equals 5c89132f...c5c8526.

## Timeline and commands
- C merkle search over 9! = 362880 permutations; ~1 s; order 7,2,8,0,5,1,6,3,4.
- Independent Python check; confirmed unique across all permutations.
- Folder solve.py: stdout 7,2,8,0,5,1,6,3,4; root match confirmed.

## Dead ends
- None recorded.
