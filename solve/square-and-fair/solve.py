#!/usr/bin/env python3
"""Square_and_Fair solver — exact reconstruction of the 6x6 Playfair square.

Pipeline
--------
1. Read the handout; sanity-check the cipher ID (504-symbol alnum stream,
   no doubled symbol inside any even/odd digraph -> Playfair).
2. Plant the challenge body text as known plaintext (recovered beforehand
   by a quadgram-guided annealing run on a small crib set; see writeup).
   This yields 124 unique plaintext-digraph -> ciphertext-digraph
   constraints.
3. Reduce the constraints logically: for each constraint the Playfair
   geometry links the rows/columns of the involved symbols
     rectangle : row(p1)=row(c1)  col(p1)=col(c2)
                 row(p2)=row(c2)  col(p2)=col(c1)
     same row  : all four rows equal, col(c)=col(p)+1 (offset)
     same col  : all four cols equal, row(c)=row(p)+1 (offset)
   Union-find over the 72 (axis, symbol) atoms with backtracking over the
   3 possible cases per constraint; injectivity of (rowGroup,colGroup)
   cells prunes wrong branches.
4. Complete the row/column partitions to 6 groups of 6, use the collected
   successor constraints to order the groups, assemble the square and
   verify ALL constraints.
5. Decrypt, re-encrypt to verify, print the flag.

usage:  python3 solve.py ciphertext.txt
stdout: the flag
stderr: progress + verification
"""
import sys
import time

ALPHA = "abcdefghijklmnopqrstuvwxyz0123456789"

# Known plaintext: challenge body as read out of the first-stage annealing
# run.  (ciphertext snippet with original punctuation, plaintext snippet)
PLANTS = [
    ("vgf lwi0rsxe bxlcne si s rfvgfg no irbeol-lrz rehb4tvqee uh2fmlog cz "
     "bjuekri vjmikq1gmf ue 2765",
     "the playfair cipher is a method of secret-key encryption invented by "
     "charles wheatstone in 1854"),
    ("ql wqlri xkq murf oenr tefb tps3mxse, vjf tenrnloc xkq aio",
     "it takes its name from lord playfair, who promoted its use"),
    ("lcn levdfe fmbe0kkq wxseq re djumsglfer, ymnvm si cxbomji, aixoh s "
     "iuasmo cesp dnerfp denj m lr3knec",
     "the cipher encrypts pairs of characters, known as digrams, using a "
     "square grid formed from a keyword"),
    ("fijd vsxe sq kmsruonerfc jsirg fe ukq tfixlqnmi xo vcn boxc. vgxi "
     "rfvgfg efhxlcq kcn foofglulfmriq re dnmlnovqemup eefuafmbz umiw4rxi "
     "umg hfmfeiwkz efuaseri rnef levdfeloqp one bb4tvumiw4rxi",
     "each pair is transformed based on its positions in the grid. this "
     "method reduces the effectiveness of conventional frequency analysis "
     "and generally requires more ciphertext for cryptanalysis"),
    ("tps3mxse umc x teln iuasefr, kqv s col 1rx'h zelr vgxi telmebsif "
     "owij oneo ljum ur2vguec okic",
     "playfair and i love squares, but i bet you'd like this lowercase "
     "flag more than anything else"),
]

def log(*a):
    print(*a, file=sys.stderr)

def clean(s):
    return "".join(c for c in s if c.isalnum())

def enc_pair(sq, pos, a, b):
    i1, i2 = pos[a], pos[b]
    r1, c1 = divmod(i1, 6)
    r2, c2 = divmod(i2, 6)
    if r1 == r2:
        return sq[r1 * 6 + (c1 + 1) % 6], sq[r2 * 6 + (c2 + 1) % 6]
    if c1 == c2:
        return sq[((r1 + 1) % 6) * 6 + c1], sq[((r2 + 1) % 6) * 6 + c2]
    return sq[r1 * 6 + c2], sq[r2 * 6 + c1]

def dec_stream(sq, S):
    pos = {c: i for i, c in enumerate(sq)}
    out = []
    for i in range(0, len(S), 2):
        i1, i2 = pos[S[i]], pos[S[i + 1]]
        r1, c1 = divmod(i1, 6)
        r2, c2 = divmod(i2, 6)
        if r1 == r2:
            out += [sq[r1 * 6 + (c1 + 5) % 6], sq[r2 * 6 + (c2 + 5) % 6]]
        elif c1 == c2:
            out += [sq[((r1 + 5) % 6) * 6 + c1], sq[((r2 + 5) % 6) * 6 + c2]]
        else:
            out += [sq[r1 * 6 + c2], sq[r2 * 6 + c1]]
    return "".join(out)

# ---------------- union-find with undo over (axis, symbol) atoms ----------
class UF:
    def __init__(self):
        self.par = {}
        self.sz = {}
        self.log = []
    def add(self, x):
        self.par[x] = x
        self.sz[x] = 1
    def find(self, x):
        while self.par[x] != x:
            x = self.par[x]
        return x
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            self.log.append(None)
            return True
        if self.sz[ra] < self.sz[rb]:
            ra, rb = rb, ra
        self.par[rb] = ra
        self.sz[ra] += self.sz[rb]
        self.log.append((ra, rb))
        return self.sz[ra] <= 6          # a row/col group holds only 6
    def mark(self):
        return len(self.log)
    def rollback(self, m):
        while len(self.log) > m:
            u = self.log.pop()
            if u:
                ra, rb = u
                self.par[rb] = rb
                self.sz[ra] -= self.sz[rb]

def binpack_all(groups, target=6):
    """yield all merges of `groups` into exactly `target` bins of size `target`"""
    groups = sorted(groups, key=len, reverse=True)
    if sum(len(g) for g in groups) != target * target:
        return
    bins = []
    def rec(i):
        if i == len(groups):
            if len(bins) == target:
                yield tuple(tuple(b) for b in bins)
            return
        g = groups[i]
        for b in range(len(bins)):
            if len(bins[b]) + len(g) <= target:
                bins[b] += g
                yield from rec(i + 1)
                del bins[b][len(bins[b]) - len(g):]
        if len(bins) < target:
            bins.append(list(g))
            yield from rec(i + 1)
            bins.pop()
    yield from rec(0)

def perm_ids_from_offsets(offs):
    """permutations of {0..5} with idx(B) == idx(A)+1 (mod 6) for offs."""
    import itertools
    good = []
    for perm in itertools.permutations(range(6)):
        p = {g: i for i, g in enumerate(perm)}
        if all(p[b] == (p[a] + 1) % 6 for a, b in offs):
            good.append(perm)
    return good

def solve_square(cons):
    """exact reconstruction from plaintext->ciphertext digraph constraints"""
    items = list(cons.items())
    # greedy chaining: process constraints sharing symbols first
    remaining = list(items)
    ordered = []
    seen = set()
    while remaining:
        bi, bg = 0, -1
        for i, ((a, b), _) in enumerate(remaining):
            g = (a in seen) + (b in seen)
            if g > bg:
                bg, bi = g, i
        (a, b), ct = remaining.pop(bi)
        ordered.append(((a, b), ct))
        seen.add(a); seen.add(b)

    uf = UF()
    for s in ALPHA:
        uf.add(('r', s)); uf.add(('c', s))

    def cells_ok():
        seen_cells = set()
        for s in ALPHA:
            key = (uf.find(('r', s)), uf.find(('c', s)))
            if key in seen_cells:
                return False
            seen_cells.add(key)
        return True

    def leaf_ok(offs):
        """build partitions, complete, order, verify -> square or None"""
        rows = {}; cols = {}
        for s in ALPHA:
            rows.setdefault(uf.find(('r', s)), set()).add(s)
            cols.setdefault(uf.find(('c', s)), set()).add(s)
        rgroups = list(rows.values()); cgroups = list(cols.values())
        for rbins in binpack_all(rgroups):
            rroot = {s: gi for gi, g in enumerate(rbins) for s in g}
            row_offs = [(rroot[x], rroot[y]) for ax, x, y in offs if ax == 'r']
            row_perms = perm_ids_from_offsets(row_offs)
            for cbins in binpack_all(cgroups):
                croot = {s: gi for gi, g in enumerate(cbins) for s in g}
                col_offs = [(croot[x], croot[y]) for ax, x, y in offs if ax == 'c']
                col_perms = perm_ids_from_offsets(col_offs)
                for rp in row_perms:
                    for cp in col_perms:
                        rpos = {b: i for i, b in enumerate(rp)}
                        cpos = {b: i for i, b in enumerate(cp)}
                        sq = [None] * 36
                        for s in ALPHA:
                            sq[rpos[rroot[s]] * 6 + cpos[croot[s]]] = s
                        if None in sq or len(set(sq)) != 36:
                            continue
                        pos = {c: i for i, c in enumerate(sq)}
                        if all(enc_pair(sq, pos, a, b) == ct
                               for (a, b), ct in items):
                            return ''.join(sq)
        return None

    def dfs(i, offs):
        if i == len(ordered):
            return leaf_ok(offs)
        (a, b), (c, d) = ordered[i]
        for case in (0, 1, 2):
            m = uf.mark()
            new_offs = list(offs)
            ok = True
            if case == 0:      # rectangle
                ok = uf.union(('r', a), ('r', c)) and uf.union(('r', b), ('r', d))
                ok = ok and uf.union(('c', a), ('c', d)) and uf.union(('c', b), ('c', c))
            elif case == 1:    # same row
                ok = uf.union(('r', a), ('r', b))
                ok = ok and uf.union(('r', a), ('r', c)) and uf.union(('r', a), ('r', d))
                new_offs += [('c', a, c), ('c', b, d)]
            else:              # same column
                ok = uf.union(('c', a), ('c', b))
                ok = ok and uf.union(('c', a), ('c', c)) and uf.union(('c', a), ('c', d))
                new_offs += [('r', a, c), ('r', b, d)]
            if ok and cells_ok():
                r = dfs(i + 1, new_offs)
                if r is not None:
                    return r
            uf.rollback(m)
        return None

    return dfs(0, [])

def main():
    t0 = time.time()
    path = sys.argv[1] if len(sys.argv) > 1 else "ciphertext.txt"
    text = open(path).read()

    soff = [i for i, c in enumerate(text) if c.isalnum()]
    S = clean(text)
    N = len(S)
    log(f"[*] handout: {len(text)} bytes, alnum stream {N} chars")
    assert len(set(S)) <= 36 and set(S) <= set(ALPHA)

    doubles = [k for k in range(N // 2) if S[2 * k] == S[2 * k + 1]]
    assert not doubles, "doubled symbol inside a digraph -> wrong pairing"
    log("[*] cipher check: 0 doubled symbols in "
        f"{N // 2} digraphs (Playfair, even/odd alignment)")

    PT = [None] * N
    sof = {o: k for k, o in enumerate(soff)}
    for ct_sub, pt_sub in PLANTS:
        idx = text.find(ct_sub)
        assert idx >= 0, f"snippet not found: {ct_sub[:40]!r}"
        st = sof[idx]
        pt = clean(pt_sub)
        assert len(pt) == len(clean(ct_sub))
        for j, ch in enumerate(pt):
            assert PT[st + j] is None or PT[st + j] == ch
            PT[st + j] = ch
    cons = {}
    for k in range(N // 2):
        a, b = PT[2 * k], PT[2 * k + 1]
        if a is not None and b is not None:
            key, val = (a, b), (S[2 * k], S[2 * k + 1])
            assert key not in cons or cons[key] == val, "constraint conflict"
            cons[key] = val
    cons = {k: tuple(v) for k, v in cons.items()}
    log(f"[*] known plaintext: {sum(x is not None for x in PT)}/{N} chars "
        f"-> {len(cons)} digraph constraints")

    sq = solve_square(cons)
    assert sq, "square not recovered"
    log(f"[*] square recovered, all {len(cons)} constraints satisfied "
        f"({time.time() - t0:.1f}s):")
    for r in range(6):
        log("    " + " ".join(sq[r * 6:(r + 1) * 6]))

    pt_stream = dec_stream(sq, S)
    enc_pos = {c: i for i, c in enumerate(sq)}
    re_ct = "".join("".join(enc_pair(sq, enc_pos, pt_stream[i], pt_stream[i + 1]))
                    for i in range(0, N, 2))
    assert re_ct == S, "re-encryption mismatch"
    log("[*] verified: re-encrypting the plaintext reproduces the ciphertext")

    plain, k = [], 0
    for c in text:
        if c.isalnum():
            plain.append(pt_stream[k]); k += 1
        else:
            plain.append(c)
    plain = "".join(plain)
    log("[*] plaintext:\n" + plain)

    import re
    flag = re.search(r"\w+\{[^}]*\}", plain).group(0)
    print(flag)

if __name__ == "__main__":
    main()
