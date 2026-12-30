#!/usr/bin/env python3
"""Committee_Uprising solver.

usage: python3 solve.py public_info.json [--kernel kernel.txt] [--workdir DIR]

Reads the handout, runs Berlekamp-Welch (fails, reported on stderr), then
Guruswami-Sudan list decoding with multiplicity 3 (weighted degree D=672),
extracts the degree-40 secret polynomial with Roth-Ruckenstein, and decrypts
the AES-ECB ciphertext.

Flag on stdout, everything else on stderr.
"""
import json
import os
import random
import subprocess
import sys

import Crypto.Cipher.AES as AES
import Crypto.Util.Padding as Padding

K = 41                      # threshold -> deg f <= 40
M = 3                       # multiplicity for list decoding
D = 672                     # (1,40)-weighted degree bound (6001 monomials > 6000 eqs)

# ----------------------------------------------------------------------------
# GF(p) polynomial helpers (lists low -> high)
# ----------------------------------------------------------------------------


def ptrim(a):
    a = list(a)
    while len(a) > 1 and a[-1] == 0:
        a.pop()
    return a


def pmod(a, m, p):
    a = a[:]
    while len(a) >= len(m) and a:
        if a[-1] == 0:
            a.pop()
            continue
        c = a[-1] * pow(m[-1], -1, p) % p
        d = len(a) - len(m)
        for i in range(len(m)):
            a[i + d] = (a[i + d] - c * m[i]) % p
        while a and a[-1] == 0:
            a.pop()
    return a or [0]


def pmul(a, b, p):
    if not a or not b:
        return [0]
    r = [0] * (len(a) + len(b) - 1)
    for i, ai in enumerate(a):
        if ai:
            for j, bj in enumerate(b):
                r[i + j] = (r[i + j] + ai * bj) % p
    return ptrim(r)


def padd(a, b, p):
    n = max(len(a), len(b))
    r = [0] * n
    for i in range(n):
        r[i] = ((a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0)) % p
    return ptrim(r)


def pgcd(a, b, p):
    a = ptrim(a)
    b = ptrim(b)
    while not (len(b) == 1 and b[0] == 0):
        a, b = b, ptrim(pmod(a, b, p))
    if len(a) > 1:
        inv = pow(a[-1], -1, p)
        a = [c * inv % p for c in a]
    return a


def roots_mod(r, p):
    """Distinct roots of a small-degree polynomial over GF(p) (Cantor-Zassenhaus)."""
    r = ptrim(r)
    if len(r) - 1 <= 0:
        return []

    def powmod(base, e):
        res, b = [1], pmod(base, r, p)
        while e:
            if e & 1:
                res = pmod(pmul(res, b, p), r, p)
            b = pmod(pmul(b, b, p), r, p)
            e >>= 1
        return res

    h = powmod([0, 1], p)
    hx = [(h[i] if i < len(h) else 0) - (1 if i == 1 else 0) for i in range(max(len(h), 2))]
    g = pgcd(hx, r, p)
    out = []

    def split(f):
        f = ptrim(f)
        dd = len(f) - 1
        if dd <= 0:
            return
        if dd == 1:
            out.append(-f[0] * pow(f[1], -1, p) % p)
            return
        while True:
            rp = [random.randrange(p) for _ in range(dd)]
            hp = powmod(rp, (p - 1) // 2)
            q = [(hp[i] if i < len(hp) else 0) - (1 if i == 0 else 0) for i in range(max(len(hp), 1))]
            gg = pgcd(q, f, p)
            if 0 < len(gg) - 1 < dd:
                split(gg)
                split(pmod(f, gg, p))
                return

    split(g)
    return out


def vec_to_Q(vec, cols, J, p):
    Q = [[0] for _ in range(J + 1)]
    for v, (i, j) in zip(vec, cols):
        if v:
            while len(Q[j]) <= i:
                Q[j].append(0)
            Q[j][i] = (Q[j][i] + v) % p
    return [ptrim(q) for q in Q]


def poly_val(pl, x, p):
    r = 0
    for c in reversed(pl):
        r = (r * x + c) % p
    return r


def _val(pl):
    v = 0
    while v < len(pl) and pl[v] == 0:
        v += 1
    return v


def roth_ruckenstein(Q, maxdeg, p, maxnodes=200000):
    """All f with deg <= maxdeg and Q(x, f(x)) == 0."""
    v0 = min(_val(q) for q in Q)
    if v0:
        Q = [ptrim(q[v0:] if len(q) > v0 else [0]) for q in Q]
    sols, stack, nodes = [], [(Q, [])], 0
    while stack:
        Qc, pref = stack.pop()
        nodes += 1
        if nodes > maxnodes:
            return sols
        v0 = min(_val(q) for q in Qc)
        if v0:
            Qc = [ptrim(q[v0:] if len(q) > v0 else [0]) for q in Qc]
        ry = ptrim([q[0] for q in Qc])
        if len(ry) == 1 and ry[0] == 0:
            return sols
        for c in roots_mod(ry, p):
            m = len(Qc)
            out = [[0] for _ in range(m)]
            for j in range(m):
                Qj = Qc[j]
                if len(Qj) == 1 and Qj[0] == 0:
                    continue
                for t in range(j + 1):
                    binom = 1
                    for q in range(t):
                        binom = binom * (j - q) // (q + 1)
                    coef = binom * pow(c, j - t, p) % p
                    if coef == 0:
                        continue
                    shifted = [0] * t + [coef * v % p for v in Qj]
                    if len(out[t]) < len(shifted):
                        out[t] = out[t] + [0] * (len(shifted) - len(out[t]))
                    for i, vv in enumerate(shifted):
                        out[t][i] = (out[t][i] + vv) % p
            out = [ptrim(q) for q in out]
            vv = min(_val(q) for q in out)
            if vv == 0:
                continue
            out = [ptrim(q[vv:] if len(q) > vv else [0]) for q in out]
            pref2 = pref + [c]
            if len(pref2) == maxdeg + 1:
                sols.append(pref2)
            else:
                stack.append((out, pref2))
    return sols


def q_eval_zero(Q, f, J, p):
    powf = [[1]]
    for j in range(1, J + 1):
        powf.append(pmul(powf[-1], ptrim(f), p))
    tot = [0]
    for j in range(J + 1):
        tot = padd(tot, pmul(Q[j], powf[j], p), p)
    tot = ptrim(tot)
    return len(tot) == 1 and tot[0] == 0


# ----------------------------------------------------------------------------
# Berlekamp-Welch diagnostic: how many shares can the plain RS decoder fix?
# ----------------------------------------------------------------------------


def bw_degree(X, Y, p):
    n = len(X)
    fact = [1] * (n + 1)
    for i in range(1, n + 1):
        fact[i] = fact[i - 1] * i % p
    W = []
    for i in range(1, n + 1):
        v = fact[i - 1] * fact[n - i] % p
        if (n - i) % 2:
            v = (-v) % p
        W.append(pow(v, -1, p))
    T = n - K
    cur = [W[i] * Y[i] % p for i in range(n)]
    S = []
    for _ in range(T):
        S.append(sum(cur) % p)
        cur = [cur[i] * X[i] % p for i in range(n)]
    C, B, L, m, b = [1], [1], 0, 1, 1
    for nn in range(T):
        d = S[nn]
        for i in range(1, L + 1):
            d = (d + C[i] * S[nn - i]) % p
        if d == 0:
            m += 1
        else:
            T2 = C[:]
            coef = d * pow(b, -1, p) % p
            if len(C) < len(B) + m:
                C = C + [0] * (len(B) + m - len(C))
            for j in range(len(B)):
                C[j + m] = (C[j + m] - coef * B[j]) % p
            if 2 * L <= nn:
                L, B, b, m = nn + 1 - L, T2, d, 1
            else:
                m += 1
    while len(C) > 1 and C[-1] == 0:
        C.pop()
    return len(C) - 1, T // 2


# ----------------------------------------------------------------------------
# C kernel: nullspace of the multiplicity-3 interpolation matrix over GF(2^255-19)
# ----------------------------------------------------------------------------

C_SOURCE = r"""#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <omp.h>

typedef uint64_t u64;
typedef unsigned __int128 u128;

/* p = 2^255 - 19 */
static const u64 P[4] = {0xFFFFFFFFFFFFFFEDULL, 0xFFFFFFFFFFFFFFFFULL,
                         0xFFFFFFFFFFFFFFFFULL, 0x7FFFFFFFFFFFFFFFULL};

static inline void fadd(u64 r[4], const u64 a[4], const u64 b[4]) {
    u128 c = 0; u64 t[4];
    for (int i = 0; i < 4; i++) { c += (u128)a[i] + b[i]; t[i] = (u64)c; c >>= 64; }
    if (c) {
        u128 cc = 19;
        for (int i = 0; i < 4; i++) { cc += (u128)t[i]; t[i] = (u64)cc; cc >>= 64; }
        if (cc) { u128 c2 = 19; for (int i = 0; i < 4; i++) { c2 += (u128)t[i]; t[i] = (u64)c2; c2 >>= 64; } }
    }
    int ge = 1;
    for (int i = 3; i >= 0; i--) { if (t[i] > P[i]) { ge = 1; break; } if (t[i] < P[i]) { ge = 0; break; } }
    if (ge) { u64 br = 0; for (int i = 0; i < 4; i++) { u128 d = (u128)t[i] - P[i] - br; t[i] = (u64)d; br = (d >> 64) ? 1 : 0; } }
    for (int i = 0; i < 4; i++) r[i] = t[i];
}

static inline void fsub(u64 r[4], const u64 a[4], const u64 b[4]) {
    u64 t[4]; u64 br = 0;
    for (int i = 0; i < 4; i++) { u128 d = (u128)a[i] - b[i] - br; t[i] = (u64)d; br = (d >> 64) ? 1 : 0; }
    if (br) { u128 c = 0; for (int i = 0; i < 4; i++) { c += (u128)t[i] + P[i]; t[i] = (u64)c; c >>= 64; } }
    for (int i = 0; i < 4; i++) r[i] = t[i];
}

static inline void reduce8(u64 r[4], u64 v[8]) {
    /* fold 1 */
    u64 hi[5];
    hi[0]=(v[3]>>63)|(v[4]<<1); hi[1]=(v[4]>>63)|(v[5]<<1);
    hi[2]=(v[5]>>63)|(v[6]<<1); hi[3]=(v[6]>>63)|(v[7]<<1); hi[4]=(v[7]>>63);
    u64 lo3 = v[3]&0x7FFFFFFFFFFFFFFFULL;
    u64 t[6]={v[0],v[1],v[2],lo3,0,0};
    u128 c=0;
    for(int i=0;i<5;i++){ u128 tt=(u128)t[i]+(u128)hi[i]*19+c; t[i]=(u64)tt; c=tt>>64; }
    t[5]+= (u64)c;
    /* fold 2 */
    u64 h2 = (t[3]>>63)|(t[4]<<1);
    u64 h3 = (t[4]>>63)|(t[5]<<1);
    u64 l3 = t[3]&0x7FFFFFFFFFFFFFFFULL;
    u64 s[4]; u128 acc;
    acc=(u128)t[0]+(u128)h2*19; s[0]=(u64)acc; acc>>=64;
    acc+=(u128)t[1]; s[1]=(u64)acc; acc>>=64;
    acc+=(u128)t[2]; s[2]=(u64)acc; acc>>=64;
    acc+=(u128)l3; s[3]=(u64)acc; acc>>=64;
    if(acc){ u128 a2=(u128)s[0]+(u128)acc*19; s[0]=(u64)a2; acc=a2>>64;
             u128 a3=(u128)s[1]+acc; s[1]=(u64)a3; acc=a3>>64;
             a3=(u128)s[2]+acc; s[2]=(u64)a3; acc=a3>>64;
             a3=(u128)s[3]+acc; s[3]=(u64)a3; }
    if(h3){ u128 a2=(u128)s[0]+(u128)h3*19; s[0]=(u64)a2; a2>>=64;
            u128 a3=(u128)s[1]+a2; s[1]=(u64)a3; a2=a3>>64;
            a3=(u128)s[2]+a2; s[2]=(u64)a3; a2=a3>>64;
            a3=(u128)s[3]+a2; s[3]=(u64)a3; }
    int ge=1;
    for(int i=3;i>=0;i--){ if(s[i]>P[i]){ge=1;break;} if(s[i]<P[i]){ge=0;break;} }
    if(ge){ u64 br=0; for(int i=0;i<4;i++){ u128 d=(u128)s[i]-P[i]-br; s[i]=(u64)d; br=(d>>64)?1:0; } }
    for(int i=0;i<4;i++) r[i]=s[i];
}

static inline void fmul(u64 r[4], const u64 a[4], const u64 b[4]) {
    u64 v[8];
    memset(v, 0, sizeof(v));
    for (int i = 0; i < 4; i++) {
        u128 c = 0;
        for (int j = 0; j < 4; j++) {
            u128 t = (u128)a[i] * b[j] + v[i + j] + c;
            v[i + j] = (u64)t; c = t >> 64;
        }
        u128 t2 = (u128)v[i + 4] + c;
        v[i + 4] = (u64)t2;
        u128 c2 = t2 >> 64;
        int k = i + 5;
        while (c2 && k < 8) { u128 t3 = (u128)v[k] + c2; v[k] = (u64)t3; c2 = t3 >> 64; k++; }
    }
    reduce8(r, v);
}

static inline int fiszero(const u64 a[4]) { return !(a[0] | a[1] | a[2] | a[3]); }
static inline void fcopy(u64 r[4], const u64 a[4]) { r[0] = a[0]; r[1] = a[1]; r[2] = a[2]; r[3] = a[3]; }

static void finv(u64 r[4], const u64 a[4]) {
    u64 ee[4];
    ee[0] = 0xFFFFFFFFFFFFFFEBULL; /* p-2 */
    ee[1] = 0xFFFFFFFFFFFFFFFFULL;
    ee[2] = 0xFFFFFFFFFFFFFFFFULL;
    ee[3] = 0x7FFFFFFFFFFFFFFFULL;
    u64 res[4] = {1, 0, 0, 0}, base[4];
    fcopy(base, a);
    for (int bit = 0; bit < 255; bit++) {
        int limb = bit >> 6, off = bit & 63;
        if ((ee[limb] >> off) & 1) fmul(res, res, base);
        fmul(base, base, base);
    }
    fcopy(r, res);
}

static int n_pts, K, M, D, J, nu;
static u64 *xs, *ys;
static u64 *Mat;

#define ENT(i, k) (Mat + (((size_t)(i) * nu + (k)) * 4))

static void point_powers(int t, u64 *xp, u64 *yp) {
    u64 one[4] = {1,0,0,0};
    fcopy(xp, one);
    fcopy(yp, one);
    for (int i = 1; i <= D; i++) { u64 tmp[4]; fmul(tmp, xp + 4 * (i - 1), xs + 4 * t); fcopy(xp + 4 * i, tmp); }
    for (int j = 1; j <= J; j++) { u64 tmp[4]; fmul(tmp, yp + 4 * (j - 1), ys + 4 * t); fcopy(yp + 4 * j, tmp); }
}

int main(int argc, char **argv) {
    if (argc < 7) { fprintf(stderr, "usage: %s points.bin K m D out.txt npts [dump]\n", argv[0]); return 1; }
    K = atoi(argv[2]); M = atoi(argv[3]); D = atoi(argv[4]);
    J = D / (K - 1); nu = 0;
    for (int j = 0; j <= J; j++) nu += D - (K - 1) * j + 1;
    FILE *fp = fopen(argv[1], "rb");
    n_pts = atoi(argv[6]);
    xs = malloc(32 * (size_t)n_pts);
    ys = malloc(32 * (size_t)n_pts);
    if (fread(xs, 32, n_pts, fp) != (size_t)n_pts) { fprintf(stderr, "read err\n"); return 1; }
    if (fread(ys, 32, n_pts, fp) != (size_t)n_pts) { fprintf(stderr, "read err\n"); return 1; }
    fclose(fp);
    int neq = 0;
    for (int a = 0; a < M; a++) for (int b = 0; b + a < M; b++) neq++;
    neq *= n_pts;
    fprintf(stderr, "nu=%d neq=%d J=%d\n", nu, neq, J);
    Mat = calloc((size_t)neq * nu, 32);
    if (!Mat) { fprintf(stderr, "alloc fail\n"); return 1; }
    int *ci = malloc(sizeof(int) * (size_t)(J + 1) * (D + 1));
    int cnt = 0;
    for (int j = 0; j <= J; j++) for (int i = 0; i <= D - (K - 1) * j; i++) ci[j * (D + 1) + i] = cnt++;
    u64 *xp = calloc((size_t)(D + 1) * 4, 8), *yp = calloc((size_t)(J + 1) * 4, 8);
    int row = 0;
    for (int t = 0; t < n_pts; t++) {
        point_powers(t, xp, yp);
        for (int a = 0; a < M; a++) {
            for (int b = 0; b + a < M; b++) {
                for (int j = b; j <= J; j++) {
                    u64 cf[4] = {1, 0, 0, 0};
                    for (int q = 0; q < b; q++) { u64 tmp[4]; u64 kk[4] = {(u64)(j - q), 0, 0, 0}; fmul(tmp, cf, kk); fcopy(cf, tmp); }
                    for (int i = a; i <= D - (K - 1) * j; i++) {
                        u64 c2[4] = {1, 0, 0, 0};
                        for (int q = 0; q < a; q++) { u64 tmp[4]; u64 kk[4] = {(u64)(i - q), 0, 0, 0}; fmul(tmp, c2, kk); fcopy(c2, tmp); }
                        u64 v[4];
                        fmul(v, c2, cf);
                        fmul(v, v, xp + 4 * (i - a));
                        fmul(v, v, yp + 4 * (j - b));
                        fcopy(ENT(row, ci[j * (D + 1) + i]), v);
                    }
                }
                row++;
            }
        }
        if ((t & 127) == 0) fprintf(stderr, "built %d/%d\r", t, n_pts);
    }
    fprintf(stderr, "\nmatrix built\n");
    if (argc > 7 && argv[7][0] == 'd') {
        FILE *df = fopen("matdump.txt", "w");
        fprintf(df, "%d %d\n", neq, nu);
        for (int i = 0; i < neq; i++) for (int k = 0; k < nu; k++) {
            u64 *e = ENT(i, k);
            fprintf(df, "%016llx%016llx%016llx%016llx\n", (unsigned long long)e[3], (unsigned long long)e[2], (unsigned long long)e[1], (unsigned long long)e[0]);
        }
        fclose(df);
        fprintf(stderr, "dumped\n");
        return 0;
    }
    int *pivcol = malloc(sizeof(int) * neq);
    int npiv = 0, r = 0;
    for (int c = 0; c < nu && r < neq; c++) {
        int pr = -1;
        for (int i = r; i < neq; i++) if (!fiszero(ENT(i, c))) { pr = i; break; }
        if (pr < 0) continue;
        if (pr != r) {
            for (int k = 0; k < nu; k++) {
                u64 t0[4]; fcopy(t0, ENT(r, k));
                fcopy(ENT(r, k), ENT(pr, k));
                fcopy(ENT(pr, k), t0);
            }
        }
        u64 inv[4];
        finv(inv, ENT(r, c));
        for (int k = c; k < nu; k++) { u64 tmp[4]; fmul(tmp, ENT(r, k), inv); fcopy(ENT(r, k), tmp); }
        pivcol[npiv++] = c;
        u64 *Rr = ENT(r, 0);
#pragma omp parallel for schedule(dynamic, 8)
        for (int i = r + 1; i < neq; i++) {
            u64 f[4];
            fcopy(f, ENT(i, c));
            if (fiszero(f)) continue;
            u64 *Ri = ENT(i, 0);
            for (int k = c; k < nu; k++) {
                u64 t2[4], *dst = Ri + 4 * k, *src = Rr + 4 * k;
                fmul(t2, f, src);
                fsub(dst, dst, t2);
            }
        }
        r++;
        if ((r & 31) == 0) fprintf(stderr, "elim row %d col %d\r", r, c);
    }
    fprintf(stderr, "\nrank=%d nullity=%d\n", npiv, nu - npiv);
    int nullity = nu - npiv;
    int *is_piv = calloc(nu, sizeof(int));
    for (int i = 0; i < npiv; i++) is_piv[pivcol[i]] = 1;
    FILE *out = fopen(argv[5], "w");
    fprintf(out, "%d %d %d\n", nu, J, nullity);
    int wrote = 0;
    for (int fc = 0; fc < nu; fc++) {
        if (is_piv[fc]) continue;
        u64 *v = calloc((size_t)nu * 4, 8);
        v[4 * fc] = 1;
        for (int i = npiv - 1; i >= 0; i--) {
            int c = pivcol[i];
            u64 acc[4] = {0, 0, 0, 0};
            for (int k = c + 1; k < nu; k++) {
                u64 t2[4];
                fmul(t2, ENT(i, k), v + 4 * k);
                fadd(acc, acc, t2);
            }
            u64 neg[4] = {0, 0, 0, 0};
            fsub(neg, neg, acc);
            fcopy(v + 4 * c, neg);
        }
        for (int k = 0; k < nu; k++) {
            u64 *e = v + 4 * k;
            fprintf(out, "%016llx%016llx%016llx%016llx\n", (unsigned long long)e[3], (unsigned long long)e[2], (unsigned long long)e[1], (unsigned long long)e[0]);
        }
        wrote++;
        free(v);
        if (wrote >= 300) break;
    }
    fclose(out);
    fprintf(stderr, "wrote %d basis vectors\n", wrote);
    return 0;
}
"""


def limb_pack(v):
    """255-bit int -> 4 little-endian uint64 limbs, as raw bytes."""
    return b"".join(((v >> (64 * i)) & (2**64 - 1)).to_bytes(8, "little") for i in range(4))


def build_kernel(js_path, workdir):
    d = json.load(open(js_path))
    sh = d["shares"]
    pts = os.path.join(workdir, "points.bin")
    with open(pts, "wb") as fh:
        fh.write(b"".join(limb_pack(s[0]) for s in sh))
        fh.write(b"".join(limb_pack(int(s[1])) for s in sh))
    csrc = os.path.join(workdir, "gs.c")
    with open(csrc, "w") as fh:
        fh.write(C_SOURCE)
    exe = os.path.join(workdir, "gs")
    subprocess.run(["gcc", "-O3", "-march=native", "-fopenmp", "-o", exe, csrc], check=True)
    kernel = os.path.join(workdir, "kernel.txt")
    print("[*] building + solving 6000x6001 system over GF(2^255-19) ...", file=sys.stderr)
    subprocess.run([exe, pts, str(K), str(M), str(D), kernel, str(len(sh))], check=True)
    return kernel


def main(argv):
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    js_path = argv[1]
    kernel_path, workdir = None, "gs_work"
    for i, a in enumerate(argv):
        if a == "--kernel":
            kernel_path = argv[i + 1]
        if a == "--workdir":
            workdir = argv[i + 1]
    os.makedirs(workdir, exist_ok=True)
    random.seed(0xC0FFEE)

    d = json.load(open(js_path))
    p = int(d["p"])
    ct = bytes.fromhex(d["ciphertext"])
    X = [s[0] for s in d["shares"]]
    Y = [int(s[1]) for s in d["shares"]]
    n = len(X)
    print(f"[*] p = 2^255-19 = {p == 2**255 - 19}, {n} shares, threshold {K}", file=sys.stderr)

    deg, cap = bw_degree(X, Y, p)
    print(f"[!] Berlekamp-Welch/BM error locator degree = {deg} (capacity {cap}) -> "
          f"way more than {cap} bad shares, plain RS decoding is out", file=sys.stderr)

    if kernel_path is None:
        kernel_path = build_kernel(js_path, workdir)

    lines = open(kernel_path).read().split("\n")
    nu, J, nullity = map(int, lines[0].split())
    print(f"[*] kernel: nu={nu} y-deg={J} nullity={nullity}", file=sys.stderr)
    cols = [(i, j) for j in range(J + 1) for i in range(D - (K - 1) * j + 1)]
    assert len(cols) == nu

    best = None
    for vi in range(nullity):
        vec = [int(x, 16) for x in lines[1 + vi * nu:1 + (vi + 1) * nu]]
        Q = vec_to_Q(vec, cols, J, p)
        for f in roth_ruckenstein(Q, K - 1, p):
            if not q_eval_zero(Q, f, J, p):
                continue
            ag = sum(1 for i in range(n) if poly_val(f, X[i], p) == Y[i])
            print(f"[*] kernel[{vi}]: degree-40 factor, agrees with {ag}/{n} shares", file=sys.stderr)
            if best is None or ag > best[0]:
                best = (ag, ptrim(f))
        if best and best[0] > 41:
            break
    if best is None:
        print("[!] no factor found", file=sys.stderr)
        return 1

    ag, f = best
    secret = poly_val(f, 0, p)
    print(f"[*] f(0) = {secret:064x}", file=sys.stderr)
    print(f"[*] bad shares = {n - ag}, good shares = {ag} (GS radius n - sqrt(nk) = "
          f"{n - int((n * (K - 1)) ** 0.5)})", file=sys.stderr)

    for t in range(4):                       # secret may be f(0) + t*p, p ~ 2^255
        val = secret + t * p
        if val >= 2**256:
            continue
        key = val.to_bytes(32, "big")
        try:
            pt = Padding.unpad(AES.new(key, AES.MODE_ECB).decrypt(ct), 16)
        except Exception:
            continue
        if pt.startswith(b"idk{"):
            sys.stdout.write(pt.decode() + "\n")
            return 0
    print("[!] no key candidate decrypted", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
