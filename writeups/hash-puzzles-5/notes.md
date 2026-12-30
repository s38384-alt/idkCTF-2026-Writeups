# Notes: Hash Puzzles 5 (500)

## Initial data
Length-extension forgery of SHA-256(secret||msg), msg user=guest&role=reader, suffix &role=admin, secret 8-32 bytes. OPEN: secret length unknown.

## Timeline and commands
- sha256(message) alone = bb34e514... != target: secret is prepended.
- Worked-example check (super-secret-key-42): digest 91599ee9... and forged 6cfd01b4... reproduced.
- Forged digest 8df3a882... identical for all L=8..32; 25 candidate messages generated.
- Simulation with dummy secret: only the matching L was accepted by the simulated server.
- Folder solve.py: prints the 25 candidates; asserts pass. Server acceptance NOT observed.

## Dead ends
- Secret dictionary/pattern searches (about 90 hand-picked, ~50,800 phrase combos, rockyou 9.6M, google10k, SecLists lists, ~11.6M patterns, ~1.8M numeric templates): all no match.
- Web search for target digest: no relevant hits.
- Reusing the article's secret: wrong digest.
