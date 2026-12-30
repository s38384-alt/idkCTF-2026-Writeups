# esrever

## Initial data

- **Challenge:** `esrever`
- **Category:** crypto
- **Points:** 100
- **Author:** `pork_roast/Highest-Climber`
- **Solve count shown in the supplied screenshot:** 315
- **Handout:** `ciphertext.txt`
- **Screenshot:** `esrever_screenshot.png`
- **Original description:** `.desrever fo dnik siht ton tub ,desrever s'tI`

The ciphertext is 64 ASCII characters plus a trailing newline:

```text
rwp{Z_g0_A_4mw_a_G0_z_yu0wvu3u75yuzv9yzy3u738483y200wux71y30742}
```

## Observations

Reversing the description produces:

```text
It's reversed, but not this kind of reversed.
```

This indicates that the relevant reversal concerns alphabet order rather than the order of all characters in the ciphertext.

## Dead end

**Hypothesis:** reverse the entire ciphertext.

**Operation:** `s[::-1]`

**Output:**

```text
}24703y17xuw002y384837u3yzy9vzuy57u3uvw0uy_z_0G_a_wm4_A_0g_Z{pwr
```

The output has the wrong wrapper and does not restore a readable flag. Whole-string reversal was therefore ruled out as the decryption step.

## Established transformation

The established transformation is Atbash: each letter is mapped to the opposite letter in the alphabet, preserving case, digits, and punctuation.

```python
def atbash(c):
    if "a" <= c <= "z":
        return chr(ord("a") + ord("z") - ord(c))
    if "A" <= c <= "Z":
        return chr(ord("A") + ord("Z") - ord(c))
    return c

flag = "".join(atbash(c) for c in ciphertext)
```

Applying this transformation to the supplied ciphertext produces a coherent flag wrapper and readable body text.

## Verification

The verification command was:

```bash
python3 solve.py ciphertext.txt
```

It exited with status 0. Standard output contained the flag; standard error contained:

```text
decoded length: 64
sha256: e86bc8bc16c79203046fa2b4fc3ff181b2023e3979ae106c9993909463772cba
round trip: ok
```

The round trip reapplied Atbash to the result and matched the original ciphertext.

## Flag

```flag
idk{A_t0_Z_4nd_z_T0_a_bf0def3f75bfae9bab3f738483b200dfc71b30742}
```
