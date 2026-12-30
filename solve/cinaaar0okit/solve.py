#!/usr/bin/env python3
"""CinaaaR0okit solver: raw disk image -> flag.

usage: python3 solve.py challenge.img
  stdout : the flag, nothing else
  stderr : progress / diagnostics
"""
import hashlib
import struct
import sys

M32 = 0xFFFFFFFF


# ----------------------------------------------------------------- ext2 --
class Ext2:
    def __init__(self, path):
        self.img = open(path, "rb").read()
        sb = self.img[1024:2048]
        self.block_size = 1024 << struct.unpack("<I", sb[24:28])[0]
        self.first_data_block = struct.unpack("<I", sb[20:24])[0]
        self.inodes_per_group = struct.unpack("<I", sb[40:44])[0]
        self.inode_size = struct.unpack("<H", sb[88:90])[0] or 128
        self.gd = (self.first_data_block + 1) * self.block_size

    def block(self, n, count=1):
        off = n * self.block_size
        return self.img[off:off + count * self.block_size]

    def inode(self, ino):
        grp, idx = divmod(ino - 1, self.inodes_per_group)
        table = struct.unpack("<I", self.img[self.gd + grp * 32 + 8:self.gd + grp * 32 + 12])[0]
        off = table * self.block_size + idx * self.inode_size
        raw = self.img[off:off + self.inode_size]
        return struct.unpack("<H", raw[0:2])[0], struct.unpack("<I", raw[4:8])[0], \
            struct.unpack("<15I", raw[40:100])

    def read(self, ino):
        mode, size, blk = self.inode(ino)
        out = b""
        for b in blk[:12]:                       # 12 direct pointers are enough here
            if not b:
                break
            out += self.block(b)
        return out[:size]

    def lookup(self, path):
        ino = 2
        for part in [p for p in path.split("/") if p]:
            data = self.read(ino)
            pos, found = 0, None
            while pos < len(data):
                n_ino, rec, nlen = struct.unpack("<IHB", data[pos:pos + 7])
                name = data[pos + 8:pos + 8 + nlen]
                if name == part.encode():
                    found = n_ino
                    break
                if rec == 0:
                    break
                pos += rec
            if found is None:
                raise KeyError(path)
            ino = found
        return ino

    def free_blocks(self):
        bm = struct.unpack("<I", self.img[self.gd:self.gd + 4])[0]
        total = len(self.img) // self.block_size
        bitmap = self.block(bm)
        free = []
        for n in range(self.first_data_block, total):
            if not (bitmap[n // 8] >> (n % 8)) & 1:
                free.append(n)                   # ext2: bit 1 == in use
        return free


# ------------------------------------------------------------- the VM ----
LEN = {0x00: 1, 0x01: 6, 0x02: 4, 0x03: 3, 0x04: 3, 0x05: 3, 0x06: 3, 0x07: 3,
       0x08: 3, 0x09: 3, 0x0A: 3, 0x0B: 3, 0x0C: 3, 0x0D: 6, 0x0E: 1, 0x0F: 1,
       0x10: 2}


def xorshift(x):
    x ^= (x << 13) & M32
    x ^= x >> 17
    x ^= (x << 5) & M32
    return x & M32


def seed_from_pin(pin):
    lo, hi = pin & M32, (pin >> 32) & M32
    return ((lo << 16) ^ hi ^ lo ^ (lo >> 11) ^ (hi >> 16)) & M32 | 1


def vm_run(code, state0):
    """Run the little machine; returns the emitted byte stream."""
    reg = [0] * 4
    state, out, pc = state0, bytearray(), 0
    rol = lambda v, n: ((v << (n & 31)) | (v >> (32 - (n & 31)))) & M32
    ror = lambda v, n: ((v >> (n & 31)) | (v << (32 - (n & 31)))) & M32
    while pc < len(code):
        op, a = code[pc], code[pc + 1] if pc + 1 < len(code) else 0
        if op == 0x00:
            break
        if op in (0x01, 0x0D):
            reg[a] ^= struct.unpack("<I", code[pc + 2:pc + 6])[0]
        elif op == 0x02:
            reg[a] = struct.unpack("<H", code[pc + 2:pc + 4])[0]
        elif op == 0x03:
            reg[a] = code[pc + 2]
        elif op == 0x04:
            reg[a] ^= reg[code[pc + 2]]
        elif op == 0x05:
            reg[a] = (reg[a] + reg[code[pc + 2]]) & M32
        elif op == 0x06:
            reg[a] = rol(reg[a], code[pc + 2])
        elif op == 0x07:
            reg[a] = ror(reg[a], code[pc + 2])
        elif op == 0x08:
            reg[a] = reg[code[pc + 2]]
        elif op == 0x09:                          # emit n bytes
            key, n = reg[a], code[pc + 2]
            for i in range(n):
                state = xorshift(state)
                key = ((key << ((i & 5) + 3)) ^ (key >> (i & 7))) & M32
                key ^= state
                out.append((key >> 24) & 0xFF)
        elif op == 0x0A:
            reg[a] = (reg[a] - reg[code[pc + 2]]) & M32
        elif op == 0x0B:
            reg[a] = (reg[a] * reg[code[pc + 2]]) & M32
        elif op == 0x0C:
            reg[a], reg[code[pc + 2]] = reg[code[pc + 2]], reg[a]
        elif op == 0x10:                          # reg ^= xorshift(state)*golden
            state = xorshift(state)
            reg[a] ^= (state * 0x9E3779B1) & M32
        else:
            raise ValueError("bad opcode %02x at %d" % (op, pc))
        pc += LEN[op]
    return bytes(out)


# --------------------------------------------------- smbtool (position) --
def perm_for(pin, n):
    seed = ((pin >> 3) ^ 0x9E3779B9) & M32 | 1
    perm = list(range(n))
    for j in range(n - 1, 0, -1):
        for _ in range(8):
            e = (seed >> 2) ^ (seed >> 3) ^ seed ^ (seed >> 5)
            seed = ((seed >> 1) | ((e & M32) << 31)) & M32
        r = seed % (j + 1)
        perm[j], perm[r] = perm[r], perm[j]
    return perm


def unscramble(data, pin):
    perm = perm_for(pin, len(data))                # smbtool -r
    out = bytearray(len(data))
    for i in range(len(data)):
        out[perm[i]] = data[i]
    return bytes(out)


# ------------------------------------------------------------------------
def log(*a):
    print(*a, file=sys.stderr)


def main(path):
    fs = Ext2(path)

    conf = fs.read(fs.lookup("/etc/smb.conf"))
    conf_byte = next(k for k in range(1, 256)
                     if b"port=" in bytes(c ^ k for c in conf))
    log("[*] /etc/smb.conf single-byte XOR key = 0x%02x" % conf_byte)

    mirror = fs.img[0:8]
    log("[*] boot mirror                    =", mirror.hex())

    kern = fs.read(fs.lookup("/var/log/kern.log"))
    ref = kern.split(b"incident reference: ")[1].split(b"\n")[0]
    log("[*] reference string               =", ref.decode())

    bootlog = fs.read(fs.lookup("/var/log/bootkit.log"))
    want = bootlog.split(b"md5: ")[1][:32].decode()
    log("[*] reference digest               =", want)

    # the deleted second stage: only its head survived, at the head of a free block
    prog = None
    for blk in fs.free_blocks():
        buf = fs.block(blk)
        if not any(buf):
            continue
        for n in range(1, len(buf) + 1):
            if hashlib.md5(buf[:n]).hexdigest() == want:
                prog = buf[:n]
                log("[*] program carved                 = %d bytes @ free block %d" % (n, blk))
                break
        if prog:
            break
    if not prog:
        raise SystemExit("program not found")

    digest = hashlib.md5(ref).hexdigest().encode()
    pin = int.from_bytes(bytes(m ^ d ^ conf_byte
                               for m, d in zip(mirror, digest[:8])), "big")
    log("[*] pin                            = 0x%016x" % pin)

    stream = vm_run(prog, seed_from_pin(pin))
    log("[*] seal                           =", stream[:4].hex(),
        "(expected a3731847)")
    if stream[:4].hex() != "a3731847":
        raise SystemExit("seal mismatch")

    ct = fs.read(fs.lookup("/var/lib/smb/rules.dat"))
    pos = unscramble(ct, pin)
    return bytes(pos[i] ^ stream[4 + i] for i in range(len(ct)))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 solve.py challenge.img")
    sys.stdout.write(main(sys.argv[1]).decode() + "\n")
