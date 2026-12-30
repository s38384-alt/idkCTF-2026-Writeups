# Notes: Hash Puzzles 3 (400)

## Initial data
red_/blue_/green_ strings, shared first 7 hex chars of SHA-256.

## Timeline and commands
- First C run: 'no triple collision found'. Debug showed buckets=29999997 multi=0 because the nonce was packed into high bits.
- Fixed packing to prefix<<32 | color<<24 | nonce; rerun ~16 s: red_9533849|blue_9688308|green_8549464 (prefix 0000d1b).
- Folder solve.py (1M per color): red_147061|blue_280671|green_108489 (prefix a30d022). Assert passed.

## Dead ends
- Packing bug (nonce in high bits): sort grouped by nonce, no shared buckets.
