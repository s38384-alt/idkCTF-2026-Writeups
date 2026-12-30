# Smooth_Paint — working notes

## Initial data and info
- Handout files: `encrypt.py` and `output.txt`.
- `encrypt.py` reads `modulus.txt` and `g.txt`, chooses random `a` and `b`, and computes `A = g^a mod p` and `B = g^b mod p`.
- It computes `secret = A^b mod p`, derives `key = sha256(str(secret))`, and encrypts the padded flag with AES-ECB.
- `output.txt` contains `modulus`, `g`, `A`, `B`, and `ciphertext`.
- The supplied screenshot is `smooth_paint.png`; the challenge is worth 200 points and was created by `pork_roast/Highest-Climber`.

## Observations
- The modulus is 2048 bits.
- `factor.log` begins with `isprime True`.
- `factor.log` and `Qfactor.log` contain partial factorization results for `p−1` and its large cofactor.
- `R_factors.json` contains the verified factors of the remaining 589-bit cofactor.
- `prepare.log` reports `verified p-1 factorization: 65 distinct primes`.
- `run.log` reports `[*] p-1 = product of 65 primes, max bitlen=52`.
- `prepare.log` records 64 small-subgroup residues; `rho_result.log` records the remaining 52-bit residue.
- `final_result.txt` is the saved plaintext verification output; its length is 64 bytes after removing the trailing newline.

## Timeline and commands
Commands below were run from ``, except for the final workspace-root verification.
1. Read the handout and saved outputs.
   Commands: `cat encrypt.py`, `cat output.txt`.
2. Factor the large cofactors and save the results in `factor.log`, `Qfactor.log`, and `R_factors.log`.
   The verified preparation step used:
   `python3 -u prepare_native.py > prepare.log 2>&1`
3. Check the small-subgroup residues and prepare the large-prime input.
   The preparation log ends with `saved 64 residues; large_done=False`.
4. Compile and run the corrected rho check.
   Commands:
   `g++ -O3 -march=native -std=c++17 rho.cpp -lgmp -o rho`
   `./rho rho_input.txt > rho_result.log 2> rho_progress.log`
   The result file contains `RESIDUE 2805946329172101`.
5. Reconstruct the secret and decrypt.
   Command: `python3 -u finish.py`.
   The exponent check printed `exponent check against A: OK`.
6. Verify the flat solver from the workspace root.
   Solver invocation:
   `python3 -u solve.py output.txt`
   During verification, stdout and stderr were redirected to temporary streams. The run exited 0; stderr recorded `CRT exponent reproduces A`.

## Dead ends
- A cached factorization draft in `pminus1_factors.json` failed its product check with `product==p-1 False`. I discarded that draft and used the verified logs instead.
- The first recursive factorization attempt, `fullfactor.py`, did not terminate within the earlier run limit. I abandoned it and used bounded factoring with recursive handling of composite cofactors.
- The initial large-prime walk in `solve.py` did not leave a final result in `run.log`. The corrected rho walk in `rho.cpp` produced `RESIDUE 2805946329172101`, and the CRT exponent was subsequently checked against `A`.

## Verification artifacts
- `prepare.log`: verified factorization and small-subgroup residues.
- `rho_result.log`: the large-prime residue.
- `rho_progress.log`: the verified rho iteration checkpoint.
- `final_result.txt`: saved plaintext verification output.
- `writeup.md`: records the flat solver command, exit status, residue/CRT checks, and plaintext fingerprint.
