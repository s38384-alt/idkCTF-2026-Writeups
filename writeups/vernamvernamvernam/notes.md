# vernamvernamvernam — notes

## Initial data

- Challenge: `vernamvernamvernam`
- Points: 200
- Created by: pork_roast/Highest-Climber
- Handout files:
  - `ciphertext1.bin` — 505 bytes
  - `ciphertext2.bin` — 501 bytes
  - `ciphertext3.bin` — 488 bytes
- Handout SHA-256:
  - `ciphertext1.bin`: `47c33c53cf84fc66198ea087b0abddc62b5ae6f77a12a6e06dd6c65607d29fb2`
  - `ciphertext2.bin`: `068a5f8916d9738336ddf2bb624a6313883e39b1e1bf3f2ae421783fe7a2a5fe`
  - `ciphertext3.bin`: `768ea0a6b8d5b46724b852b6ad6370eb0f0a6e21a02fa3fbd51e07090c223729`

Description from the challenge page:

> I was told the Vernam Cipher is impossible to break.
> My random number generator takes too long to generate the key though, so I just reused it. No big deal, right?

## First checks

```text
505 ciphertext1.bin
501 ciphertext2.bin
488 ciphertext3.bin
```

Then I XORed every pair of ciphertexts at the same offsets:

```python
c1_xor_c2 = bytes(a ^ b for a, b in zip(c1, c2))
c1_xor_c3 = bytes(a ^ b for a, b in zip(c1, c3))
c2_xor_c3 = bytes(a ^ b for a, b in zip(c2, c3))
```

Observations:

- The three files have different lengths but align at offset 0.
- Pairwise XORs are mostly small values, consistent with aligned ASCII plaintexts under the same keystream.
- `c2_xor_c3` starts with `00 00 00 00`, so messages 2 and 3 share their first four plaintext bytes.
- There are also short identical runs later, e.g. a longer messages-1/3 run, which pointed to common English fragments at the same offsets.

That confirmed the messages were aligned under a reused keystream, so key bytes cancel in pairwise XORs.

## Dead ends

### Forcing a common opening onto message 1

Hypothesis: message 1 might start with `The `.

Evidence: applying that guess through `C1 ^ C2` gave the other
messages starting with `Unl`; trying `Unlikely` on message 2 gave
message 1 starting `The se/a`.

Ruled out: that assignment of opening words to messages.
So I stopped forcing openings and scored all three texts together.

### Coordinate-wise language scoring

Hypothesis: improving one key byte at a time against all three
plaintexts at once would settle the exact keystream.

Decisive output fragment:

```text
unlike mone encry sked met pree ple one-time pad (HIG) prod des perfect s se cy
```

Ruled out: the result was only a local optimum. Word shapes kept
breaking in the middle, so this was not the exact keystream.
So I kept only the topic/alignment hint from that run.

### Beam search treating the message 3 tail as prose

A left-to-right beam search over the three aligned texts recovered
the openings much better and reached the message 3 phrase ending
`... decrypt this flag: `.

Decisive damage after that point:

```text
key thnuumn:A maisivink dirivesublin
```

Ruled out: treating the message 3 tail as English prose. The English
scoring invented filler there and damaged messages 1 and 2.
So I marked offset `424`, just after `flag: `, as the start of the
non-prose tail to extract.

### Beam search scoring only messages 1 and 2 in the tail

Hypothesis: ignoring message 3 from offset `424` onward would let
messages 1 and 2 settle their tails cleanly.

Decisive output fragment:

```text
such al mont ed adismits or exclusive OF (V)
```

Ruled out: the beam still lost the tail at a word junction, even
though regular English fits both messages there. So I switched to
manual crib dragging for the tail, using the beam skeleton as a hint.

## Turning points

- Beam scoring recovered the three openings: message 1 about
  encryption methods / perfect secrecy, message 2 about the
  requirements for a one-time pad, and message 3 about its history.
- Coupled-error cross-checks fixed remaining wrong letters:
  guessing `1882` in message 3 completed `methods` in message 1
  and `pad` in message 2; guessing `Mauborgne` in message 3
  completed `communicating` in message 1 and `satisfied` in message 2.
- That confirmed a guessed word is only trusted when the other
  messages become correct English at the same offsets.
- The message 3 prose ends at `... decrypt this flag: `, so offset
  `424` is where the final token starts.

## Tail crib

Message 1 skeleton after `... element of the key ` suggested
`through a mathematical operation, such as modular addition or
exclusive OR (XOR).`

Deriving the keystream from that message 1 tail and applying it to
message 2 gave complete English:

```text
ibuting and storing large quantities of random keys limits its practical use.
```

That confirmed the crib: a wrong message 1 guess would garble
message 2 at the same positions, but message 2 is perfect here.
So the same keystream segment decrypts message 3 from offset `424`.

## Verification

Final solver command:

```bash
python3 solve.py ciphertext1.bin ciphertext2.bin ciphertext3.bin
```

Roles:

- stdout: only the decoded message 3 tail, one line.
- stderr: stage logs, lengths, crib check, and fingerprint.

Trimmed stderr:

```text
lengths: ciphertext1=505 ciphertext2=501 ciphertext3=488
crib check: derived message 2 tail matches expected English
decoded: message3 tail length=64 sha256=148c92a046269eb9d6dc8843be0bb27046ccce07c10004acd5a5dcc1c100b595
```

That confirmed the rerun is consistent: handout lengths match the
files, the message 2 crib check passes, and the decoded tail has
length 64 with the fingerprint above. The decoded value itself is
recorded in `writeup.md`.
