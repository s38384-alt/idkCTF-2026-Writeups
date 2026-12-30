import hashlib, sys
from collections import defaultdict

def log(*a):
    print(*a, file=sys.stderr, flush=True)

def pre(s):
    return hashlib.sha256(s.encode("ascii")).hexdigest()[:7]

def main():
    LIM = 1_000_000
    red = defaultdict(list)
    blue = defaultdict(list)
    for n in range(LIM):
        red[pre(f"red_{n}")].append(n)
        blue[pre(f"blue_{n}")].append(n)
    log(f"indexed {LIM} red and {LIM} blue strings")
    for g in range(LIM):
        p = pre(f"green_{g}")
        if p in red and p in blue:
            r, b = red[p][0], blue[p][0]
            strs = (f"red_{r}", f"blue_{b}", f"green_{g}")
            digests = [hashlib.sha256(s.encode("ascii")).hexdigest()[:7] for s in strs]
            assert len(set(digests)) == 1 and len(set(strs)) == 3
            log(f"shared 7-hex prefix: {digests[0]}")
            print("|".join(strs))
            return
    log("no triple in range")
    sys.exit(1)

if __name__ == "__main__":
    main()
