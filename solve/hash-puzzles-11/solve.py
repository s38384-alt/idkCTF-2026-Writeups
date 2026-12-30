import sys
def log(*a, **k):
    print(*a, file=sys.stderr, flush=True)
import hashlib, time
import numpy as np

NN = 1 << 20
TARGET = 0x817e51a589d2db3b84a483da
T_HI = TARGET >> 64           # top 32 bits
T_LO = TARGET & ((1 << 64) - 1)  # low 64 bits

def lane_values(i):
    chunks = [hashlib.sha256(b"HP11|lane|" + bytes([i]) + n.to_bytes(4, "big")).digest()[:12]
              for n in range(NN)]
    arr = np.frombuffer(b"".join(chunks), dtype=np.uint8).reshape(NN, 12)
    hi = (arr[:, 0].astype(np.uint64) << 24) | (arr[:, 1].astype(np.uint64) << 16) \
         | (arr[:, 2].astype(np.uint64) << 8) | arr[:, 3].astype(np.uint64)
    lo = np.ascontiguousarray(arr[:, 4:12]).view(">u8").astype(np.uint64).reshape(-1)
    if i == 0:  # fold the target into lane 0 so the goal becomes XOR == 0
        hi ^= np.uint64(T_HI)
        lo ^= np.uint64(T_LO)
    return hi, lo

def bits(hi, lo, s, e):
    """integer formed by bits s..e-1 of the 96-bit value hi:lo (hi = top 32 bits)"""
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
    return (Ahi[ia] ^ Bhi[ib], Alo[ia] ^ Blo[ib]), ia, ib

t0 = time.time()
leaves = [lane_values(i) for i in range(16)]
log(f"hashed 16 lanes in {time.time()-t0:.1f}s", flush=True)

# levels[k] = list of groups; each group = (hi, lo, ia, ib) indexing the two children
# level 1: pair lanes, match bits 76..95 (top 20)
# level 2: match bits 56..75 ; level 3: match bits 36..55 ; final: bits 0..35 vs. 0
RANGES = {1: (76, 96), 2: (56, 76), 3: (36, 56)}
levels = {0: leaves}
for k in (1, 2, 3):
    prev = levels[k - 1]
    s, e = RANGES[k]
    cur = []
    for g in range(len(prev) // 2):
        (hi, lo), ia, ib = join((prev[2*g][0], prev[2*g][1]), (prev[2*g+1][0], prev[2*g+1][1]), s, e)
        cur.append((hi, lo, ia, ib))
    levels[k] = cur
    log(f"level {k}: groups={len(cur)} sizes={[len(c[2]) for c in cur]}", flush=True)

# final join of the two level-3 groups on bits 0..35 (XOR must be zero there)
A, B = levels[3][0], levels[3][1]
(hi, lo), fa, fb = join((A[0], A[1]), (B[0], B[1]), 0, 36)
log(f"final: {len(fa)} candidate solutions", flush=True)

def reconstruct(k, g, idx):
    if k == 0:
        return [int(idx)]
    _, _, ia, ib = levels[k][g]
    return reconstruct(k - 1, 2*g, ia[idx]) + reconstruct(k - 1, 2*g + 1, ib[idx])

def H12(i, n):
    return hashlib.sha256(b"HP11|lane|" + bytes([i]) + n.to_bytes(4, "big")).digest()[:12]

found = None
for sel in range(len(fa)):
    ns = reconstruct(3, 0, fa[sel]) + reconstruct(3, 1, fb[sel])
    assert len(ns) == 16
    if len(set(ns)) != 16 or any(not (0 <= n < NN) for n in ns):
        continue
    x = 0
    for i, n in enumerate(ns):
        x ^= int.from_bytes(H12(i, n), "big")
    if x == TARGET:
        found = ns
        break

if found is None:
    log("no valid solution")
else:
    sub = ",".join(f"{n:05x}" for n in found)
    log("nonces:", found)
    print(sub)
