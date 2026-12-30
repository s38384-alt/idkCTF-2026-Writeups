import sys
def log(*a, **k):
    print(*a, file=sys.stderr, flush=True)
import hashlib, sys
sys.setrecursionlimit(10000)
TARGET_LEN = 190
N = 4
DEST = (3, 3)
OPEN = set("bcdef")
MOVES = {"U": (-1, 0), "D": (1, 0), "L": (0, -1), "R": (0, 1)}
ORDER = "UDLR"

def doors(path):
    h = hashlib.sha256(("idkmaze037:" + path).encode("ascii")).hexdigest()
    return {d: (h[i] in OPEN) for i, d in enumerate(ORDER)}

nodes = 0
def dfs(r, c, path):
    global nodes
    nodes += 1
    if len(path) == TARGET_LEN:
        return path if (r, c) == DEST else None
    remaining = TARGET_LEN - len(path)
    # prune: must be able to reach destination in exactly `remaining` moves
    dist = abs(DEST[0] - r) + abs(DEST[1] - c)
    if dist > remaining or (remaining - dist) % 2:
        return None
    d = doors(path)
    for m in ORDER:
        if not d[m]:
            continue
        dr, dc = MOVES[m]
        nr, nc = r + dr, c + dc
        if not (0 <= nr < N and 0 <= nc < N):
            continue
        if (nr, nc) == DEST and len(path) + 1 != TARGET_LEN:
            continue
        res = dfs(nr, nc, path + m)
        if res:
            return res
    return None

sol = dfs(0, 0, "")
log("nodes", nodes)
print(sol if sol else "NO SOLUTION")
if sol:
    # independent verification
    r, c = 0, 0
    assert len(sol) == TARGET_LEN
    for i, m in enumerate(sol):
        assert doors(sol[:i])[m], f"closed door at step {i}"
        dr, dc = MOVES[m]
        r, c = r + dr, c + dc
        assert 0 <= r < N and 0 <= c < N
        if (r, c) == DEST:
            assert i == TARGET_LEN - 1, "reached destination early"
    assert (r, c) == DEST
    log("VERIFIED", len(sol))
