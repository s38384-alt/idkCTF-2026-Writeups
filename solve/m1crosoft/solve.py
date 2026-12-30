#!/usr/bin/env python3
"""Solver for M1cro$oft.

Usage: python3 solve.py <sheet.xlsx>

stdout: only the flag. Everything else goes to stderr.
Pipeline: parse the spreadsheet circuit -> replay it concretely ->
symbolic frame-bit pass -> block-end SAT encoding -> concrete verify.
"""
import sys, os, re, time, hashlib, zipfile
import xml.etree.ElementTree as ET
import numpy as np
import numba

def log(*a):
    print(*a, file=sys.stderr, flush=True)

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
GATE_ROWS = list(range(1413, 15679))
NG = len(GATE_ROWS)

# ---------------------------------------------------------------- parsing
def parse_sheet(path):
    with zipfile.ZipFile(path) as z:
        root = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    cells, vals = {}, {}
    for row in root.findall('.//m:row', NS):
        for c in row.findall('m:c', NS):
            ref = c.attrib.get('r')
            f = c.find('m:f', NS); v = c.find('m:v', NS)
            if f is not None: cells[ref] = f.text
            if v is not None: vals[ref] = v.text
    J = np.array([int(vals[f'J{r}']) for r in range(22, 3704)], dtype=np.int64)
    assert len(J) == 3682

    def code(cell):  # B23-28 primaries, B721-1412 state, B1413+ gates
        m = re.match(r'([A-Z]+)(\d+)', cell); col, row = m.group(1), int(m.group(2))
        assert col == 'B', cell
        if 23 <= row <= 28: return row - 23
        if 721 <= row <= 1412: return 6 + (row - 721)
        if 1413 <= row <= 15678: return 6 + 692 + (row - 1413)
        raise ValueError(cell)

    ops = np.zeros(NG, dtype=np.int64)
    inp = np.full((NG, 2), -1, dtype=np.int64)
    for i, r in enumerate(GATE_ROWS):
        f = cells[f'B{r}']; ins = re.findall(r'B\d+', f)
        if f.startswith('--NOT(AND('):   ops[i] = 1; inp[i] = code(ins[0]), code(ins[1])
        elif f.startswith('--NOT(OR('): ops[i] = 2; inp[i] = code(ins[0]), code(ins[1])
        elif f.startswith('--NOT('):    ops[i] = 0; inp[i, 0] = code(ins[0])
        else: raise ValueError((r, f))
    srcA = np.array([int(re.search(r'>=83\),B(\d+),', cells[f'B{r}']).group(1)) - 1413
                     for r in range(29, 721)], dtype=np.int64)
    assert len(srcA) == 692
    return J, ops, inp, srcA

def make_inputs(J, lane=0, route=None):
    P = np.zeros((3684, 6), dtype=np.int64)
    for p in range(3684):
        P[p, 1] = 1 if p == 0 else 0                 # B24 pulse
        jval = int(J[p - 1]) if 1 <= p <= 3682 else 0
        P[p, 2], P[p, 3], P[p, 4] = (jval >> 2) & 1, (jval >> 1) & 1, jval & 1  # B25-27
        if route is not None:                        # B28: route bit of current block
            idx = 1 if p == 0 else (p - 1) // 57 + 1
            P[p, 5] = 1 if route[max(1, min(64, idx)) - 1] == 'B' else 0
        else:
            P[p, 5] = lane & 1
    return P

@numba.njit
def run_sim(ops, inp, srcA, prim_inputs, record_bits):
    ng = ops.shape[0]; nframes = prim_inputs.shape[0]
    vals = np.zeros(6 + 692 + ng, dtype=np.int64)
    state = np.zeros(692, dtype=np.int64)
    out = np.zeros((nframes, record_bits), dtype=np.int64)
    for p in range(nframes):
        for i in range(record_bits): out[p, i] = state[i]
        for i in range(6): vals[i] = prim_inputs[p, i]
        for i in range(692): vals[6 + i] = state[i]
        for g in range(ng):
            op = ops[g]
            if op == 0:   vals[698 + g] = 1 - vals[inp[g, 0]]
            elif op == 1: vals[698 + g] = 1 - (vals[inp[g, 0]] & vals[inp[g, 1]])
            else:         vals[698 + g] = 1 - (vals[inp[g, 0]] | vals[inp[g, 1]])
        for i in range(692): state[i] = vals[698 + srcA[i]]
    return out

def ancestors(target_code, ops, inp):
    seen, stack = set(), [target_code]
    while stack:
        c = stack.pop()
        if c >= 698 and c not in seen:
            seen.add(c); g = c - 698
            for k in range(2):
                if ops[g] == 0 and k == 1: continue
                stack.append(int(inp[g, k]))
    return sorted(seen)

def union_ancestors(bits, srcA, ops, inp):
    s = set()
    for idx in bits: s |= set(ancestors(698 + int(srcA[idx]), ops, inp))
    return sorted(s)

# ---------------------------------------------------------------- BDD
class BDD:
    def __init__(self, nvar=64):
        self.var = [nvar, nvar]; self.lo = [0, 0]; self.hi = [0, 0]
        self.uniq = {}; self.not_memo = {}; self.and_memo = {}; self.or_memo = {}; self.xor_memo = {}
    def mk(self, v, lo, hi):
        if lo == hi: return lo
        key = (v, lo, hi); n = self.uniq.get(key)
        if n is None:
            n = len(self.var); self.uniq[key] = n
            self.var.append(v); self.lo.append(lo); self.hi.append(hi)
        return n
    def varbdd(self, i): return self.mk(i, 0, 1)
    def neg(self, a):
        if a < 2: return 1 - a
        r = self.not_memo.get(a)
        if r is None:
            r = self.mk(self.var[a], self.neg(self.lo[a]), self.neg(self.hi[a])); self.not_memo[a] = r
        return r
    def apply(self, op, a, b):
        if op == 'and':
            if a == 0 or b == 0: return 0
            if a == 1: return b
            if b == 1: return a
            if a == b: return a
            if a == self.neg(b): return 0
            memo = self.and_memo
        elif op == 'or':
            if a == 1 or b == 1: return 1
            if a == 0: return b
            if b == 0: return a
            if a == b: return a
            if a == self.neg(b): return 1
            memo = self.or_memo
        else:
            if a == 0: return b
            if b == 0: return a
            if a == 1: return self.neg(b)
            if b == 1: return self.neg(a)
            if a == b: return 0
            if a == self.neg(b): return 1
            memo = self.xor_memo
        if a > b: a, b = b, a
        key = (a, b); r = memo.get(key)
        if r is not None: return r
        va, vb = self.var[a], self.var[b]; v = min(va, vb)
        alo, ahi = (self.lo[a], self.hi[a]) if va == v else (a, a)
        blo, bhi = (self.lo[b], self.hi[b]) if vb == v else (b, b)
        r = self.mk(v, self.apply(op, alo, blo), self.apply(op, ahi, bhi)); memo[key] = r
        return r
    def AND(self, a, b): return self.apply('and', a, b)
    def OR(self, a, b): return self.apply('or', a, b)
    def NAND(self, a, b): return self.neg(self.AND(a, b))
    def NOR(self, a, b): return self.neg(self.OR(a, b))

def eval_union_bdd(B, anc, get_state, prims, ops, inp):
    vals = {}
    def get(c):
        if c < 6: return prims[c]
        if c < 698: return get_state(c - 6)
        return vals[c]
    for code in anc:
        g = code - 698; op = int(ops[g])
        if op == 0:   vals[code] = B.neg(get(int(inp[g, 0])))
        elif op == 1: vals[code] = B.NAND(get(int(inp[g, 0])), get(int(inp[g, 1])))
        else:         vals[code] = B.NOR(get(int(inp[g, 0])), get(int(inp[g, 1])))
    return vals

# ---------------------------------------------------------------- SAT encoder
ROUTE_OFF = 1000  # route block i -> SAT var ROUTE_OFF+i (never collides with constants 0/1)
class Enc:
    def __init__(self):
        self.clauses = []; self.nv = ROUTE_OFF + 64
    def newvar(self):
        self.nv += 1; return self.nv
    @staticmethod
    def NEG(a): return 1 - a if a in (0, 1) else -a
    def NAND(self, a, b):
        if a == 0 or b == 0: return 1
        if a == 1: return self.NEG(b)
        if b == 1: return self.NEG(a)
        if a == b: return self.NEG(a)
        if a == -b: return 1
        y = self.newvar(); self.clauses += [[-y, -a, -b], [y, a], [y, b]]; return y
    def NOR(self, a, b):
        if a == 1 or b == 1: return 0
        if a == 0: return self.NEG(b)
        if b == 0: return self.NEG(a)
        if a == b: return self.NEG(a)
        if a == -b: return 0
        y = self.newvar(); self.clauses += [[-y, -a], [-y, -b], [y, a, b]]; return y
    def eval_gates(self, anc, get_state, prims, ops, inp):
        vals = {}
        def get(c):
            if c < 6: return prims[c]
            if c < 698: return get_state(c - 6)
            return vals[c]
        for code in anc:
            g = code - 698; op = int(ops[g])
            if op == 0:   vals[code] = self.NEG(get(int(inp[g, 0])))
            elif op == 1: vals[code] = self.NAND(get(int(inp[g, 0])), get(int(inp[g, 1])))
            else:         vals[code] = self.NOR(get(int(inp[g, 0])), get(int(inp[g, 1])))
        return vals

def main():
    if len(sys.argv) != 2:
        log(f"usage: {sys.argv[0]} <sheet.xlsx>"); return 2
    t0 = time.time()
    J, ops, inp, srcA = parse_sheet(sys.argv[1])
    log(f"parsed: {NG} gates, J symbols={len(J)}")

    # concrete baseline (lane 0 = route bit constantly 0)
    OUT0 = run_sim(ops, inp, srcA, make_inputs(J, lane=0), 692)
    log(f"lane0 baseline done [{time.time()-t0:.1f}s]")

    # ---- symbolic frame-bit pass (non-frame bits pinned to lane0 row)
    B = BDD(64)
    P_A = make_inputs(J, route="A" * 64)
    FRAME_BITS = sorted(set(list(range(20, 57)) + list(range(63, 67)) + [71]
                            + list(range(72, 93)) + list(range(13, 20)) + [329]
                            + list(range(330, 350)) + [342, 343, 590, 591, 592]))
    frame_anc = union_ancestors(FRAME_BITS, srcA, ops, inp)
    bd = {i: 0 for i in FRAME_BITS}
    end_bdds = {}
    for p in range(3649):
        if p % 57 == 0 and p > 0:
            end_bdds[p] = dict(bd)
        row = OUT0[p]
        def get_state(i, row=row):
            v = bd.get(i)
            return v if v is not None else int(row[i])
        b = 0 if p == 0 else min(63, (p - 1) // 57)
        prims = [0, int(P_A[p, 1]), int(P_A[p, 2]), int(P_A[p, 3]), int(P_A[p, 4]), B.varbdd(b)]
        vals = eval_union_bdd(B, frame_anc, get_state, prims, ops, inp)
        for idx in FRAME_BITS:
            bd[idx] = vals[698 + int(srcA[idx])]
    log(f"frame BDD pass done: {len(B.var)} nodes [{time.time()-t0:.1f}s]")

    def decode_bdd(a):
        if a < 2: return a
        v, lo, hi = B.var[a], B.lo[a], B.hi[a]
        if lo == 0 and hi == 1: return ROUTE_OFF + v
        if lo == 1 and hi == 0: return -(ROUTE_OFF + v)
        raise ValueError("complex frame BDD at a block end (abstraction invalid)")

    # ---- SAT encoding over block-end transitions of TRACK bits
    TRACK = sorted(set([67, 68, 69, 70] + list(range(93, 117)) + list(range(129, 329))
                       + list(range(593, 642)) + list(range(642, 692))))
    track_anc = union_ancestors(TRACK, srcA, ops, inp)
    next12_root = 698 + int(srcA[12])
    final_anc = ancestors(next12_root, ops, inp)
    enc = Enc()
    boundary = {idx: 0 for idx in TRACK}
    sig12 = None
    for b in range(63):
        p = 57 * (b + 1)
        fbsig = {idx: decode_bdd(a) for idx, a in end_bdds[p].items()}
        row = OUT0[p]
        def get_state(i, fb=fbsig, row=row, bnd=boundary):
            if i in bnd: return bnd[i]
            if i in fb: return fb[i]
            return int(row[i])
        prims = [0, int(P_A[p, 1]), int(P_A[p, 2]), int(P_A[p, 3]), int(P_A[p, 4]), ROUTE_OFF + b]
        vals = enc.eval_gates(track_anc, get_state, prims, ops, inp)
        boundary = {idx: vals[698 + int(srcA[idx])] for idx in TRACK}
        if b == 62:  # boundary now holds state_3648 TRACK values; evaluate drain at p=3648
            fbsig64 = {idx: decode_bdd(a) for idx, a in end_bdds[3648].items()}
            row64 = OUT0[3648]
            def get_state64(i, fb=fbsig64, row=row64, bnd=boundary):
                if i in bnd: return bnd[i]
                if i in fb: return fb[i]
                return int(row[i])
            prims64 = [0, int(P_A[3648, 1]), int(P_A[3648, 2]), int(P_A[3648, 3]),
                       int(P_A[3648, 4]), ROUTE_OFF + 63]
            vals64 = enc.eval_gates(final_anc, get_state64, prims64, ops, inp)
            sig12 = vals64[next12_root]
    log(f"SAT encoding built: {len(enc.clauses)} clauses [{time.time()-t0:.1f}s]")
    if sig12 == 0:
        log("next12 is constant 0 -- no route sets drain"); return 1
    route = "A" * 64
    if sig12 != 1:
        try:
            from pysat.solvers import Cadical153 as Solver
        except ImportError:
            from pysat.solvers import Glucose4 as Solver
        s = Solver(bootstrap_with=enc.clauses + [[sig12]])
        ok = s.solve()
        if not ok:
            log("SAT: UNSAT"); return 1
        model = {abs(v): v > 0 for v in s.get_model()}; s.delete()
        route = ''.join('B' if model.get(ROUTE_OFF + i, False) else 'A' for i in range(64))
    log(f"route: {route} [{time.time()-t0:.1f}s]")

    # ---- concrete verification + readout
    out = run_sim(ops, inp, srcA, make_inputs(J, route=route), 692)
    hexbytes, valid = [], 0
    for p in range(3650, 3682):
        if int(out[p, 3]):
            valid += 1
            hexbytes.append(sum(int(out[p, 4 + i]) << i for i in range(8)))
    log(f"valid captures: {valid}, drain frames: {int(out[:, 12].sum())}")
    if valid != 32:
        log("verification failed: expected 32 valid captures"); return 1
    flag = "idk{" + ''.join(f"{b:02x}" for b in hexbytes) + "}"
    log(f"flag len={len(flag)} sha256={hashlib.sha256(flag.encode()).hexdigest()}")
    print(flag)
    return 0

if __name__ == "__main__":
    sys.exit(main())
