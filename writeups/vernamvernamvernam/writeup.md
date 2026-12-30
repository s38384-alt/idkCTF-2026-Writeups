# vernamvernamvernam
**Category:** crypto
**Points:** 200
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)
**Tools:** Python 3 (standard library), `unzip`, custom XOR and language-scoring scripts
**Original challenge description:**
> I was told the Vernam Cipher is impossible to break. My random number generator takes too long to generate the key though, so I just reused it. No big deal, right?

## Challenge

I was given three binary ciphertext files from a Vernam-cipher challenge.
The useful first observation is structural: three aligned files of different lengths, all looking like encrypted bytes rather than text. That told me the work would be in relationships between the files, not in inspecting one file on its own.

| File | Size | Observable contents |
| --- | ---: | --- |
| `ciphertext1.bin` | 505 bytes | binary data |
| `ciphertext2.bin` | 501 bytes | binary data |
| `ciphertext3.bin` | 488 bytes | binary data |

![vernamvernamvernam challenge page](assets/vernamvernamvernam_screenshot.png)

## What I tried

First I listed the files and XORed every pair at the same offsets.
The XORs were mostly small values, as expected for aligned ASCII plaintexts, and `C2 ^ C3` starts with four zero bytes. So the three messages appeared to start at the same keystream position, with different English text underneath.
That confirmed the alignment assumption before I guessed any words.

My first crib guess was to force a common opening onto message 1.
Assuming message 1 starts with `The ` made messages 2 and 3 start with `Unl`,
and trying `Unlikely` for message 2 gave message 1 as `The se/a`.
That ruled out that assignment of words to messages.
So I stopped forcing openings and scored all three texts together.

Next I tried coordinate-wise language scoring, changing one key byte at a
time to improve the three plaintexts together.
It produced recognisable fragments, for example:
`unlike mone encry sked met pree ple one-time pad (HIG) prod des perfect s se cy`.
That ruled the result out as an exact keystream, because word shapes kept
breaking in the middle.
So I kept only the topic and alignment hint from that run.

A left-to-right beam search over the three aligned texts worked much better
for the openings and reached, in message 3, `... decrypt this flag: `.
After that point the same English scoring started producing prose-like filler
in message 3 and damaged the other tails, e.g. `key thnuumn:A maisivink dirivesublin`.
That ruled out treating the message 3 tail as English prose.
So I marked byte offset `424`, just after `flag: `, as the start of a non-prose
tail whose keystream had to come from messages 1 and 2.

I then reran the beam search while ignoring message 3 from offset `424`,
scoring only messages 1 and 2 there.
It still lost the tail, producing `such al mont ed adismits or exclusive OF (V)`.
That ruled out the beam result for the tail, even though a regular English
sentence fits both messages at those offsets.
So I switched to manual crib dragging for the tail, using the beam skeleton
only as a hint.

## Solution

### Stage 1 — XOR cancels the reused key

A Vernam key only gives perfect secrecy when the keystream is random, as
long as the message, and used once. Here the same keystream was reused at
the same offsets, so the key cancels in every pair:

```python
c1_xor_c2 = bytes(a ^ b for a, b in zip(c1, c2))  # plaintext1 ^ plaintext2
c1_xor_c3 = bytes(a ^ b for a, b in zip(c1, c3))  # plaintext1 ^ plaintext3
c2_xor_c3 = bytes(a ^ b for a, b in zip(c2, c3))  # plaintext2 ^ plaintext3
```

So I did not need the original key; I needed enough correct plaintext in one
message to reconstruct keystream bytes for that segment.

### Stage 2 — Recover the openings and locate the tail

Scoring the three aligned texts together recovered the openings: message 1
is about unlike most encryption methods and perfect secrecy, message 2
states the requirements for a one-time pad, and message 3 starts with its
history. Cross-checking coupled words fixed the remaining beam errors; for
example, guessing `1882` in message 3 completed `methods` in message 1 and
`pad` in message 2 through the XORs.
That confirmed the openings were consistent across all three files.
So the prose in message 3 ends at `... decrypt this flag: `, and the bytes
from offset `424` are the part to extract.

### Stage 3 — Crib-drag the message 1 tail and verify on message 2

At the tail, message 1 had the skeleton "... element of the key " followed by
a mathematical-operation phrase, while message 2 had "... securely distrib..."
at the same offsets. Completing message 1 as a sentence and XORing it with
the other files is the core of the final solver:

```python
TAIL_OFFSET = 424
p1_tail = b"through a mathematical operation, such as modular addition or exclusive OR (XOR)."
key_tail = bytes(c1[TAIL_OFFSET + i] ^ b for i, b in enumerate(p1_tail))
p2_tail = bytes(c ^ k for c, k in zip(c2[TAIL_OFFSET:], key_tail))
p3_tail = bytes(c ^ k for c, k in zip(c3[TAIL_OFFSET:], key_tail))
assert p2_tail.startswith(b"ibuting and storing large quantities of random keys")
print(p3_tail.decode())
```

The derived message 2 tail is complete English:
`ibuting and storing large quantities of random keys limits its practical use.`
That confirmed the crib, because a wrong guess in message 1 would garble
message 2 at the same positions.
So the message 1 tail exposes the reused keystream from offset `424`.

### Stage 4 — Apply the same keystream to message 3

Messages 1 and 2 continue as prose over exactly the offsets where message 3 has switched to its final token. Because the pad was reused at those same offsets, the `key_tail` recovered in Stage 3 decrypts message 3 directly. The derived tail has length `64`, opens with three letters and `{`, and ends with `}`.
So the extraction is complete once the Stage 3 crib checks out on message 2.

### Solver and verification

Exact command, in argument order `ciphertext1`, `ciphertext2`, `ciphertext3`:

```bash
python3 solve.py ciphertext1.bin ciphertext2.bin ciphertext3.bin
```

Stdout carries only the flag, one line. Stderr carries the stage logs.
Trimmed decisive lines:

```text
lengths: ciphertext1=505 ciphertext2=501 ciphertext3=488
crib check: derived message 2 tail matches expected English
decoded: message3 tail length=64 sha256=148c92a046269eb9d6dc8843be0bb27046ccce07c10004acd5a5dcc1c100b595
```

That confirmed the rerun is consistent: handout lengths match, the message 2 crib check passes, and the decoded tail has the expected length/fingerprint.

## Why it worked

- Reuse makes the key cancel: `C1 ^ C2 = P1 ^ P2`, so the ciphertexts already contain combined plaintext.
- Three aligned English messages constrain each key byte three ways at once, which is why scoring recovered the openings.
- Message 3 switches to its token at offset `424`, while messages 1 and 2 remain prose there, so their plaintext exposes the keystream where it is needed.
- The tail crib is validated cross-message: it is accepted only because message 2 becomes perfect English under the same key.

## Flag

```flag
idk{y0U_mU57_bE_a_m4G1c14n!_64338b18f209d89603607deeab0020ea894}
```
