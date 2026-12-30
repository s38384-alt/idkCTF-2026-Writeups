# notes — CinaaaR0okit (idkCTF, 200 pts, Yuu-chan)

Session log, in order. No clock times recorded, only sequence.

## 0. Initial data

- Handout: one file, `challenge.img`
- size 12582912 bytes, md5 `89394e5f4e5b8915c35b1bf2df80af2c`
- `file` says: Linux rev 1.0 ext2 filesystem data, blocksize=4096, "CINAA_ROOKIT"
- 3072 blocks of 4096 B, 2048 inodes, 1 block group, inode table at block 4
- allocated inodes 1–167 → 123 files extracted to `root/`
- allocation: blocks 0–840 in use; 841–3071 free, but only 841–862 are non-zero
- `free.bin` = image blocks 841..862 (90112 B) for offline carving

## 1. First checks on the tree

- nothing deleted recoverable: bitmap says 2231 free blocks, 1881 free inodes,
  no `dtime` on any inode, no deleted dirent left in any directory block
- `root/lib/modules/6.1.0-abyss/kernel/fs/abyss_smb.ko` (16696 B) — ELF64 PIE + fake
  `vermagic=6.1.0-abyss`; runs fine as a normal user program:
  - `./abyss_smb.ko verbose` → prints `id` fields, then three hex-encoded sentences
    ("The boot sector holds a mirror of the last nine logs", "hidden port is not hidden",
    "the module runs on a little machine of its own")
  - `./abyss_smb.ko runvm <codefile> <pin>` → runs a 17-opcode VM and prints the
    emitted bytes as hex
- `root/var/log/kern.log` (618 B, plain text) → `abyss_smb: incident reference:
  abyss-smb-incident-2026`, `probe channel opened on 0.0.0.0:41417`,
  `anti-forensic wipe (dirent+inode) done for stage2 program`
- `root/var/log/bootkit.log` (540 B): 199 random bytes then plain ASCII notes —
  - `[OK] program scattered (md5: 37fd3ed14ad0e76d13e2789836969326)`
  - `[OK] probe channel active on 0.0.0.0:41417`
  - `[OK] key derivation: boot mirror ^ reference digest ^ conf cipher byte`
  - `[OK] key material mirrored at first block`
  - `[OK] self-check: a faithful machine prints this seal first: a3731847`
  - `[OK] rules sealed by stream and position`
- `root/etc/smb.conf` (34 B) → single-byte XOR `0x42`:
  `port=41417 / iface=eth0 / seed=mirror`
- image offset 0..7 = `bc1c56e0f59ac372` (only non-zero bytes in the 1024 B boot area)

## 2. What the free space actually contained

- block 841 offset 0: 83 bytes, then garbage. md5 of those 83 bytes =
  `37fd3ed14ad0e76d13e2789836969326` → this is the "program" from bootkit.log
- block 842: only 2 non-zero bytes (`49 03` = 841 little-endian)
- blocks 843–860: 73728 B of high-entropy filler
- blocks 861–862: 8192 B starting with `7f 45 4c 46 02 01 01 00` → but everything after
  byte 16 is noise; after patching `e_machine` to 0x3e: `readelf` reports
  "Number of program headers: 33952", entry 0x34b611a13b19c2c3 → fake header
- `root/boot/vmlinuz-6.1.0-abyss` (524288 B) = four 64 KiB blocks repeated twice,
  no strings at all → filler

## 3. The 83-byte program

Disassembly (opcode table at .ko offset 0x2004):

```
reg0 = 0xd2e8b506 ; reg1 = 0x9f3a71c4
reg0 = rol(reg0,9) * ror(reg1,13)
reg0 ^= 0x9e37ccbf ^ (xorshift(state) * 0x9e3779b1)
reg2 = rol(reg0 ^ 0xdf6169cd, 17) * reg0 ^ 0xdaa6412e
reg3 = ror(reg0 ^ 0xb36214a0, 11) * reg2 ^ 0xbf8d867c
reg2 ^= reg3 ^ (xorshift(...) * 0x9e3779b1)
emit reg2, 4        ; the "seal"
emit reg2, 148      ; keystream
halt
```

- emit rule (write it down once): `state=xorshift32(state);
  key=(key<<((i&5)+3))^(key>>(i&7)); key^=state; out+=key>>24`
- `seed_from_pin(p) = ((lo<<16) ^ hi ^ lo ^ (lo>>11) ^ (hi>>16)) | 1`
  with lo = p & 0xffffffff, hi = p >> 32
- model checked bit-exactly against `runvm` output on 7 different pins → 152 bytes,
  so 4 seal + 148 keystream, and `rules.dat` is 148 bytes → obvious pairing

## 4. Dead ends (each one is a real run, not a guess)

- Tried to read the rules as plain XOR with the keystream for every pin that produces
  the seal: swept all 2^33 seal-consistent pins (low dword even + inverted-high
  chase), printable check with early exit → `hits=0`. Same for the 939-byte
  concatenation of `rules.d/*.rule` → `hits=0 n=939`. So rules are not "XOR only".
- Tried rules as bytecode: for every seal-consistent pin, does `rules.dat^ks[4:]`
  decode as valid VM code? → `hits=0`.
- Tried the 32 × 64-byte binary lines scattered in `daemon.log.0..13` (counts
  1,2,3,3,1,2,4,1,4,1,2,3,3,2) as the vanished second stage: DFS over permutations
  constrained by VM decoding → `solutions 0`; ascending concat md5
  `c1ebd52c551575eefa826ad361efc81b`; no `\x7fELF`/`MZ` at any offset of the blob.
- Tried to solve `smbtool`'s shuffle from disassembly and got it wrong the first time
  (`r = s % i` instead of `r = s % (i+1)`, i.e. loop `j=n-1..1`). Oracle caught it:
  a 2-byte file through `smbtool 1234 two.bin` comes back `00 01` unchanged.
- Tried brute-forcing the smbtool seed (all 2^31 odd seeds) with the seal-derived
  stream in all 8 combinations of direction × xor-order × stream offset → `hits=0`
  (that run is what proved the stream and the position must share one pin).
- Single-byte-XOR sweep over every small file: `policy-*.conf`, `hosts.0..3`,
  `fstab`, `shadow`, `grub.cfg`, `kern.log` all decode at key 0x01/0x03 → decoy text
  (`key=AQDf9x8IuU6f9` in policy-07/11 is the only interesting-looking one, no use).
- `rules.bak`, `rules.old` (both 148 B) are noise under the same recipe → decoys.

## 5. The actual derivation

The digest in bootkit.log is the md5 of the *program itself* (83 bytes) — so "reference
digest" is that hex string, and it is XORed as ASCII:

```
mirror  = img[0:8]                      bc1c56e0f59ac372
digest  = md5("abyss-smb-incident-2026").hexdigest().encode()[:8]   -> b"adefe046"
conf    = 0x42
pin     = int.from_bytes(bytes(m ^ d ^ 0x42 for m,d in zip(mirror,digest)), 'big')
        = 0x9f3a71c4d2e8b506
```

- sanity: that pin is exactly the program's two magic words 0x9f3a71c4 / 0xd2e8b506
- `seed_from_pin(pin) = 0xf8ce06ef`; `runvm prog 9f3a71c4d2e8b506` prints
  `a3731847…` → matches the bootkit.log self-check exactly

## 6. Unseal

```
pos = smbtool -r <pin> rules.dat        # permutation, reversed direction
pt  = pos XOR stream[4:152]             # 148 bytes, no cycling needed
```

→ `idk{f0r3ns1cs_r3v_c1naaa_r00k1t` + 34 `?` + 50 `.` + `lol_easy` + 24 `?` + `}`

The `?`/`.` runs are literal bytes in the plaintext (148 total), not artifacts: the
whole file decrypts byte-exact with no leftover garbage, and the seal check pins the
key uniquely.

## 7. Verification

- `python3 solve.py challenge.img` (self-contained: parses ext2 itself, carves the
  program by md5 out of the free block, no extra files needed)
- stdout = flag only, stderr = 7 diagnostic lines, exit 0
- decoded length 148 bytes, sha256 `307dd1455d6201b82a233c9d5f1bcfb22f384186a98d0bad7e73ac66387bd965`
- all four intermediate values reproduced: conf key 0x42, mirror bc1c56e0f59ac372,
  ref abyss-smb-incident-2026, digest 37fd3ed1…, carve "83 bytes @ free block 841"
