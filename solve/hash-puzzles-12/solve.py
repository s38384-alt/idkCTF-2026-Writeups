import sys
def log(*a, **k):
    print(*a, file=sys.stderr, flush=True)
import hashlib, time
import numpy as np

NLANES = 32
NN = 1 << 21
MOD = 1 << 120
MASK56 = np.uint64((1 << 56) - 1)
T = 0x0e7b7e0b4cf7a8308a1dd067f00c7f

def neg_const(x):
    y = (-x) % MOD
    return y >> 64, y & ((1 << 64) - 1)

def add(ahi, alo, bhi, blo):
    lo = alo + blo
    carry = (lo < alo).astype(np.uint64)
    hi = (ahi + bhi + carry) & MASK56
    return hi, lo

def neg(hi, lo):
    nlo = (~lo) + np.uint64(1)
    carry = (lo == 0).astype(np.uint64)
    nhi = ((~hi) & MASK56) + carry
    return nhi & MASK56, nlo

def bits(hi, lo, s, e):
    n = e - s
    m = np.uint64((1 << n) - 1)
    if s >= 64:
        return (hi >> np.uint64(s - 64)) & m
    if e <= 64:
        return (lo >> np.uint64(s)) & m
    low = lo >> np.uint64(s)
    high = (hi & np.uint64((1 << (e - 64)) - 1)) << np.uint64(64 - s)
    return (low | high) & m

def lane_group(i):
    chunks = [hashlib.sha256(b"HP12|lane|" + bytes([i]) + n.to_bytes(4, "big")).digest()[:15]
              for n in range(NN)]
    arr = np.frombuffer(b"".join(chunks), dtype=np.uint8).reshape(NN, 15)
    hi = np.zeros(NN, dtype=np.uint64)
    for j in range(7):
        hi = (hi << np.uint64(8)) | arr[:, j].astype(np.uint64)
    lo = np.ascontiguousarray(arr[:, 7:15]).view(">u8").astype(np.uint64).reshape(-1)
    if i == 0:  # fold target in: sum must become 0 mod 2^120
        nh, nl = neg_const(T)
        hi, lo = add(hi, lo, np.uint64(nh), np.uint64(nl))
    return hi, lo

def join(A, B, s, e):
    """pairs (a,b) so that (a+b) has bits s..e-1 equal to zero (given lower bits already zero)"""
    Ahi, Alo = A
    Bhi, Blo = B
    d = e - s
    kA = bits(Ahi, Alo, s, e)
    kB = bits(Bhi, Blo, s, e)
    kB = (np.uint64(1 << d) - kB) & np.uint64((1 << d) - 1)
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
    hi, lo = add(Ahi[ia], Alo[ia], Bhi[ib], Blo[ib])
    return (hi, lo), ia.astype(np.int32), ib.astype(np.int32)

t0 = time.time()
# bit ranges per level: cumulative offsets; level 1 matches bits [0,22), etc.
RANGES = {1: (0, 22), 2: (22, 42), 3: (42, 62), 4: (62, 82)}
FINAL = (82, 120)

# level 1 from lanes directly
levels = {}
cur_vals = []
levels[1] = []
for g in range(16):
    A = lane_group(2 * g)
    B = lane_group(2 * g + 1)
    (hi, lo), ia, ib = join(A, B, *RANGES[1])
    cur_vals.append((hi, lo))
    levels[1].append((ia, ib))
    del A, B
log(f"level 1 done: sizes {[len(x[0]) for x in cur_vals][:4]}... ({time.time()-t0:.1f}s)", flush=True)

for k in (2, 3, 4):
    nxt_vals = []
    levels[k] = []
    for g in range(len(cur_vals) // 2):
        (hi, lo), ia, ib = join(cur_vals[2*g], cur_vals[2*g+1], *RANGES[k])
        nxt_vals.append((hi, lo))
        levels[k].append((ia, ib))
    cur_vals = nxt_vals
    log(f"level {k} done: groups={len(cur_vals)} sizes={[len(x[0]) for x in cur_vals]} ({time.time()-t0:.1f}s)", flush=True)

(fh, fl), fa, fb = join(cur_vals[0], cur_vals[1], *FINAL)
log(f"final: {len(fa)} candidate solutions", flush=True)

def reconstruct(k, g, idx):
    if k == 0:
        return [int(idx)]          # lane g, nonce idx (lane arrays are indexed by nonce)
    ia, ib = levels[k][g]
    return reconstruct(k - 1, 2*g, ia[idx]) + reconstruct(k - 1, 2*g + 1, ib[idx])

def H15(i, n):
    return hashlib.sha256(b"HP12|lane|" + bytes([i]) + n.to_bytes(4, "big")).digest()[:15]

found = None
for sel in range(len(fa)):
    ns = reconstruct(4, 0, fa[sel]) + reconstruct(4, 1, fb[sel])
    if len(ns) != NLANES or len(set(ns)) != NLANES or any(not (0 <= n < NN) for n in ns):
        continue
    total = 0
    for i, n in enumerate(ns):
        total += int.from_bytes(H15(i, n), "big")
    if total % MOD == T:
        found = ns
        break

if found is None:
    log("no valid solution found")
else:
    sub = ",".join(f"{n:06x}" for n in found)
    log("nonces:", found)
    print(sub)
