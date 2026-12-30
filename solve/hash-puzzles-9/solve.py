import sys
def log(*a, **k):
    print(*a, file=sys.stderr, flush=True)
import hashlib, struct

def F(state: bytes, nonce: int) -> bytes:
    return hashlib.sha256(state + struct.pack(">I", nonce)).digest()[:5]

def find_collision(L: bytes, R: bytes):
    """Find a, b (uint32) with F(L,a) == F(R,b)."""
    table = {}
    a = 0
    while True:
        table[F(L, a)] = a
        h = F(R, a)
        if h in table:
            return table[h], a
        a += 1

# node = (state, [ (leaf_index, nonce_chain) ])  -- nonce_chain = list of nonces per level
leaves = []
for i in range(16):
    s = hashlib.sha256(b"HP9|prefix|" + bytes([i])).digest()[:5]
    leaves.append((s, [i]))  # chain of (leaf id) only for bookkeeping

level_nodes = [(s, {i: [] for i in [i]}) for i, (s, _) in enumerate(leaves)]
# simpler bookkeeping: each node carries {leaf_id: [nonces applied in order]}
level_nodes = [(s, {i: []}) for i, (s, _) in enumerate(leaves)]

pairs_out = []   # list of (a, b) in processing order
for level in range(4):
    nxt = []
    for k in range(0, len(level_nodes), 2):
        (L, Lmap), (R, Rmap) = level_nodes[k], level_nodes[k + 1]
        a, b = find_collision(L, R)
        assert F(L, a) == F(R, b)
        M = F(L, a)
        pairs_out.append((a, b))
        new = {}
        for leaf, chain in Lmap.items(): new[leaf] = chain + [a]
        for leaf, chain in Rmap.items(): new[leaf] = chain + [b]
        nxt.append((M, new))
        log(f"level {level} merge {k//2}: a={a:08x} b={b:08x} -> {M.hex()}", flush=True)
    level_nodes = nxt

root, rootmap = level_nodes[0]

# verify: every starting state walks the chain to the same root
for i in range(16):
    s = hashlib.sha256(b"HP9|prefix|" + bytes([i])).digest()[:5]
    chain = rootmap[i]
    assert len(chain) == 4
    for n in chain:
        s = F(s, n)
    assert s == root, f"leaf {i} mismatch"
log("all 16 leaves converge to", root.hex())

sub = ";".join(f"{a:08x},{b:08x}" for a, b in pairs_out) + "|" + root.hex() + "0" * 0
# root must be 10 hex chars = 5 bytes
assert len(root.hex()) == 10
print(sub)
