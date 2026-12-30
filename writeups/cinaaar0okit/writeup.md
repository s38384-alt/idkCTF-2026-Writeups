# CinaaaR0okit
**Category:** Forensics
**Points:** 200
**Author:** Yuu-chan · writeup by Zir (PJSEC)
**Tools:** python3, pytsk3 (tree extraction), readelf/objdump, plus the challenge's own `abyss_smb.ko` / `smbtool` binaries — run them, don't trust a reimplementation
**Original challenge description:** A compromised file server was snapshotted during an incident response. The attackers left behind a "kernel module" that doesn't quite behave like one, and the better part of their second stage vanished from the filesystem. What remains is a raw disk image.

## Challenge

A single 12,582,912-byte raw image of a small ext2 volume labelled `CINAA_ROOKIT` (4096-byte blocks, 3072 blocks, 2048 inodes, one block group). It is a believable-root file server snapshot: a fake kernel module under `/lib/modules`, an SMB config and rule set, rotated daemon logs, a boot image, files under `/root/.smbd` and `/opt/abyss/cache` — 123 files, so the whole tree can be read in one sitting. Neutrally observed: blocks 0–840 are allocated, 841–3071 are free, and blocks 841–862 are *not* zero, i.e. 22 free blocks carry data. Two binaries matter, `/lib/modules/6.1.0-abyss/kernel/fs/abyss_smb.ko` (16696 B, ELF64 with a `vermagic` string but no real module sections) and `/root/.smbd/smbtool` (16552 B); both are plain user-space programs and both run.

![](assets/cinaaar0okit_screenshot.png)

## What I tried

Deleted-file recovery first, since the brief says a second stage was wiped. It is truly gone: 1881 inodes are free but none carries a `dtime`, and no directory block still holds a deleted dirent — so the remnant had to be in unallocated block space.

Running the "module" as a program was the way in. `./abyss_smb.ko verbose` prints a `modinfo`-looking block plus three hex-encoded sentences; `./abyss_smb.ko runvm <code> <pin>` executes a 17-opcode VM and prints the emitted bytes as hex — a 1/6/4/3-byte instruction table, and the challenge's own oracles.

Then the long dead end that defined the rest: I assumed "stream" meant plain XOR. I enumerated every pin that makes the VM print the quoted seal — all 2^33 of them, since `seed_from_pin` is only invertible in the high dword — and tested `rules.dat XOR stream[4:]` for printability with early exit: plain `hits=0`, and `hits=0` again on the 939-byte `rules.d/*.rule` concatenation. Same sweep with "does the decrypted file decode as valid VM bytecode" as the oracle: `hits=0`. The rules have *two* layers; the hint says "stream **and position**" and I was only doing the stream.

The 32 × 64-byte binary lines scattered through `daemon.log.0..13` (counts 1,2,3,3,1,2,4,1,4,1,2,3,3,2) look exactly like a scattered second stage. Bait: a DFS over orderings constrained by VM decodability returns `solutions 0`, no `\x7fELF` at any offset, ascending concat hashes to `c1ebd52c551575eefa826ad361efc81b`. Same for the 8192-byte "ELF" in blocks 861–862 — magic and nothing else: patching `e_machine` to 0x3e gives `Number of program headers: 33952`. `/boot/vmlinuz-6.1.0-abyss` is four 64 KiB blocks repeated twice, zero strings.

One dead end worth recording: my `smbtool` shuffle was off by one (`r = s % i`, not `r = s % (i+1)`; loop `j = n-1 … 1`). Index 0 is never a swap target, so a 2-byte input comes back unchanged (`smbtool 1234 two.bin` → `00 01`) while my version always swapped it.

## Solution

### Stage 1 — read the attacker's own notes

Nothing in `/var/log` is encrypted. `kern.log` has the reference string; `bootkit.log` is 199 random bytes then plain ASCII status lines, which are the real task spec:

```
[OK] program scattered (md5: 37fd3ed14ad0e76d13e2789836969326)
[OK] key derivation: boot mirror ^ reference digest ^ conf cipher byte
[OK] self-check: a faithful machine prints this seal first: a3731847
[OK] rules sealed by stream and position
```

So confirmed: three ingredients, a 4-byte seal to validate the key, two layers on rules.

### Stage 2 — carve the survivor, learn the machine

Block 841 opens with 83 bytes then garbage. The md5 of exactly those 83 bytes is `37fd3ed14ad0e76d13e2789836969326` — the digest quoted in the log, so the carve is provably right. Disassembled, it is a keystream generator:

```
reg0 = rol(0xd2e8b506,9) * ror(0x9f3a71c4,13)
reg0 ^= 0x9e37ccbf ^ (xorshift(state) * 0x9e3779b1)
reg2 = rol(reg0 ^ 0xdf6169cd,17) * reg0 ^ 0xdaa6412e
reg3 = ror(reg0 ^ 0xb36214a0,11) * reg2 ^ 0xbf8d867c
reg2 ^= reg3 ^ (xorshift(...) * 0x9e3779b1)
emit reg2, 4        ; seal
emit reg2, 148      ; keystream
```

152 bytes out: 4 seal + 148 keystream, and `rules.dat` is exactly 148 bytes. Checkpoint: `runvm` matches my emulation bit-for-bit on seven pins, so the prefix is the seal and the rest is the stream.

### Stage 3 — the key is a join of three observables, not a secret

- **boot mirror** — the only non-zero bytes in the boot area, offset 0: `bc1c56e0f59ac372`
- **conf cipher byte** — `/etc/smb.conf` is single-byte XOR `0x42`: `port=41417 / iface=eth0 / seed=mirror`
- **reference digest** — the *reference is the program*, so its digest is the string in `bootkit.log`

The trap is the third: it is XORed as **ASCII hex**, so only the first eight characters matter, and the conf byte goes into all eight key bytes:

```python
digest = hashlib.md5(b"abyss-smb-incident-2026").hexdigest().encode()
pin = int.from_bytes(bytes(m ^ d ^ 0x42
                           for m, d in zip(img[0:8], digest[:8])), "big")
stream = vm_run(prog, seed_from_pin(pin))      # pin = 0x9f3a71c4d2e8b506
assert stream[:4].hex() == "a3731847"
```

`0x9f3a71c4d2e8b506` is literally the program's own two magic words (`0x9f3a71c4`, `0xd2e8b506`) glued together, and the self-check lands: seal `a3731847`. So the key is proven right *before* the rules are touched.

### Stage 4 — unseal: position first, then stream

`smb.conf` says `seed=mirror`, so the second layer is `smbtool` on the same pin; XOR in the unshuffled domain, reversed direction:

```python
pos = smbtool -r <pin> rules.dat          # Fisher-Yates unshuffle, reversed direction
pt  = bytes(pos[i] ^ stream[4 + i] for i in range(len(ct)))   # 148 B, no cycling
```

Readable ASCII, no residue. The `?`/`.` runs are literal bytes in the plaintext, not decryption errors — the seal pins the key, and all 2^33 other candidates gave garbage. `rules.bak` / `rules.old` decrypt to noise: decoys.

### Solver and verification

`solve.py` is self-contained: it parses ext2 itself, reads the config, both logs and `rules.dat` from the image, carves the 83-byte program out of the free block by md5, and derives everything at runtime. From the repo root, image as the only argument:

```
$ python3 solve.py challenge.img > flag.txt
[*] boot mirror                    = bc1c56e0f59ac372
[*] reference digest               = 37fd3ed14ad0e76d13e2789836969326
[*] program carved                 = 83 bytes @ free block 841
[*] seal                           = a3731847 (expected a3731847)
```

stdout is the flag only, seven diagnostic lines go to stderr, exit 0. Decoded output is 148 bytes, sha256 `307dd1455d6201b82a233c9d5f1bcfb22f384186a98d0bad7e73ac66387bd965`.

## Why it worked

- **The challenge ships its own oracles.** `runvm`/`smbtool` let me falsify a wrong VM or permutation model in seconds instead of shipwrecking a 2^31 brute force on a bug — which I had already done once.
- **A sharp self-check beats brute force.** The 4-byte seal turned a 2^64 search into one candidate plus one assertion, and it fired first try once the digest was ASCII.
- **"Reference" pointed at the handout, not the story.** The log's digest is the md5 of the 83-byte program, so the key material was already in my hands.
- **Two layers, one key.** Position and stream share a pin; single-layer sweeps failing was itself the evidence a second layer existed.

## Flag

```flag
idk{f0r3ns1cs_r3v_c1naaa_r00k1t??????????????????????????????????..................................................lol_easy????????????????????????}
```
