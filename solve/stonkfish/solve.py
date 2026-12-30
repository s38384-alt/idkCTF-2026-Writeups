#!/usr/bin/env python3
"""Stonkfish seed recovery.

Usage: python3 solve.py <stonkfish.c> <stonkfish-games.txt>
  stonkfish-games.txt is a console capture of the broadcast page
  (move-list snapshots separated by ---SNAPSHOT---).
Stdout: the 32-hex-char seed only. All diagnostics go to stderr.
Requires: gcc, python-chess (pip install python-chess).

Idea: per game the site sets Opponent to that game's opponent name and
resets the PRNG, so state0 = Seed * trunc128(SHA256(opponent)) in
GF(2^128). Each engine move leaks one bit (AND of two LFSR outputs).
Ones give linear equations in the Seed; solve and verify all bits.
"""
import hashlib
import re
import subprocess
import sys
import tempfile
from collections import Counter

import chess

MASK128 = (1 << 128) - 1
REDUCTION = 0x87


def log(*a):
    print(*a, file=sys.stderr, flush=True)


# ---------- GF(2^128) / PRNG, mirroring stonkfish.c ----------
def gf2_mul(a, b):
    res = 0
    for _ in range(128):
        if b & 1:
            res ^= a
        b >>= 1
        msb = (a >> 127) & 1
        a = (a << 1) & MASK128
        if msb:
            a ^= REDUCTION
    return res


def hash_opponent(opponent):
    h = int.from_bytes(hashlib.sha256(opponent.encode()).digest()[:16], "big")
    return h if h else 1


def parity(x):
    return bin(x).count("1") & 1


def symbolic_and_forms(n):
    """(u_mask, v_mask) over state0 bits for the first n consumed bits."""
    state = [1 << i for i in range(128)]  # by polynomial exponent
    forms = []
    for _ in range(n):
        pair = []
        for _ in range(2):
            out = state[127]
            pair.append(out)
            state = [0] + state[:-1]
            for bit in (0, 1, 2, 7):
                state[bit] ^= out
        forms.append(tuple(pair))
    return forms


def solve_linear(rows):
    aug = [m | (r << 128) for m, r in rows]
    where = [-1] * 128
    row = 0
    for col in range(127, -1, -1):
        piv = next((i for i in range(row, len(aug)) if (aug[i] >> col) & 1), -1)
        if piv == -1:
            continue
        aug[row], aug[piv] = aug[piv], aug[row]
        where[col] = row
        for i in range(len(aug)):
            if i != row and ((aug[i] >> col) & 1):
                aug[i] ^= aug[row]
        row += 1
    if row < 128:
        return None, row
    sol = 0
    for col in range(128):
        if (aug[where[col]] >> 128) & 1:
            sol |= 1 << col
    return sol, row


# ---------- engine subprocess (only for deterministic top-2 order) ----------
class UCI:
    def __init__(self, argv):
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, text=True)

    def send(self, s):
        self.p.stdin.write(s + "\n")
        self.p.stdin.flush()

    def read_until(self, prefix):
        lines = []
        while True:
            line = self.p.stdout.readline().strip()
            lines.append(line)
            if line.startswith(prefix):
                return lines

    def close(self):
        try:
            self.send("quit")
            self.p.wait(timeout=5)
        except Exception:
            self.p.kill()


class Top2:
    def __init__(self, binary):
        self.u = UCI([binary])
        self.u.send("uci")
        self.u.read_until("uciok")
        self.u.send("setoption name MultiPV value 2")
        self.cache = {}

    def top2(self, position_cmd):
        if position_cmd not in self.cache:
            self.u.send(position_cmd)
            self.u.send("go")
            lines = self.u.read_until("bestmove")
            infos = [l for l in lines if l.startswith("info") and " pv " in l]
            self.cache[position_cmd] = [l.split()[-1] for l in infos][:2]
        return self.cache[position_cmd]

    def close(self):
        self.u.close()


# ---------- capture parsing ----------
UCI_RE = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")


def parse_capture(path):
    snaps = open(path).read().split("\n---SNAPSHOT---\n")
    parsed = []
    for i, s in enumerate(snaps):
        toks = [t for t in re.split(r"\s+", s) if UCI_RE.match(t)]
        if not toks:
            continue
        board, ok = chess.Board(), []
        for t in toks:
            m = chess.Move.from_uci(t)
            if m not in board.legal_moves:
                break
            ok.append(t)
            board.push(m)
        if ok:
            parsed.append((i, ok))

    games, seg_snaps, cur, cur_idx, prev = [], [], None, [], None
    for idx, moves in parsed:
        if moves == prev:
            continue
        if cur is None:
            cur, cur_idx = moves[:], [idx]
        elif len(moves) < len(prev) or moves[:len(prev)] != prev:
            games.append(cur); seg_snaps.append(cur_idx)
            cur, cur_idx = moves[:], [idx]
        else:
            cur = moves[:]
            cur_idx.append(idx)
        prev = moves
    if cur:
        games.append(cur); seg_snaps.append(cur_idx)

    opponents = []
    for idxs in seg_snaps:
        cnt = Counter()
        for si in idxs:
            lines = [l.strip() for l in snaps[si].splitlines()]
            for j, l in enumerate(lines):
                name = None
                if l == "Opponent":
                    name = next((x for x in lines[j + 1:] if x), None)
                elif l == "Match":
                    nxt = next((x for x in lines[j + 1:] if x), "")
                    if nxt.startswith("Stonkfish vs "):
                        name = nxt[len("Stonkfish vs "):]
                    elif nxt.endswith(" vs Stonkfish"):
                        name = nxt[:-len(" vs Stonkfish")]
                if name:
                    cnt[name] += 1
        if not cnt:
            raise ValueError("no opponent name found for a game segment")
        opponents.append(cnt.most_common(1)[0][0])
    return games, opponents


# ---------- main pipeline ----------
def main(argv):
    if len(argv) != 3:
        log(f"usage: {argv[0]} <stonkfish.c> <stonkfish-games.txt>")
        return 2
    src, capture = argv[1], argv[2]

    with tempfile.TemporaryDirectory() as td:
        binary = td + "/stonkfish"
        subprocess.run(["gcc", "-O2", "-std=c11", "-o", binary, src], check=True)
        games, opponents = parse_capture(capture)
        log(f"reconstructed {len(games)} games")

        top2q = Top2(binary)
        per_game = []  # (opponent, bits list)
        for gi, moves in enumerate(games):
            board = chess.Board()
            stats = {True: [0, 0, []], False: [0, 0, []]}  # is_white -> [in, tot, bits]
            for ply, uci in enumerate(moves):
                is_white = board.turn == chess.WHITE
                if board.legal_moves.count() > 1:
                    cmd = ("position startpos moves " + " ".join(moves[:ply])) if ply \
                        else "position startpos"
                    top = top2q.top2(cmd)
                    bit = 0 if uci == top[0] else (1 if len(top) > 1 and uci == top[1] else None)
                    st = stats[is_white]
                    st[1] += 1
                    if bit is not None:
                        st[0] += 1
                        st[2].append(bit)
                board.push(chess.Move.from_uci(uci))
            w_in, w_tot, w_bits = stats[True]
            b_in, b_tot, b_bits = stats[False]
            if w_tot and w_in == w_tot and b_in != b_tot:
                eng, bits = "white", w_bits
            elif b_tot and b_in == b_tot and w_in != w_tot:
                eng, bits = "black", b_bits
            else:
                top2q.close()
                log(f"game {gi}: cannot determine engine colour "
                    f"(white {w_in}/{w_tot}, black {b_in}/{b_tot})")
                return 1
            per_game.append((opponents[gi], bits))
            log(f"game {gi}: engine={eng} opponent={opponents[gi]!r} "
                f"bits={len(bits)} ones={sum(bits)}")
        top2q.close()

    forms = symbolic_and_forms(max(len(b) for _, b in per_game))
    rows, checks = [], []
    for opp, bits in per_game:
        H = hash_opponent(opp)
        basis = [gf2_mul(1 << j, H) for j in range(128)]

        def to_seed_mask(mask_state, basis=basis):
            sm = 0
            for j in range(128):
                if parity(mask_state & basis[j]):
                    sm |= 1 << j
            return sm

        for t, b in enumerate(bits):
            su, sv = to_seed_mask(forms[t][0]), to_seed_mask(forms[t][1])
            checks.append((su, sv, b))
            if b:
                rows.append((su, 1)); rows.append((sv, 1))

    seed, rank = solve_linear(rows)
    log(f"equations={len(rows)} rank={rank}/128 total_bits={len(checks)}")
    if seed is None:
        return 1
    bad = sum(1 for su, sv, b in checks
              if (parity(su & seed) & parity(sv & seed)) != b)
    log(f"verification: {len(checks) - bad}/{len(checks)} bits match")
    if bad:
        return 1
    print(f"{seed:032x}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
