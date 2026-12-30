#!/usr/bin/env python3
"""Solver for Qidong Yuanshen.

Usage: python3 solve.py <handout.zip | handout-dir | irminsul_dump.raw.zst | irminsul_dump.raw>

Stdout: only the flag line.
Stderr: progress checkpoints.
Requires: zstd command, numpy, and a C compiler (cc) for the counting helper.
"""

import collections
import hashlib
import os
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from math import isqrt

import numpy as np


def log(*args):
    print(*args, file=sys.stderr, flush=True)


def zstd_decompress(data, what):
    try:
        proc = subprocess.run(
            ["zstd", "-dc", "-q"], input=data,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
    except FileNotFoundError:
        raise SystemExit("zstd command not found") from None
    if proc.returncode != 0:
        # The nested payload is padded to a frame multiple with zeroes;
        # zstd still emits the full frame before complaining about the tail.
        log(f"[{what}] zstd exit {proc.returncode}: "
            f"{proc.stderr.decode(errors='replace').strip()[:200]}")
    return proc.stdout


def load_raw_dump(path):
    """Return the decompressed IRMSDMP raw dump bytes from any handout form."""
    candidates = []
    if os.path.isdir(path):
        for name in sorted(os.listdir(path)):
            p = os.path.join(path, name)
            if name.endswith(".zip") or name.endswith(".zst") or name.endswith(".raw"):
                candidates.append(p)
        if not candidates:
            raise SystemExit(f"no .zip/.zst/.raw handout file in directory {path}")
        path = candidates[0]
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            member = next(n for n in zf.namelist() if n.endswith(".zst"))
            dump_zst = zf.read(member)
        log(f"[handout] zip member {member}: {len(dump_zst)} bytes compressed")
        return zstd_decompress(dump_zst, "outer dump")
    data = open(path, "rb").read()
    if path.endswith(".zst"):
        return zstd_decompress(data, "outer dump")
    return data


COUNT_C = r"""
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
static int n;
static uint32_t *child_start;
static uint32_t *children;
static uint16_t *weights;
static int curK;
static int Tglob;
static uint32_t *freq;
static uint32_t *used;
static uint32_t *used_cnt;
static int stride;
static unsigned long long pair_count;
static void dfs(int node, int level){
    uint32_t *freqL = freq + (size_t)level*stride;
    uint32_t *usedL = used + (size_t)level*stride;
    freqL[0]=1; usedL[0]=0; used_cnt[level]=1;
    for(uint32_t idx=child_start[node]; idx<child_start[node+1]; idx++){
        uint32_t child = children[idx];
        dfs((int)child, level+1);
        uint32_t *freqC = freq + (size_t)(level+1)*stride;
        uint32_t *usedC = used + (size_t)(level+1)*stride;
        uint32_t ucnt = used_cnt[level+1];
        uint32_t w = weights[((size_t)(child-1))*7 + curK];
        for(uint32_t i=0;i<ucnt;i++){
            uint32_t d = usedC[i] + w;
            if(d <= (uint32_t)Tglob){
                uint32_t acc = freqL[(uint32_t)Tglob - d];
                if(acc) pair_count += (unsigned long long)freqC[usedC[i]] * acc;
            }
        }
        for(uint32_t i=0;i<ucnt;i++){
            uint32_t d = usedC[i] + w;
            if(d <= (uint32_t)Tglob){
                if(freqL[d]==0) usedL[used_cnt[level]++] = d;
                freqL[d] += freqC[usedC[i]];
            }
        }
        for(uint32_t i=0;i<ucnt;i++) freqC[usedC[i]]=0;
        used_cnt[level+1]=0;
    }
}
int main(int argc, char**argv){
    if(argc<11){ fprintf(stderr,"usage: %s parent.bin weights.bin n t0..t6\n",argv[0]); return 1; }
    const char* parent_path=argv[1];
    const char* weights_path=argv[2];
    n=atoi(argv[3]);
    long long targets[7];
    for(int k=0;k<7;k++) targets[k]=atoll(argv[4+k]);
    int32_t *parent=malloc((size_t)n*sizeof(int32_t));
    weights=malloc((size_t)(n>1?n-1:1)*7*sizeof(uint16_t));
    FILE*f=fopen(parent_path,"rb"); if(!f){perror("parent");return 1;}
    if(fread(parent,sizeof(int32_t),n,f)!=(size_t)n){fprintf(stderr,"short parent\n");return 1;}
    fclose(f);
    f=fopen(weights_path,"rb"); if(!f){perror("weights");return 1;}
    if(n>1 && fread(weights,sizeof(uint16_t),(size_t)(n-1)*7,f)!=(size_t)(n-1)*7){fprintf(stderr,"short weights\n");return 1;}
    fclose(f);
    uint32_t *counts=calloc((size_t)n,sizeof(uint32_t));
    for(int v=1;v<n;v++){
        int32_t p=parent[v];
        if(p<0||p>=v){fprintf(stderr,"bad parent at %d = %d\n",v,p);return 1;}
        counts[p]++;
    }
    child_start=calloc((size_t)n+1,sizeof(uint32_t));
    for(int i=0;i<n;i++) child_start[i+1]=child_start[i]+counts[i];
    free(counts);
    children=malloc((size_t)(n>1?n-1:1)*sizeof(uint32_t));
    uint32_t *nextpos=malloc((size_t)n*sizeof(uint32_t));
    memcpy(nextpos, child_start, (size_t)n*sizeof(uint32_t));
    for(int v=1;v<n;v++){ int32_t p=parent[v]; children[nextpos[p]++]=(uint32_t)v; }
    free(nextpos);
    int *depth=malloc((size_t)n*sizeof(int));
    depth[0]=0;
    int maxDepth=0;
    for(int v=1;v<n;v++){
        depth[v]=depth[parent[v]]+1;
        if(depth[v]>maxDepth) maxDepth=depth[v];
    }
    free(depth);
    fprintf(stderr,"n=%d maxDepth=%d edges=%u\n",n,maxDepth,child_start[n]);
    for(int k=0;k<7;k++){
        curK=k; Tglob=(int)targets[k]; stride=Tglob+1;
        int levels=maxDepth+1;
        freq=calloc((size_t)levels*stride,sizeof(uint32_t));
        used=malloc((size_t)levels*stride*sizeof(uint32_t));
        used_cnt=calloc((size_t)levels,sizeof(uint32_t));
        if(!freq||!used||!used_cnt){fprintf(stderr,"oom\n");return 1;}
        pair_count=0;
        dfs(0,0);
        printf("%d %lld\n",k,pair_count);
        fflush(stdout);
        free(freq); free(used); free(used_cnt);
    }
    return 0;
}
"""


def count_path_sums(parent_np, weights_np, targets):
    """R_k for k=0..6 via the embedded C helper (bottom-up LCA merging)."""
    n = len(parent_np)
    with tempfile.TemporaryDirectory() as td:
        c_path = os.path.join(td, "count_R.c")
        exe = os.path.join(td, "count_R")
        open(c_path, "w").write(COUNT_C)
        comp = subprocess.run(
            ["cc", "-O3", "-o", exe, c_path],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        if comp.returncode != 0:
            raise SystemExit(f"cannot compile counting helper:\n{comp.stderr}")
        parent_path = os.path.join(td, "parent.bin")
        weights_path = os.path.join(td, "weights.bin")
        parent_np.astype("<i4").tofile(parent_path)
        weights_np.astype("<u2").tofile(weights_path)
        run = subprocess.run(
            [exe, parent_path, weights_path, str(n)] + [str(t) for t in targets],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        log(run.stderr.strip())
        if run.returncode != 0:
            raise SystemExit(f"counting helper failed: {run.stderr.strip()}")
    return [int(line.split()[1]) for line in run.stdout.strip().splitlines()]


# ---- gate pair (same construction as the handout hint / checker) ----
def divisors(m):
    ds = {1}
    d = 2
    while d * d <= m:
        while m % d == 0:
            m //= d
            ds |= {x * d for x in ds}
        d += 1
    if m > 1:
        ds |= {x * m for x in ds}
    return ds


def lvl2_roots(a, b, y):
    dd = a * a - 4 * (b - y)
    if dd <= 0:
        return []
    t = isqrt(dd)
    if t * t != dd or (t - a) % 2:
        return []
    return [(-a - t) // 2, (-a + t) // 2]


def gate_pair(lam):
    rho = int.from_bytes(lam[:8], "little") % (1 << 32)
    m = rho if rho >= 2 else rho + (1 << 32)
    while True:
        best = None
        for c in divisors(m):
            d = m // c
            if c >= d:
                continue
            u = 4 * m
            p1 = 2 * (c + d)
            p2 = 2 * (d - c)
            r1 = (p1 * p1 - u * u) // 4
            r2 = (p2 * p2 - u * u) // 4
            a = -(r1 + r2)
            b = r1 * r2
            rts = lvl2_roots(a, b, 0)
            ok = len(rts) == 2
            if ok:
                l2 = []
                for rt in rts:
                    rr = lvl2_roots(a, b, rt)
                    ok = ok and len(rr) == 2
                    l2 += rr
                ok = ok and len(set(l2)) == 4
            if ok:
                key = (abs(a) + abs(b), a)
                if best is None or key < best[0]:
                    best = (key, (a, b))
        if best is not None:
            return best[1]
        m += 1 << 32


# ---- GF(256) with poly 0x11d, as in the checker ----
_ex = [0] * 256
_lo = [0] * 256
_x = 1
for _i in range(255):
    _ex[_i] = _x
    _lo[_x] = _i
    _x <<= 1
    if _x & 256:
        _x ^= 0x11D


def gmul(a, b):
    if a == 0 or b == 0:
        return 0
    return _ex[(_lo[a] + _lo[b]) % 255]


def gpow(a, e):
    r = 1
    while e:
        if e & 1:
            r = gmul(r, a)
        a = gmul(a, a)
        e >>= 1
    return r


def gdot(u, v):
    s = 0
    for i in range(len(u)):
        if u[i] and v[i]:
            s ^= gmul(u[i], v[i])
    return s


def mat_inv(mat):
    n = len(mat)
    aug = [row[:] + [1 if i == j else 0 for j in range(n)] for i, row in enumerate(mat)]
    for col in range(n):
        piv = next((r for r in range(col, n) if aug[r][col]), None)
        if piv is None:
            raise ValueError(f"singular matrix at column {col}")
        if piv != col:
            aug[col], aug[piv] = aug[piv], aug[col]
        inv_piv = gpow(aug[col][col], 254)
        row = aug[col]
        for j in range(2 * n):
            row[j] = gmul(row[j], inv_piv)
        for r in range(n):
            if r != col and aug[r][col]:
                factor = aug[r][col]
                rowr = aug[r]
                for j in range(2 * n):
                    rowr[j] ^= gmul(factor, row[j])
    return [row[n:] for row in aug]


def mat_vec(mat, vec):
    return [gdot(row, vec) for row in mat]


def shk(seed, m):
    return hashlib.shake_256(seed).digest(m)


def ei(t):
    return str(t).encode() + b"\x00"


def solve_candidate(ley, arc):
    """Return the flag for a candidate whose leyline/archon pair is bound, else None."""
    if ley[:4] != b"IRML" or arc[:4] != b"ARCN":
        log("  bad magic in leyline/archon payload")
        return None
    if zlib.crc32(ley[:-4]) & 0xFFFFFFFF != int.from_bytes(ley[-4:], "little"):
        log("  leyline crc32 mismatch")
        return None
    if zlib.crc32(arc[:-4]) & 0xFFFFFFFF != int.from_bytes(arc[-4:], "little"):
        log("  archon crc32 mismatch")
        return None

    _ver, _tier, _flags, n, nrec, bob_len = struct.unpack_from("<HHIIIH", ley, 4)
    off = 22
    bob = ley[off:off + bob_len].decode()
    off += bob_len
    targets = struct.unpack_from("<7Q", ley, off)
    off += 56

    narr = int.from_bytes(arc[8:136], "big")
    aval = int.from_bytes(arc[136:264], "big")
    beta = arc[264:296]
    alpha = arc[296]
    tp = arc[339:395]
    coreh = [arc[427 + 32 * i:459 + 32 * i] for i in range(4)]
    whipc = arc[555]
    corec = arc[556]

    alpha_ley = sum(int(ch) for ch in bob) % 2
    if alpha_ley != alpha:
        log(f"  alpha mismatch: leyline {alpha_ley} != archon {alpha}")
        return None

    dt = np.dtype([("u", "<u4"), ("v", "<u4"), ("w", "<u2", (7,))])
    arr = np.frombuffer(ley, dtype=dt, count=nrec, offset=off)
    lo = np.minimum(arr["u"], arr["v"]).astype(np.int64)
    hi = np.maximum(arr["u"], arr["v"]).astype(np.int64)
    key = lo * (1 << 32) | hi
    distinct = len(np.unique(key))
    if distinct != n - 1:
        log(f"  ruled out: distinct edges {distinct} != n-1 = {n - 1}")
        return None

    run_starts = np.empty(nrec, dtype=bool)
    run_starts[0] = True
    run_starts[1:] = key[1:] != key[:-1]
    idx = np.where(run_starts)[0]
    if len(idx) != distinct:
        log("  ruled out: edge records are not contiguous runs")
        return None
    if not np.array_equal(hi[idx], np.arange(1, n)):
        log("  ruled out: runs are not ordered by child 1..n-1")
        return None

    red = np.empty((n - 1, 7), dtype=np.uint16)
    for k in range(7):
        red[:, k] = np.bitwise_xor.reduceat(arr["w"][:, k], idx)
    parent = np.full(n, -1, dtype=np.int32)
    parent[1:] = lo[idx].astype(np.int32)
    log(f"  tree ok: n={n} edges={n - 1} nrec={nrec} "
        f"xor_vs_first mismatches={int(np.sum(np.any(red != arr['w'][idx], axis=1)))}")

    R = count_path_sums(parent, red, targets)
    gamma = nrec - (n - 1)
    lam = hashlib.sha256(
        b"irminsul" + struct.pack("<Q", gamma) + struct.pack("<Q", n)
        + b"".join(struct.pack("<Q", r) for r in R)
    ).digest()
    if hashlib.sha256(b"beta" + lam).digest() != beta:
        log(f"  ruled out: beta binding mismatch (lam={lam.hex()})")
        return None
    log(f"  R={R}")
    log(f"  gamma={gamma} lam={lam.hex()} beta match OK")

    a0, b0 = gate_pair(lam)
    log(f"  gate pair: a0={a0} b0={b0}")

    # Fermat factorisation: the primes are close, so ceil(sqrt(N)) hits at once.
    x = isqrt(narr)
    if x * x < narr:
        x += 1
    p = q = None
    for step in range(2_000_000):
        y2 = x * x - narr
        y = isqrt(y2)
        if y * y == y2:
            p, q = x - y, x + y
            log(f"  Fermat: step {step}, p<q, both 3 mod 4: {p % 4 == 3 and q % 4 == 3}")
            break
        x += 1
    if p is None or p * q != narr:
        log("  ruled out: Fermat factorisation did not converge")
        return None

    if (aval - b0) % a0 != 0:
        log("  ruled out: A != a0*k+b0")
        return None
    kk = (aval - b0) // a0
    if kk < 1 or pow(aval % p, (p - 1) // 2, p) != 1 or pow(aval % q, (q - 1) // 2, q) != 1:
        log("  ruled out: A is not the first QR of the form a0*k+b0")
        return None
    log(f"  A = a0*{kk}+b0, QR mod p and q OK")

    rp = pow(aval % p, (p + 1) // 4, p)
    rq = pow(aval % q, (q + 1) // 4, q)
    inv_p_mod_q = pow(p, -1, q)
    roots = sorted({
        sp + p * (((sq - sp) % q) * inv_p_mod_q % q)
        for sp in (rp, p - rp) for sq in (rq, q - rq)
    })
    if len(roots) != 4 or any(pow(r, 2, narr) != aval % narr for r in roots):
        log("  ruled out: square roots of A mod N do not check out")
        return None

    # Invert the whip matrix to recover f_minus = V^-1 * tprime.
    vr = shk(b"whip" + ei(a0) + ei(b0) + bytes([whipc]), 3136)
    vmat = [[vr[56 * m + j] for j in range(56)] for m in range(56)]
    fm = mat_vec(mat_inv(vmat), list(tp))
    if bytes(mat_vec(vmat, fm)) != tp:
        log("  ruled out: V * f_minus != tprime")
        return None
    log("  whip inversion OK: V * f_minus == tprime")

    ring = (b"ring" + lam + bytes([alpha])
            + b"".join(r.to_bytes(128, "big") for r in roots))
    solmap = {}
    for u in range(256):
        solmap.setdefault(gmul(u, u) ^ u, []).append(u)

    cores = []
    for i in range(1, 5):
        sig = shk(ring + b"member" + bytes([i]), 32)
        ebytes = shk(sig + b"coreeta" + bytes([corec]), 144)
        emat = [[ebytes[12 * r + c] for c in range(12)] for r in range(12)]
        comb = shk(sig + b"corecomb", 48)

        def crow(j, emat=emat, comb=comb):
            v = list(comb[12 * j:12 * j + 12])
            return [gdot(v, [emat[r][c] for r in range(12)]) for c in range(12)]

        crow2, crow3 = crow(2), crow(3)
        chunk = fm[(i - 1) * 14:i * 14]
        opts = [solmap[y] for y in chunk[:12]]
        if any(len(o) != 2 for o in opts):
            log(f"  ruled out: member {i} has a row without exactly 2 preimages")
            return None
        emat_inv = mat_inv(emat)
        good = []
        for mask in range(1 << 12):
            uvec = [opts[j][(mask >> j) & 1] for j in range(12)]
            core = bytes(mat_vec(emat_inv, uvec))
            if gdot(crow2, core) == chunk[12] and gdot(crow3, core) == chunk[13]:
                if hashlib.sha256(b"core" + bytes([i]) + core).digest() == coreh[i - 1]:
                    good.append(core)
        if len(good) != 1:
            log(f"  ruled out: member {i} has {len(good)} hash-matching cores")
            return None
        cores.append(good[0])
        log(f"  core{i} recovered (hash match)")

    mat = (b"irminsul-final" + ei(a0) + ei(b0) + narr.to_bytes(128, "big")
           + aval.to_bytes(128, "big")
           + b"".join(r.to_bytes(128, "big") for r in roots) + b"".join(cores))
    return "idk{" + hashlib.sha256(mat).hexdigest()[:32] + "}"


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: solve.py <handout.zip | handout-dir | irminsul_dump.raw.zst | irminsul_dump.raw>")
    data = load_raw_dump(sys.argv[1])
    if data[:7] != b"IRMSDMP":
        raise SystemExit("bad dump magic")
    n_pages, n_roots = struct.unpack_from("<II", data, 8)
    roots = struct.unpack_from(f"<{n_roots}Q", data, 16)
    log(f"[dump] pages={n_pages} roots={list(roots)} raw_len={len(data)}")

    def frame(i):
        return data[i * 4096:(i + 1) * 4096]

    def decoded_ordinal(i):
        f = frame(i)
        trailer = struct.unpack_from("<Q", f, 4088)[0]
        return trailer ^ (zlib.crc32(f[:4088]) & 0xFFFFFFFF)

    allowed = 1 | (((1 << 40) - 1) << 12) | (1 << 61) | (1 << 62)
    clean_tables = set()
    for i in range(n_pages):
        entries = struct.unpack_from("<512Q", data, i * 4096)
        if all(e == 0 or ((e & 1) and not (e & ~allowed)) for e in entries):
            clean_tables.add(i)
    log(f"[dump] clean table frames: {len(clean_tables)}")

    for root in roots:
        log(f"[root {root}] walking clean tables only")
        if root not in clean_tables:
            log("  root frame is not a clean table, skipping")
            continue
        seen = set()
        queue = collections.deque([root])
        leaves = []
        revisits = 0
        while queue:
            cur = queue.popleft()
            if cur in seen:
                revisits += 1
                continue
            seen.add(cur)
            for e in struct.unpack_from("<512Q", data, cur * 4096):
                if not (e & 1):
                    continue
                tgt = (e >> 12) & ((1 << 40) - 1)
                tag = (e >> 61) & 3
                if tag:
                    leaves.append((e, tgt))
                elif tgt in clean_tables:
                    queue.append(tgt)
                else:
                    revisits += 1  # chain into a non-table frame: not a true walk
        if revisits or not leaves:
            log(f"  ruled out as a walk: revisits/non-table chains={revisits} leaves={len(leaves)}")
            continue
        ords = [decoded_ordinal(t) if 0 <= t < n_pages else -1 for _e, t in leaves]
        if set(ords) != set(range(len(leaves))):
            log(f"  ruled out: decoded ordinals are not 0..{len(leaves) - 1} "
                f"(min={min(ords)} max={max(ords)})")
            continue
        log(f"  walk ok: tables={len(seen)} leaves={len(leaves)} ordinals 0..{len(leaves) - 1}")

        by_ord = {}
        for e, tgt in leaves:
            by_ord[decoded_ordinal(tgt)] = (e, tgt)
        key_stream_seed = b"".join(struct.pack("<Q", by_ord[k][0]) for k in range(len(leaves)))
        chunks = b"".join(frame(by_ord[k][1])[:4088] for k in range(len(leaves)))
        ks = hashlib.shake_256(b"irminsul-ks" + key_stream_seed).digest(len(chunks))
        plain = (np.frombuffer(chunks, dtype=np.uint8)
                 ^ np.frombuffer(ks, dtype=np.uint8)).tobytes()
        del chunks, ks
        if plain[:4] != b"\x28\xb5\x2f\xfd":
            log(f"  ruled out: decrypted head {plain[:4].hex()} is not a zstd frame")
            continue
        log("  decrypted head is a zstd frame, decompressing")
        decomp = zstd_decompress(plain, f"root {root} payload")
        del plain
        if len(decomp) < 16:
            log("  ruled out: decompressed payload too short")
            continue
        leyline_len, archon_len = struct.unpack_from("<QQ", decomp, 0)
        log(f"  payload: leyline_len={leyline_len} archon_len={archon_len} total={len(decomp)}")
        if 16 + leyline_len + archon_len != len(decomp):
            log("  ruled out: payload length field mismatch")
            continue
        ley = decomp[16:16 + leyline_len]
        arc = decomp[16 + leyline_len:16 + leyline_len + archon_len]
        del decomp
        flag = solve_candidate(ley, arc)
        if flag is not None:
            print(flag)
            return
    raise SystemExit("no candidate root satisfied every invariant")


if __name__ == "__main__":
    main()
