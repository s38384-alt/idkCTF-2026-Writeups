# esrever
**Category:** crypto  
**Points:** 100  
**Author:** pork_roast/Highest-Climber · writeup by Zir (PJSEC)  
**Tools:** Python 3, text reversal, Atbash, SHA-256  
**Original challenge description:** .desrever fo dnik siht ton tub ,desrever s'tI

## Challenge

The handout contained a 64-character ASCII ciphertext. The task was to recover the flag from the ciphertext.

| File | Size | Observable contents |
| --- | ---: | --- |
| `ciphertext.txt` | 65 bytes | 64 ASCII characters plus a trailing newline |

![](assets/esrever_screenshot.png)

## What I tried

I first read the attachment and reversed the description. That gave a useful clue about the kind of reversal involved.

I then tested ordinary whole-string reversal. The result began with a closing brace and ended with an opening brace and `pwr`, rather than restoring a flag wrapper:

```text
}24703y17xuw002y384837u3yzy9vzuy57u3uvw0uy_z_0G_a_wm4_A_0g_Z{pwr
```

That ruled out reversing the complete ciphertext as the decryption step.

The next check was to reverse the alphabet instead of the character positions. This produced a coherent flag wrapper and readable text, so I kept that transformation and verified it rather than trying more encoding guesses.

## Solution

### Stage 1 — Read the reversed clue

```python
description = ".desrever fo dnik siht ton tub ,desrever s'tI"
print(description[::-1])
```

Output:

```text
It's reversed, but not this kind of reversed.
```

So the clue pointed to a reversal of the alphabet, not a reversal of the whole string.

### Stage 2 — Apply Atbash

Atbash maps each letter to the letter at the opposite end of the alphabet while preserving case, digits, and punctuation.

```python
def atbash(c):
    if "a" <= c <= "z":
        return chr(ord("a") + ord("z") - ord(c))
    if "A" <= c <= "Z":
        return chr(ord("A") + ord("Z") - ord(c))
    return c

flag = "".join(atbash(c) for c in ciphertext)
```

That confirmed a coherent flag candidate and exposed the readable phrase in its body.

### Stage 3 — Check the transformation

```python
assert "".join(atbash(c) for c in flag) == ciphertext
```

So the transformation round-tripped exactly to the supplied ciphertext.

### Solver and verification

From the workspace root, I ran:

```bash
python3 solve.py ciphertext.txt
```

The argument order was the solver script followed by the handout path. Standard output contained only the flag and was not duplicated here. Standard error contained the verification details:

```text
decoded length: 64
sha256: e86bc8bc16c79203046fa2b4fc3ff181b2023e3979ae106c9993909463772cba
round trip: ok
```

The command exited with status 0.

## Why it worked

- Reversing the description exposed the distinction between string order and alphabet order.
- Atbash preserved the flag wrapper, case, digits, and punctuation while making the body readable.
- The round-trip check confirmed that the transformation was consistent with the original attachment.

## Flag

```flag
idk{A_t0_Z_4nd_z_T0_a_bf0def3f75bfae9bab3f738483b200dfc71b30742}
```
