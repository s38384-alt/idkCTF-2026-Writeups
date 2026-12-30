# Notes: Hash Puzzles 1 (300)

## Initial data
Find idktheCTF-2026:<nonce>, nonce 0..20000000, whose SHA-256 equals 5e90e155...ad4e9c.

## Timeline and commands
- C brute-force (OpenMP, -lcrypto) over the nonce range; ~8 s; hit at nonce 19382417.
- Checked the digest with Python hashlib and sha256sum.
- solve.py (Python scan): stdout idktheCTF-2026:19382417, stderr match at nonce 19382417.

## Dead ends
- None. Direct scan was the first and only approach.
