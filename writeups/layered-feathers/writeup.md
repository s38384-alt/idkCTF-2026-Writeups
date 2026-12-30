# Layered Feathers
**Category:** Crypto  
**Points:** 200  
**Author:** Burd · writeup by Zir (PJSEC)  
**Tools:** Python 3, Base64, decimal ASCII, hexadecimal, Caesar shift, ROT47  
**Original challenge description:** Some feathers got lost in the sauce can you find them?

## Challenge

I was given one encoded text handout and had to recover the hidden flag. The page supplied the handout but no key or solver. I treated the file as a layered decoding problem and checked each representation before trying character ciphers.

| Item | Observable contents |
| --- | --- |
| Handout | `chall.txt`, 416 bytes of ASCII text |
| Page material | Challenge title, points, author, description, and handout link |

![challenge page](assets/layered_feathers_screenshot.png)

## What I tried

I first checked the outer text as Base64. Decoding it produced a space-separated decimal list rather than another Base64 string, so I checked those values as ASCII codes next. **So the outer layer was Base64.**

The decimal values became 35 hexadecimal pairs. After removing the spaces and hex-decoding them, I obtained a 35-character printable string. **That confirmed the next layer was hexadecimal.**

I also tested whether that string was Base85. The decoder returned `b85 error bad base85 character at position 0`, ruling out that encoding. **So I moved on to character-cipher analysis.**

## Solution

### Stage 1 — Peel the encoding layers

The first three steps are direct decoding; no key is needed.

```python
raw = open("uploads/chall.txt").read().strip()
decimal = base64.b64decode(raw).decode()
pairs = "".join(chr(int(x)) for x in decimal.split())
hex_text = "".join(pairs.split())
layer = bytes.fromhex(hex_text).decode()
```

The resulting string is 35 printable ASCII characters. **So the encoding layers reduce to the text that still needs cipher decoding.**

### Stage 2 — Reverse the character ciphers

I reversed a −3 shift on ASCII letters, leaving digits and punctuation unchanged, and then applied ROT47 to printable ASCII.

```python
layer = caesar(layer, -3)
decoded = rot47(layer)
assert len(decoded) == 35
```

I then re-encoded the decoded text with the inverse operations. The result matched the original handout byte-for-byte. **That confirmed both the cipher order and the shifts.**

### Solver and verification

From the workspace root, I ran:

```console
python3 solve.py chall.txt
```

The argument order is the script followed by the handout path. `solve.py` writes only the decoded flag to stdout; diagnostics go to stderr. The verification run reported `decoded_length=35` and `roundtrip=ok`, with exit status 0. Stdout contained one line and a trailing newline. The decoded value is 35 bytes, and its SHA-256 fingerprint without that newline is `9b6721cac9800cf2b79e926c4bc6fce29f5f832f4e2542de8628834d6ab9b7c8`.

## Why it worked

- The outer Base64, decimal ASCII, and hexadecimal representations each decoded cleanly, establishing the encoding order.
- The remaining text was not another Base85 layer; the character-cipher checkpoints explained its punctuation and letter patterns.
- The exact re-encoding round trip confirmed that the recovered text was consistent with the supplied handout.

## Flag

```flag
idk{b1rd0f@_f3ather_f1ock_together}
```
