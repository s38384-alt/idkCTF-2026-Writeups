import sys
def log(*a, **k):
    print(*a, file=sys.stderr, flush=True)
import hashlib, itertools, struct

def step(state: bytes, n: int) -> bytes:
    return hashlib.sha256(state + struct.pack(">I", n)).digest()[:5]

state = hashlib.sha256(b"idktheCTF|HashPuzzles7").digest()[:5]
start = state
pairs = []

for stage in range(6):
    seen = {}          # 40-bit state -> nonce
    cur = state
    n = 0
    while True:
        h = step(cur, n)
        k = int.from_bytes(h, "big")
        if k in seen and seen[k] != n:
            a, b = seen[k], n
            break
        seen[k] = n
        n += 1
    assert step(cur, a) == step(cur, b) and a != b
    pairs.append((a, b))
    state = step(cur, a)
    log(f"pair {stage+1}: ({a:08x},{b:08x}) -> state {state.hex()}  [{n} hashes]")

# verify all 64 nonce sequences give the same final state
finals = set()
for choice in itertools.product([0, 1], repeat=6):
    s = start
    for (a, b), c in zip(pairs, choice):
        s = step(s, (a, b)[c])
    finals.add(s)
log("distinct final states over 64 sequences:", len(finals))
log("final hash:", state.hex())

sub = ":".join(f"{a:08x},{b:08x}" for a, b in pairs)
print(sub)
