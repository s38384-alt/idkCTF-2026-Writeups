#!/usr/bin/env python3
"""FIRE_FIRE solver.

The ciphertext is a 6x6 Polybius square: every pair of digits is a
(row, column) coordinate. The prose is English, so I recover the letter
mapping with a trigram hill-climb, rebuild the square, assign the digits
0-9 to the pairs seen only in the flag line, and decode the flag.

Usage: python3 solve.py ciphertext.txt
Flag -> stdout, diagnostics -> stderr.
"""
import sys, re, random, zlib, base64
from collections import Counter

# English trigram log-probabilities, quantized to one byte per trigram
# over the 26^3 trigrams (0 = unseen), zlib+base64 encoded. Only used
# to score candidate decryptions during the hill-climb.
_TRI = (
    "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"
)
_LO, _HI, _FLOOR = -6.705812072625936, -1.6788990176122047, -8.705812072625935
_ALPHA = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

def _load_trigrams():
    raw = zlib.decompress(base64.b64decode(_TRI))
    table, i = {}, 0
    for a in _ALPHA:
        for b in _ALPHA:
            for c in _ALPHA:
                q = raw[i]; i += 1
                if q:
                    table[a + b + c] = _LO + (q - 1) / 254.0 * (_HI - _LO)
    return table

TRI = _load_trigrams()

def score(s):
    return sum(TRI.get(s[i:i+3], _FLOOR) for i in range(len(s) - 2))

def pairs_of(text):
    out = []
    for tok in re.findall(r'\d+|[^\d\s]', text):
        if tok.isdigit():
            out.extend(tok[i:i+2] for i in range(0, len(tok), 2))
    return out

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else 'ciphertext.txt'
    text = open(path).read()
    lines = text.split('\n')
    prose = lines[0]
    flagline = lines[2] if len(lines) > 2 else ''

    # symbol stream for the prose
    sym, stream = {}, []
    for p in pairs_of(prose):
        if p not in sym:
            sym[p] = len(sym)
        stream.append(sym[p])
    nsym = len(sym)
    order = [s for s, _ in Counter(stream).most_common()]
    init = {s: 'ETAOINSHRDLCUMWFGYPBVKJXQZ'[i] for i, s in enumerate(order)}

    def decrypt(m):
        return ''.join(m[s] for s in stream)

    # hill-climb: swap two letters, keep the swap if the trigram
    # score improves; a few shuffled restarts, keep the best.
    best, best_score = None, -1e18
    for seed in range(6):
        rnd = random.Random(seed)
        cur = dict(init)
        if seed:
            ks, vs = list(cur.keys()), list(cur.values())
            rnd.shuffle(vs)
            cur = dict(zip(ks, vs))
        cs = score(decrypt(cur))
        for _ in range(20000):
            a, b = rnd.sample(range(nsym), 2)
            cur[a], cur[b] = cur[b], cur[a]
            s = score(decrypt(cur))
            if s > cs:
                cs = s
            else:
                cur[a], cur[b] = cur[b], cur[a]
        if cs > best_score:
            best_score, best = cs, dict(cur)

    # pair -> letter; the pairs that occur only in the flag line are
    # the digits 0-9 (Z never occurs at all, so it stays unassigned)
    square = {p: best[idx] for p, idx in sym.items()}
    digit_cells = [f"{r}{c}" for r in range(1, 7) for c in range(1, 7)
                   if f"{r}{c}" in set(pairs_of(flagline)) - set(sym)]
    for p, d in zip(digit_cells, '0123456789'):
        square[p] = d

    def decode(s):
        out = []
        for tok in re.findall(r'\d+|[^\d\s]', s):
            if tok.isdigit():
                out.extend(square[tok[i:i+2]] for i in range(0, len(tok), 2))
            else:
                out.append(tok)
        return ''.join(out)

    decoded = decode(flagline)
    print('recovered square:', file=sys.stderr)
    for r in range(1, 7):
        print(' '.join(square.get(f"{r}{c}", '?') for c in range(1, 7)),
              file=sys.stderr)
    print('decoded flag line:', decoded, file=sys.stderr)
    flag = 'idk{' + re.search(r'IDK\{([^}]*)\}', decoded).group(1).lower() + '}'
    print('flag length:', len(flag), file=sys.stderr)
    print(flag)

if __name__ == '__main__':
    main()
