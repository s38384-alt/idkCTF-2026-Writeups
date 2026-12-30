import sys
def log(*a, **k):
    print(*a, file=sys.stderr, flush=True)
import hashlib, struct, time

N = 262144
def sha(b): return hashlib.sha256(b).digest()
def be32(x): return struct.pack(">I", x)
def F(state, w): return sha(state + be32(w))[:5]

IV = sha(b"HP9|IV")[:5]
COMMIT = "8b6844e8fbed3c74302032708b2ec42e8bc1ee225322157e044dbec9dbc085d2"

# original message
orig = [int.from_bytes(sha(b"HP9|original|" + be32(i))[:4], "big") for i in range(N)]

# original prefix states H[j]
H = [IV]
s = IV
for w in orig[:131089]:
    s = F(s, w)
    H.append(s)

def commit(blocks):
    s = IV
    for w in blocks:
        s = F(s, w)
    return sha(b"HP9|FINAL|" + s + be32(N)).hex()

assert commit(orig) == COMMIT, "original commitment mismatch"
log("original commitment verified", flush=True)

def FILL(i): return 0xA5A5A5A5 ^ ((0x9E3779B9 * (i + 1)) & 0xFFFFFFFF)

def collide(S, T):
    """find a, b with F(S,a) == F(T,b)"""
    table = {}
    a = 0
    while True:
        table[F(S, a)] = a
        h = F(T, a)
        if h in table:
            return table[h], a
        a += 1

# 17 expandable stages
S = IV
stages = []
for i in range(17):
    # shared long-branch prefix: 2^i filler blocks
    T = S
    f = FILL(i)
    for _ in range(2 ** i):
        T = F(T, f)
    a, b = collide(S, T)
    assert F(S, a) == F(T, b) and a is not None
    stages.append((a, b))
    S = F(S, a)
    log(f"stage {i}: a={a:08x} b={b:08x}", flush=True)
S17 = S

# bridge: find j in [65536, 131089] and bridge with F(S17, bridge) == H[j]
targets = {H[j]: j for j in range(65536, 131090)}
t0 = time.time()
bridge = None
x = 0
while True:
    h = F(S17, x)
    if h in targets:
        bridge = x
        j = targets[h]
        break
    x += 1
log(f"bridge found after {x+1} tries in {time.time()-t0:.1f}s: j={j} bridge={bridge:08x}", flush=True)

mask = j - 1 - 17
assert 0 <= mask < (1 << 17)

# build message
new = []
for i, (a, b) in enumerate(stages):
    if (mask >> i) & 1:
        new += [FILL(i)] * (2 ** i) + [b]
    else:
        new += [a]
assert len(new) == j - 1
new.append(bridge)
new += orig[j:]
assert len(new) == N

diff = sum(1 for p, q in zip(orig, new) if p != q)
ok = commit(new) == COMMIT
log("length:", len(new), "differing positions:", diff, "commitment match:", ok)
assert ok and diff >= 60000

sub = f"{j}|{bridge:08x}|" + ";".join(f"{a:08x},{b:08x}" for a, b in stages)
print(sub)
