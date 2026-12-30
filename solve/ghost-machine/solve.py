#!/usr/bin/env python3
import sys, struct, zlib, hashlib
from collections import Counter, defaultdict

MASK64 = (1 << 64) - 1
MASK32 = (1 << 32) - 1

def log(*a):
    print(*a, file=sys.stderr)

def rol64(x, n):
    n &= 63
    return (((x << n) | (x >> (64 - n)) if n else x) & MASK64) if n else x & MASK64

def ror64(x, n):
    return rol64(x, (-n) & 63)

def make_perm(seed):
    perm = list(range(256))
    state = (seed ^ 0x47484F5354363444) & MASK64
    for i in range(255, 0, -1):
        state = (state + 0x9E3779B97F4A7C15) & MASK64
        z = ((state ^ (state >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
        z = (z ^ (z >> 31)) & MASK64
        perm[i], perm[z % (i + 1)] = perm[z % (i + 1)], perm[i]
    return perm

def hash_regs(r):
    h = 0x243F6A8885A308D3
    for v in r:
        h = rol64(h ^ (v & MASK64), 9)
        h = (h + 0x9E3779B97F4A7C15) & MASK64
    return h

def expected_len(op):
    if op == 0: return {3, 5}
    if op in (1, 5, 14, 15): return {12}
    if op in (16, 17, 18, 19, 34): return {7}
    if op in (27, 28): return {6}
    if op == 35: return {4}
    if op in (25, 26, 29, 30, 31): return {3}
    return {5}

def main(argv):
    if len(argv) > 2:
        log(f"usage: {argv[0]} [architecture.gvm]")
        return 2
    path = argv[1] if len(argv) == 2 else "architecture.gvm"
    data = open(path, "rb").read()
    if data[:8] != b"GVM64\r\n\x1a":
        log("bad GVM magic"); return 1
    _ver, nsec, _hdr, total, cksum = struct.unpack("<HHIII", data[8:24])
    zeroed = bytearray(data); zeroed[0x14:0x18] = b"\0" * 4
    if total != len(data) or (zlib.crc32(zeroed) & MASK32) != cksum:
        log("header size/checksum mismatch"); return 1
    secs = {}
    for i in range(nsec):
        typ, off, size, _unk = struct.unpack("<IIII", data[32 + 16*i:48 + 16*i])
        secs[typ] = data[off:off + size]
    code = secs[1]
    keys = struct.unpack("<32Q", secs[2])
    verify_regs = struct.unpack("<4Q", secs[3])
    sec5 = struct.unpack("<2Q", secs[5])
    init_r2, init_r3 = sec5[0] ^ keys[7], sec5[1] ^ keys[8]

    invs = []
    for k in keys:
        inv = [0] * 256
        for i, v in enumerate(make_perm(k)):
            inv[v] = i
        invs.append(inv)

    instrs, pc = [], 0
    while pc < len(code):
        ln, ep, enc = code[pc], code[pc + 1], code[pc + 2]
        logical = invs[ep][(enc - (keys[ep] & 0xFF)) & 0xFF]
        if ln not in expected_len(logical):
            log(f"length mismatch at pc={pc} op={logical} len={ln}"); return 1
        instrs.append((pc, ln, ep, logical, code[pc + 3:pc + ln]))
        pc += ln
    log(f"instructions={len(instrs)} length_mismatches=0")

    by_epoch = defaultdict(list)
    for ins in instrs:
        by_epoch[ins[2]].append(ins)

    def epoch_ops(e):
        lst = by_epoch[e]
        ck = next(ins for ins in lst if ins[3] == 34)
        ops = [(ins[0], ins[3], ins[4]) for ins in lst if ins[0] < ck[0] and ins[3] != 27]
        # The first placeholder (logical 0) is mutated before use; the other
        # instructions in the same triplet position show its intended opcode.
        out = []
        for idx, (pc_, op, oper) in enumerate(ops):
            if op == 0:
                cand = [o for j, (_p, o, _x) in enumerate(ops)
                        if j % 3 == idx % 3 and o != 0]
                op = Counter(cand).most_common(1)[0][0]
            out.append((pc_, op, oper))
        return out, struct.unpack("<I", ck[4][:4])[0]

    # Tail: odd R0 -> R2 += R3 before VERIFY(R0..R3) == section 3.
    regs = [0] * 16
    regs[0], regs[1], regs[3] = verify_regs[0], verify_regs[1], verify_regs[3]
    regs[2] = ((verify_regs[2] - verify_regs[3]) if verify_regs[0] & 1
               else (verify_regs[2] + verify_regs[3])) & MASK64

    matched = 0
    for e in range(31, -1, -1):
        ops, imm = epoch_ops(e)
        if (hash_regs(regs) & MASK32) != imm:
            log(f"checkpoint mismatch epoch={e}"); return 1
        matched += 1
        for _pc, op, oper in reversed(ops):
            if op == 3:      # ADD dst, src
                regs[oper[0]] = (regs[oper[0]] - regs[oper[1]]) & MASK64
            elif op == 6:    # XOR dst, src
                regs[oper[0]] ^= regs[oper[1]]
            elif op == 12:   # ROL dst, imm8
                regs[oper[0]] = ror64(regs[oper[0]], oper[1])
            else:
                log(f"unsupported epoch op {op}"); return 1
    log(f"checkpoints={matched}/32 matched")

    if regs[2] != init_r2 or regs[3] != init_r3 or any(regs[4:]):
        log("initial R2/R3 do not match section-derived constants"); return 1
    log("initial_r2_r3=match")
    log(f"architecture_gvm_sha256={hashlib.sha256(data).hexdigest()}")
    raw = regs[0].to_bytes(8, "little") + regs[1].to_bytes(8, "little")
    print("idk{" + raw.hex() + "}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
