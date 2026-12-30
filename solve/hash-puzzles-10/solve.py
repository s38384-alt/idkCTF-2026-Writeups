import sys
def log(*a, **k):
    print(*a, file=sys.stderr, flush=True)
import hashlib, struct, time
import numpy as np

NN = 1 << 18  # nonces per lane

def H9(i, n):
    return hashlib.sha256(b"HP10|lane|" + bytes([i]) + struct.pack(">I", n)).digest()[:9]

t0 = time.time()
lanes = []
for i in range(8):
    hi = np.empty(NN, dtype=np.uint64)
    lo = np.empty(NN, dtype=np.uint64)
    for n in range(NN):
        d = H9(i, n)
        hi[n] = d[0]
        lo[n] = int.from_bytes(d[1:9], "big")
    lanes.append((hi, lo))
log(f"hashed lanes in {time.time()-t0:.1f}s", flush=True)

def bits(hi, lo, s, e):
    """integer formed by bits s..e-1 of the 72-bit value (hi:lo)"""
    n = e - s
    m = np.uint64((1 << n) - 1)
    if s >= 64:
        return (hi >> np.uint64(s - 64)) & m
    if e <= 64:
        return (lo >> np.uint64(s)) & m
    low = lo >> np.uint64(s)
    high = (hi & np.uint64((1 << (e - 64)) - 1)) << np.uint64(64 - s)
    return (low | high) & m

def join(A, B, s, e):
    """all pairs (a,b) with equal bits s..e-1; returns (hi, lo, ia, ib)"""
    Ahi, Alo = A
    Bhi, Blo = B
    kA = bits(Ahi, Alo, s, e)
    kB = bits(Bhi, Blo, s, e)
    order = np.argsort(kB, kind="stable")
    kBs = kB[order]
    l = np.searchsorted(kBs, kA, side="left")
    r = np.searchsorted(kBs, kA, side="right")
    cnt = (r - l).astype(np.int64)
    total = int(cnt.sum())
    ia = np.repeat(np.arange(len(kA), dtype=np.int64), cnt)
    offs = np.cumsum(cnt) - cnt
    within = np.arange(total, dtype=np.int64) - np.repeat(offs, cnt)
    ib = order[np.repeat(l.astype(np.int64), cnt) + within]
    hi = Ahi[ia] ^ Bhi[ib]
    lo = Alo[ia] ^ Blo[ib]
    return (hi, lo), ia, ib

# Level 1: lanes (0,1),(2,3),(4,5),(6,7); match top 16 bits (bits 56..71)
L1 = []
for k in range(4):
    (hi, lo), ia, ib = join(lanes[2*k], lanes[2*k+1], 56, 72)
    L1.append(((hi, lo), ia, ib))
    log(f"level1 group {k}: {len(ia)} items", flush=True)

# Level 2: join (0,1) with (2,3), and (4,5) with (6,7); match bits 38..55 (18 bits)
L2 = []
for g in range(2):
    (hi, lo), ia, ib = join(L1[2*g][0], L1[2*g+1][0], 38, 56)
    L2.append(((hi, lo), ia, ib))
    log(f"level2 group {g}: {len(ia)} items", flush=True)

# Level 3: join the two level-2 groups; match bits 0..37 (38 bits)
(hi, lo), ia, ib = join(L2[0][0], L2[1][0], 0, 38)
log(f"level3: {len(ia)} solutions", flush=True)
assert len(ia) > 0, "no solution found"

def nonces_for(sel):
    """reconstruct the 8 lane nonces for level-3 solution index sel"""
    res = [None] * 8
    for g in range(2):
        sel2 = (ia if g == 0 else ib)[sel]           # index into L2[g] items
        _, i1a, i1b = L2[g]                            # index arrays into L1[2g], L1[2g+1]
        idx_left, idx_right = i1a[sel2], i1b[sel2]
        for k, idx1 in ((2*g, idx_left), (2*g+1, idx_right)):
            _, la, lb = L1[k]
            res[2*k] = int(la[idx1])                   # lane 2k nonce
            res[2*k+1] = int(lb[idx1])                 # lane 2k+1 nonce
    return res

out = []
for sel in range(len(ia)):
    ns = nonces_for(sel)
    acc = 0
    for lane, n in enumerate(ns):
        acc ^= int.from_bytes(H9(lane, n), "big")
    if acc == 0 and len(set(ns)) == 8 and all(0 <= n < NN for n in ns):
        out.append(ns)
        break

if not out:
    log("no valid solution in this batch")
else:
    ns = out[0]
    log("nonces:", ns)
    sub = ",".join(f"{n:05x}" for n in ns)
    print(sub)
