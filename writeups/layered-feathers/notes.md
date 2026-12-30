# Layered Feathers — working notes

## Source material

- Handout: `chall.txt`, 416 bytes of ASCII text with no line terminator.
- Challenge page: **Layered Feathers**, crypto, 200 points, author **Burd**.
- Description: “Some feathers got lost in the sauce can you find them?”

## Observations

- The outer handout text is valid Base64.
- Base64 decoding produces 104 space-separated decimal values.
- Interpreting those values as ASCII codes produces 35 space-separated hexadecimal pairs.
- Removing the spaces and hex-decoding produces a 35-character printable ASCII string.
- Reversing a −3 letter Caesar shift and then applying ROT47 gives a consistent flag-shaped result.
- Re-encoding that result with the inverse operations reproduces the handout exactly.

## Dead end checked

- I considered Base85 for the 35-character result. The decoder rejected the leading `:` with `b85 error bad base85 character at position 0`, so that encoding was ruled out.

## Verification

- Solver command: `python3 solve.py chall.txt`.
- The solver writes only the decoded flag to stdout; diagnostics go to stderr.
