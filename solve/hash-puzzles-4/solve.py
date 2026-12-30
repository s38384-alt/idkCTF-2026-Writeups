import hashlib, itertools, sys

def log(*a):
    print(*a, file=sys.stderr, flush=True)

LEAVES = ["ember", "cobalt", "delta", "quartz", "orbit", "willow", "raven", "atlas", "pixel"]
TARGET = "5c89132ff29b84f2fe5dee6ee6a5c37398b8795e77ed89d0319833640c5c8526"

def H(b):
    return hashlib.sha256(b).digest()

LEAF_HASH = {i: H(b"\x00" + LEAVES[i].encode("ascii")) for i in range(len(LEAVES))}

def root(order):
    level = [LEAF_HASH[i] for i in order]
    while len(level) > 1:
        if len(level) % 2:
            level.append(level[-1])
        level = [H(b"\x01" + level[k] + level[k + 1]) for k in range(0, len(level), 2)]
    return level[0].hex()

def main():
    for perm in itertools.permutations(range(len(LEAVES))):
        if root(perm) == TARGET:
            log("root matches for order", perm)
            print(",".join(str(i) for i in perm))
            return
    log("no ordering matched")
    sys.exit(1)

if __name__ == "__main__":
    main()
